# Shade comparison: startup sleep and host-only v4f

The single released v4e comparison stopped at the Home screenshot gate because
the phone was Dozing. It produced no screenshot, warm capture admission,
compact/full scene or measured API pairs. Exact original SystemUI, protected
state, complete mount inventory, metadata, transparency and stay-awake state
were restored; the independent postflight passed. The release is consumed.
V4f is a separately prepared host-only operator awaiting exact review/release.

## Immutable v4e outcome

These files remain in private `fw-oneui9/work/oneui-shade-20261110/`.

| Artifact | SHA-256 |
| --- | --- |
| `capture-stock-v4e-trial-receipt.json` | `92aeb8a5b9a889dcf88ab26824a447944358a9a9cde27811fa5a893747c1d8b9` |
| `capture-stock-v4e-independent-postflight.json` | `1ab9b7e6dae4a3c787fadda4bd4d8790f780831220145032dc18f0c50f6f4591` |
| `capture-stock-v4e-trial-summary.json` | `ad6c6e1bb46ea9a19769af6d6893b795de81deff88e68c820080e7008d9038dc` |
| `capture-stock-v4e-first-failure-runtime.log` | `f9f496ba8d4afe58000dbd8e333892deb190eb563893f22327bfbb3f2b7a8290` |

Historical trial PID 930 ran as user identifier (UID) 10168 in `platform_app`.
It logged custom color true, reduced transparency false, maxAlpha 0.95 and
shouldBeGone false, with collapsed fraction zero. There are no helper PASS or
fatal lines from that PID. This is entry evidence only. Capture, stock filter,
applied background, cache reuse, translucency, legibility, gesture smoothness
and persistence remain unverified. Common panel and bouncer appearance remain
unknown, as does process-equivalent themed RGB.

## Unchanged source and observed startup chain

`SystemUIApplicationImpl` registers a boot-animation-finished listener. Its
`onBootAnimationFinished` gets post-startables and uses `SystemUIPostBootTiming`
and `StartPostServices` to start them. The service loop wraps each startable in
`timeInitialization`; its trace ends after `start()` returns. DreamMonitor
inherits `ConditionalCoreStartable.start`, which registers a condition-monitor
subscription. Its admitted condition callback removes that subscription and
calls `onStart`. The outer trace proves only that `start()` returned; it does
not prove `onStart` or either delayed callback completed. V4f requires the
later exact-process callback, system-server effect and settled power evidence.

`DreamMonitor.onStart` schedules `RestartDozeListener$maybeRestartSleep$1`
after 1000 ms. The runnable reads `restart_nap_after_start`, default true. If
enabled, it logs `Restarting sleep state`, wakes, then schedules another
runnable after 100 ms. That runnable logs `Restarting goToSleep` and calls
`PowerManager.goToSleep` with current uptime. These are requested delays from
actual callback execution, not process birth or execution deadlines.

The saved v4e first-failure log contains this exact late sequence:

| Line | Phone time | Process evidence |
| --- | --- | --- |
| 10754 | 23:09:16.054 | PID 930: DreamMonitor `StartPostServices` completes in 2 ms. |
| 13278 | 23:09:18.333 | PID 930: `Restarting sleep state`. |
| 13392 | 23:09:18.442 | PID 930: `Restarting goToSleep`. |
| 13393 | 23:09:18.443 | system_server 5432: caller UID 10168 / PID 930, eventTime 29432566. |
| 13401 | 23:09:18.445 | system_server 5432: application sleep, UID 10168. |

The failed power dump has `mLastSleepTime=29432566`, application reason,
Dozing and `mWakefulnessChanging=true`. Its own window delegate reports
`INTERACTIVE_STATE_GOING_TO_SLEEP`, despite launcher focus/resume. USB power
and stay-awake did not prevent explicit application sleep. The actual secure
key was never queried; true versus default is unknown. No donor code, sleep
setting or theme is changed by this follow-up.

## Proposed operator sequence

V4f retains APK
`d2e1ef7e693d25a177bd97294af70a7fcc6de4fc5af641d139b28de727a9e1c4`.
Fresh disk/device/boot, active APK/preoptimization, normal process identity,
namespace, original metadata/protected state and staging gates remain required.
Historical process/mount tuples cannot satisfy them.

1. Observe up to 45 seconds for one ordered chain of the five markers above,
   from the fresh trial process and protected system_server. Require matching,
   settled Dozing/Asleep observations at least 500 ms apart, with application
   reason and the exact callback's sleep event time.
2. Recheck that chain, process/caller and settled power immediately before
   recording one wake intent. Only then propose one explicit `KEYCODE_WAKEUP`
   followed by Home. Missing, duplicated, ambiguous, foreign or unlogged/no-op
   callback evidence stops the trial. Elapsed time cannot prove completion.
3. Observe up to 30 seconds for stable Awake, unchanged sleep event, unlocked
   launcher focus/resume, awake window delegate and collapsed fields in the
   bounded own NotificationPanelViewController section. Require coherent
   observations at least 500 ms apart. Never re-wake after failure or a lost
   command result.
4. Check admitted sleep/wake timestamps, normal process identity, awake/unlocked
   window, launcher context and own panel phase before and after screenshots.
   New sleep, a hidden sleep/wake cycle, transition or conflicting field rejects
   the scene. Panel polling also checks admitted power timestamps.

Warm compact/full admission still requires a new normal-process helper PASS
in that scene's interval: display 0, 216×468, NotificationShade excluded and
secure content false. Startup PASS or a cached line cannot satisfy it. Six
measured API open/close pairs retain 500 ms pauses; they do not prove gestures,
each-frame capture, filtering or appearance. Missing measured interval helper
lines keep cache reuse explicitly unproven.

The complete inherited cleanup remains: detach only the owned mount; allow
lazy detach only after an EBUSY error and fresh ownership validation; restore
exact original APK/process view/metadata; independently restore stay-awake;
compare full raw mount inventory/protected/settings state. The separately
pinned read-only postflight remains held with the trial.

## Host verification and limits

All 88 host tests pass with zero skips. Regressions use exact failed
power/activity/window/log fixtures, a
simulated late startup sleep, missing/foreign/duplicate callbacks, identity
drift, lost wake result, late sleep, unstable Home and sleep/wake changes across
screenshots. Fixture provenance records source digests and line numbers;
successful Awake states are explicitly synthetic. Additional tests cover
own-panel/interval evidence, cleanup faults, fresh gates, read-only postflight,
actual APK members and all 4096 assembled alpha combinations.

The private packet records test counts, byte-exact operator regeneration,
unchanged observer/APK pins, function comparison and complete cleanup abstract
syntax tree equality. Source references and outcome pins are linked by
`capture-stock-v4f-operator-plan.json` and its separate host completion receipt.
Prior v4e source/outcome artifacts remain frozen. Historical documentation
digests are checked against commit `1a6b352`; current docs record the outcome.

The host preparation above was subsequently independently reviewed and one
exact v4f comparison was released and consumed. Actual callback/caller/effect
and settled power admission passed, followed by the single scene wake and
coherent Awake/unlocked Home/compact/full boundaries. New warm captures and
stock background application occurred; flat beige tint still failed requested
appearance. Original global/process APK, protected/settings state, stay-awake
0 and complete raw mount inventory were independently restored.

No further wake, bind, restart, retry, image, reboot, framework, native, global
Java Native Interface (JNI), permission or enforcement operation is released.
Keyguard and secure scenes remain outside the comparison. Outcome evidence:
[SHADE-V4F-OUTCOME.md](SHADE-V4F-OUTCOME.md).
