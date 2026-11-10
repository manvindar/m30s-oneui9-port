"""Pure host evidence for startup sleep restoration and stable scene power.

No elapsed wait proves an unlogged/no-op callback completed. Such observations
stay pending; callers must stop at their deadline without sending a wake.
"""
from dataclasses import dataclass
import datetime
import re


class StartupStateError(ValueError):
    """The saved observation is malformed or ambiguous."""


@dataclass(frozen=True)
class PowerObservation:
    phase: str
    changing: bool
    last_wake: int
    last_sleep: int
    sleep_reason: str

    @property
    def awake(self):
        return (self.phase == 'Awake' and not self.changing
                and self.last_wake >= self.last_sleep)

    @property
    def epoch(self):
        return (self.last_wake, self.last_sleep)


@dataclass(frozen=True)
class StartupRestoration:
    event_time: int
    lines: tuple


def parse_power(raw):
    lines = raw.splitlines()
    starts = [i for i, line in enumerate(lines) if line == 'Power Manager State:']
    ends = [i for i, line in enumerate(lines) if line == 'Settings and Configuration:']
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise StartupStateError('Missing or ambiguous Power Manager State bounds')
    body = lines[starts[0] + 1:ends[0]]
    values = {}
    for key in ('mWakefulness', 'mWakefulnessChanging', 'mLastWakeTime',
                'mLastSleepTime', 'mLastSleepReason'):
        matches = [line[len(key) + 3:] for line in body
                   if line.startswith('  ' + key + '=')]
        if len(matches) != 1:
            raise StartupStateError('Missing or duplicate own power field: ' + key)
        values[key] = matches[0]
    if values['mWakefulness'] not in ('Awake', 'Asleep', 'Dozing', 'Dreaming'):
        raise StartupStateError('Unknown own power phase')
    if values['mWakefulnessChanging'] not in ('true', 'false'):
        raise StartupStateError('Malformed own power transition flag')
    times = []
    for key in ('mLastWakeTime', 'mLastSleepTime'):
        match = re.fullmatch(r'(\d+)(?: \([^\n]*\))?', values[key])
        if not match:
            raise StartupStateError('Malformed own power time: ' + key)
        times.append(int(match[1]))
    if not re.fullmatch(r'[a-z_]+', values['mLastSleepReason']):
        raise StartupStateError('Malformed own sleep reason')
    return PowerObservation(values['mWakefulness'],
                            values['mWakefulnessChanging'] == 'true',
                            *times, values['mLastSleepReason'])


def startup_restore(log, pid, system_server_pid):
    """Require one ordered, exact-process start/callback/request/effect chain."""
    groups = [[] for _ in range(5)]
    pattern = re.compile(r'^(\d\d-\d\d) (\d\d:\d\d:\d\d\.\d+)\s+'
                         r'(\d+)\s+\d+\s+[VDIWEF]\s+([^:]+):\s+(.*)$')
    for number, line in enumerate(log.splitlines()):
        match = pattern.fullmatch(line)
        if not match:
            continue
        date, time, author, tag, message = match.groups()
        tag = tag.strip()
        index = None
        event = None
        if author == str(pid):
            if tag == 'SystemUIPostBootTiming' and re.fullmatch(
                    r'StartPostServices\s+com\.android\.systemui\.dreams\.DreamMonitor took to complete: \d+ms', message):
                index = 0
            elif tag == 'RestartDozeListener' and message == 'Restarting sleep state':
                index = 1
            elif tag == 'RestartDozeListener' and message == 'Restarting goToSleep':
                index = 2
        if author == str(system_server_pid) and tag == 'PowerManagerService':
            call = re.fullmatch(r'\[api\] goToSleep \(uid: 10168 pid: '
                                + re.escape(str(pid)) + r'\) eventTime = (\d+)', message)
            if call:
                index, event = 3, int(call[1])
            elif re.fullmatch(r'Going to sleep due to application \(uid 10168,.*\)\.\.\.', message):
                index = 4
        if index is not None:
            try:
                # A fixed leap year orders the supplied month/day timestamps;
                # this is not an assertion about the phone's calendar year.
                stamp = datetime.datetime.strptime('2000-' + date + ' ' + time,
                                                   '%Y-%m-%d %H:%M:%S.%f')
            except ValueError as error:
                raise StartupStateError('Malformed startup marker time') from error
            groups[index].append((number, stamp, line, event))
    if any(len(group) > 1 for group in groups):
        raise StartupStateError('Duplicate startup restoration marker')
    if any(not group for group in groups):
        return None
    items = [group[0] for group in groups]
    if any(left[0] >= right[0] or left[1] > right[1]
           for left, right in zip(items, items[1:])):
        raise StartupStateError('Startup restoration markers out of order')
    return StartupRestoration(items[3][3], tuple(item[2] for item in items))


def restoration_settled(power, evidence):
    return (evidence is not None and power.phase in ('Dozing', 'Asleep')
            and not power.changing and power.sleep_reason == 'application'
            and power.last_sleep == evidence.event_time
            and power.last_wake <= power.last_sleep)


def same_awake_epoch(before, after):
    return before.awake and after.awake and before.epoch == after.epoch


def window_awake(raw):
    lines = raw.splitlines()
    starts = [i for i, line in enumerate(lines) if line == '    KeyguardServiceDelegate']
    ends = [i for i, line in enumerate(lines) if line == '    Looper state:']
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise StartupStateError('Missing or ambiguous own window delegate bounds')
    values = {}
    for key in ('showing', 'inputRestricted', 'screenState', 'interactiveState'):
        matches = [line[len(key) + 7:] for line in lines[starts[0] + 1:ends[0]]
                   if line.startswith('      ' + key + '=')]
        if len(matches) != 1:
            raise StartupStateError('Missing or duplicate own window field: ' + key)
        values[key] = matches[0]
    if any(values[key] not in ('true', 'false') for key in ('showing', 'inputRestricted')):
        raise StartupStateError('Malformed own window keyguard state')
    return (values['showing'] == values['inputRestricted'] == 'false'
            and values['screenState'] == 'SCREEN_STATE_ON'
            and values['interactiveState'] == 'INTERACTIVE_STATE_AWAKE')


def foreground_launcher(window, activity):
    launcher = 'com.sec.android.app.launcher/.activities.LauncherActivity'
    focused = [line for line in window.splitlines() if line.strip().startswith('mFocusedApp=')]
    resumed = [line for line in activity.splitlines() if line.strip().startswith('topResumedActivity=')]
    keyguard = [line.strip() for line in activity.splitlines() if line.strip().startswith('mKeyguardShowing=')]
    return (len(focused) == 1 and launcher in focused[0]
            and len(resumed) == 1 and launcher in resumed[0]
            and keyguard == ['mKeyguardShowing=false'])
