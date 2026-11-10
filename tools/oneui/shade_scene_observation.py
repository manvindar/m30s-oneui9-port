"""Pure host observations; no device access or capture/visibility changes."""
from collections import Counter
from dataclasses import dataclass
import math
import re


CONTROLLER = 'com.android.systemui.shade.NotificationPanelViewController'
FLAGS = ('isClosing()', 'isTracking()', 'mExpanding',
         'mIsExpandingOrCollapsing', 'mIsFlinging', 'mIsSpringBackAnimation')


class SceneStateError(ValueError):
    """The named controller does not provide one complete, coherent observation."""


@dataclass(frozen=True)
class PanelObservation:
    fraction: float
    height: float
    expanded: bool
    phase: str


def parse_panel(dump):
    """Read only the bounded named controller; foreign fields cannot supply state."""
    lines = dump.splitlines()
    starts = [index for index, line in enumerate(lines)
              if line == '    ' + CONTROLLER + ':']
    ends = [index for index, line in enumerate(lines)
            if re.fullmatch(r'    CRITICAL dump took \d+ms -- ' + re.escape(CONTROLLER), line)]
    if len(starts) != 1 or len(ends) != 1 or ends[0] <= starts[0]:
        raise SceneStateError('Missing or ambiguous NotificationPanelViewController bounds')
    body = lines[starts[0] + 1:ends[0]]
    if body.count('    NotificationPanelView:') != 1:
        raise SceneStateError('Missing or ambiguous NotificationPanelView body')
    if any(re.fullmatch(r'    [\w.$]+:', line)
           and line != '    NotificationPanelView:' for line in body):
        raise SceneStateError('Foreign section inside controller bounds')
    required = (*FLAGS, 'isPanelExpanded()', 'mExpandedFraction', 'mExpandedHeight')
    values = {}
    for key in required:
        matches = [line.strip().split('=', 1)[1] for line in body
                   if line.strip().startswith(key + '=')]
        if len(matches) != 1:
            raise SceneStateError('Missing or duplicate controller field: ' + key)
        values[key] = matches[0]
    for key in (*FLAGS, 'isPanelExpanded()'):
        if values[key] not in ('true', 'false'):
            raise SceneStateError('Malformed boolean: ' + key)
    numbers = []
    for key in ('mExpandedFraction', 'mExpandedHeight'):
        try:
            value = float(values[key])
        except ValueError as error:
            raise SceneStateError('Malformed number: ' + key) from error
        if not math.isfinite(value) or value < 0:
            raise SceneStateError('Invalid number: ' + key)
        numbers.append(value)
    fraction, height = numbers
    if fraction > 1:
        raise SceneStateError('Controller fraction outside [0,1]')
    expanded = values['isPanelExpanded()'] == 'true'
    if (fraction > 0) != (height > 0) or expanded != (height > 0):
        raise SceneStateError('Inconsistent controller fraction/height/expanded state')
    moving = any(values[key] == 'true' for key in FLAGS)
    phase = ('transitioning' if moving or 0 < fraction < 1
             else 'expanded' if fraction == 1 else 'collapsed')
    return PanelObservation(fraction, height, expanded, phase)


def _helper_lines(log, pid):
    result = []
    for line in log.splitlines():
        parts = line.split()
        if len(parts) >= 7 and parts[2] == str(pid) and parts[5] == 'M30sSceneCapture:':
            result.append(line)
    return result


def _normal_pass(line):
    parts = line.split()
    if parts[4] != 'I' or parts[6:8] != ['capture', 'PASS']:
        return False
    values = {}
    for key in ('uid', 'domain', 'display', 'size', 'excluded', 'secure'):
        matches = [part[len(key) + 1:] for part in parts[8:] if part.startswith(key + '=')]
        if len(matches) != 1:
            return False
        values[key] = matches[0]
    return (values['uid'] == '10168' and values['domain'].startswith('u:r:platform_app:')
            and values['display'] == '0' and values['size'] == '216x468'
            and any(name.startswith('NotificationShade') for name in values['excluded'].split(';'))
            and values['secure'] == 'false')


def home_scene_ready(window, activity, dump):
    """A single focused/resumed unlocked launcher plus this controller's collapse."""
    panel = parse_panel(dump)
    focused = [line for line in window.splitlines() if 'mFocusedApp=' in line]
    resumed = [line for line in activity.splitlines() if 'topResumedActivity=' in line]
    launcher = 'com.sec.android.app.launcher/.activities.LauncherActivity'
    return (len(focused) == 1 and launcher in focused[0]
            and len(resumed) == 1 and launcher in resumed[0]
            and 'mKeyguardShowing=false' in activity and 'mKeyguardShowing=true' not in activity
            and panel.phase == 'collapsed')


def capture_interval(log, pid, before_log):
    """Count newly observed exact-process lines without promoting startup PASS.

    The before snapshot is taken immediately before a scene or measured interval.
    Retained old lines, including when the ring drops unrelated entries, do not
    become new execution. Missing interval PASS cannot establish cache reuse.
    Callers must retain both raw snapshots and identity-check their boundaries.
    """
    lines = _helper_lines(log, pid)
    previous = Counter(_helper_lines(before_log, pid))
    interval = []
    for line in lines:
        if previous[line]:
            previous[line] -= 1
        else:
            interval.append(line)
    return {
        'startup_pass_lines': [line for line in lines if _normal_pass(line)],
        'interval_pass_lines': [line for line in interval if _normal_pass(line)],
        'failure_lines': [line for line in lines if not _normal_pass(line)],
        'interval_failure_lines': [line for line in interval if not _normal_pass(line)],
        'cache_reuse': 'unproven',
    }
