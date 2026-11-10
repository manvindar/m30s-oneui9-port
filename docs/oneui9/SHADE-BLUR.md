# Notification shade blur and frame timing

The owner reports a dark, opaque and janky notification drawer. This investigation
separates the reduced-transparency patch, Samsung captured blur and frame timing.
No persistent shade fix has been validated by this checkpoint.

## Verified baseline

The connected device is serial `RZ8M9187SXD`, vendor `SM-M307F` / `m30s`, running
Android. Its active SystemUI APK is
`05845fb982248cb1889a8921d936bc690e94d8f305025284acfc5cd092c060da`, the existing
face nullguard plus forced reduced-transparency accessor. Both secure and system
`accessibility_reduce_transparency` settings are absent. The accessor itself
always returns true, so changing the stock setting alone cannot restore blur.

`baseline-gfxinfo.txt` records 491 frames, 159 janky frames (32.38%), a 150 ms
90th percentile and a 200 ms 95th percentile. GPU 90th percentile was 9 ms.
The sample includes 12 drawer gestures plus wake/scene changes; it does not
isolate the cause or establish a controlled before/after improvement.
The linked baseline receipt keeps SystemUI, floating-feature hashes and core
process IDs unchanged and restores the original screen-awake setting to zero.

Matched Home, compact and expanded screenshots are retained privately under
`fw-oneui9/work/wallpaper-deps-20261109/shade-current-*-20261110.png`.

## Captured blur is a separate path

Current floating features enable `CAPTURED_BLUR` and `PARTIAL_BLUR`; the
`3D_SURFACE_TRANSITION_FLAG` key is absent. Original `QpRune.<clinit>` sets
`QUICK_PANEL_BLUR_DEFAULT` from the 3D flag, and sets
`QUICK_PANEL_BLUR_MASSIVE` when that default is false and captured blur is true.

The current dump reports `supportsBlursOnWindows=false` and
`CROSS_WINDOW_BLUR_SUPPORTED=false`. These describe window blur. They do not
prove Samsung's captured bitmap filter is unavailable.

Original `SecCapturedBlurContainerBinder$1$1$3.invokeSuspend` generates a bitmap
only when the captured container has positive alpha and no cached background,
then sets that drawable as the background. Requests also log when generation is
skipped. `requestCaptureBlur` log frequency alone cannot measure filter work.
The generator uses a Window Manager screenshot for the Home quick panel and
`SemGfxImageFilter.applyToBitmap` for the effect. No generator effect log appears
in the measured opaque baseline.

## Actual native-filter probe

A standalone Android Java probe creates a 216 × 468 checkerboard, uses the actual
Samsung filter with a 30-pixel radius and checks changed pixels. All four rounds
returned a bitmap with 91,102 changed pixels. Timings were 211 ms, 11 ms, 13 ms
and 32 ms. The first includes cold initialization. The process printed an
`Initialization of Choreographer failed` warning, but completed with exit zero
and `GENERATED_BITMAP_FILTER_PASS`.

This establishes that the native filter can process a generated bitmap on this
phone. It does not verify screenshot acquisition, panel rendering or smoothness.
SystemUI, floating features, framework hashes and core process IDs were identical
before and after. No app, window-blur property or floating feature changed.

Probe source, DEX, output and immutable receipt are under
`fw-oneui9/work/oneui-shade-20261110/filter-probe/`. Source SHA-256:
`c33c427ef3b7399827df6fb019e651e3c3cd05d61a952694ac8d7b1e66071910`;
probe DEX SHA-256:
`875df4dce681b90af1863ead4aff288c0d42c2952b900ac0e8d79517d8971436`.

## Screenshot transport failure reproduced

A later awake-only run keeps the same APK and protected components. During
injected gestures the Window Manager captures a 216 × 468 background, then
repeatedly throws `RuntimeException: Could not copy bitmap to parcel blob` in
`Bitmap.nativeWriteToParcel → Bitmap.writeToParcel → ScreenshotResult.writeToParcel`.
The captured screenshots end on Home, so this run is not a successful matched
panel comparison. Its 166 / 299 janky frames (55.52%) and 200 ms 90th percentile
record the failing path, not a before/after result. The tracing service is
unavailable: Perfetto cannot connect to `/dev/socket/traced_consumer`. No service
or tracing property was changed to work around that limitation.

A generated-bitmap test reproduces the exact failure independently of SystemUI:

| Probe | Actual outcome |
| --- | --- |
| Normal 8 × 8 and 32 × 32 bitmap parcel | Roundtrip succeeds |
| Normal 64 × 64 and 216 × 468 bitmap parcel | Exact parcel-blob exception |
| Same bitmaps converted with `Bitmap.asShared()` | All roundtrips succeed; file descriptor retained |
| `SharedMemory.create` at 128 / 4,096 / 65,536 / 404,352 bytes | All succeed |

The large-bitmap-to-blob path is broken. These results do not show that all shared
memory or screenshot/filter capabilities are broken. The exact native allocation
or sealing failure is still under investigation; no native compatibility patch
has been applied. The actual service log repeatedly enters this failure during
gestures, but its share of frame delay has not been isolated.

An independent local display capture through the phone's actual
`ScreenCaptureInternal.captureDisplay` API returns a hardware buffer. Converting
it locally to a software bitmap and using the same Samsung filter succeeds at
216 × 468. The cold capture/copy took 385 ms and filter initialization/application
101 ms. No pixel file is saved by this probe. This is a root-process diagnostic;
it does not prove normal SystemUI execution, exclusion of the panel's own layers,
a correctly cached background or smooth animation. An app-only alternative must
verify all of those before promotion. The existing SystemUI permissions already
include `READ_FRAME_BUFFER` and `ACCESS_SURFACE_FLINGER`; no grants were added.

Private immutable receipts are `awake-baseline-receipt.json`,
`parcel-probe/receipt.json` and `local-capture-probe/receipt.json` under the shade
work directory. Each probe retains exact protected hashes and core process IDs.
The awake-only operator also restores the original screen-awake value to zero.
`api-full-path.png` separately verifies a populated full panel opened through the
normal status-bar command, with expanded fraction 1.0; this is not gesture proof.

Probe Java sources are retained in `tools/oneui/shade_probe/`. They require the
installed Android SDK for compilation, D8 conversion, and an authorized
`app_process` diagnostic. The generated probes use no personal media. The local
capture probe reads the current display in memory; it belongs in a controlled
Home scene. An exit-zero observation program records individual failed parcel
cases as well as successful ones; it is not an all-cases-pass test.

## Held original-accessor comparison

The existing `SystemUI.face-nullguard.apk`, SHA-256
`2eb066de109acdf53c0d542a571abddadb274bd86392ae497b1d6e493f857021`, restores the
original transparency accessor. Compared with the opaque baseline, every ZIP
member is byte-identical except `classes4.dex`; its differences are restricted
to that accessor's instruction bytes and DEX integrity header. The face-manager
nullguard remains. The method reads the original stock accessibility setting.

The original-accessor APK trial remains unexecuted while the screenshot transport
failure is assessed. Private `stock_accessor_trial.py` prepares an APK-only bind trial, matched panel
captures and frame timing, with exact owned-mount rollback and original
screen-awake restoration. It checks the real device, active APK, original target
metadata, empty SystemUI preoptimization directory, process identity and APK
visibility in the app namespace before restarting only SystemUI. Existing app
loading and signature enforcement remain unchanged. The modified APK has an
invalid ordinary signature, as already documented for the face nullguard.

Acceptance requires an actual blurred background, legible populated compact
and expanded panels, no SystemUI crash, matched frame measurements and complete
rollback. A native-filter pass or unsupported-window-blur flag alone is not
acceptance. No whole-phone restart, system image promotion or persistent blur
claim follows from this probe.


## Frozen capture-transport candidate (host only)

`tools/oneui/patch_systemui_capture.py` builds a pinned APK that changes only
`WindowManagerScreenShotProvider.getScreenShot()` and adds `m30s` capture helper
classes in `classes2.dex`. It uses the existing Window Manager hardware-buffer
listener API, then copies the buffer to a software bitmap locally. The existing
Samsung filter, forced reduced-transparency accessor and face-manager nullguard
are retained. This first candidate tests transport; restored translucency still
requires the separate original-accessor comparison.

The helper requires the observed SystemUI UID 10168, package and platform-app
security domain, existing capture permissions, display 0, and a valid
NotificationShade surface. It excludes all current SystemUI view-root surfaces,
redacts secure/protected layers and omits system overlays. It checks display
size, rotation and surface identity again before returning the bitmap.
Window Manager dispatch runs on one worker, with a 500 ms callback wait budget;
late/error/cancelled buffers are closed. A pending dispatch keeps the single
flight gate closed, preventing queued retries. Nested cleanup releases software
and hardware bitmaps, then the result's primary and gainmap buffers. A stuck
remote call can disable further capture until process restart. The wait/copy/filter
still runs in the stock synchronous provider path, so this candidate makes no
smoothness claim.

Frozen private artifact `SystemUI.capture-v3.apk` has SHA-256
`4db81d11bac7e7364540979eb65cf4f694b2e2b42451e28eb0e7cebf01a05e08`.
The linked `capture-v3-receipt.json`, `capture-v3-validation.json`,
`capture-v3-host-review.json` and `capture-v3-source/` pin the producer and
verification under the shade work directory. Comparison of all 16,599 original
classes in the changed DEX finds only the intended provider behavior change;
13 classes have normalized assembler-encoding differences. All unrelated ZIP
members, their offsets and the original signing block bytes are preserved.
DEX integrity and 16 KiB native alignment checks pass. The ordinary APK
signature is **invalid**, independently confirmed by `apksigner`; preserving
signing-block bytes does not repair it. No installer, permissions or signature
enforcement change is authorized to make it load.

Four real-provider/ZIP tests, seven callback ownership cases and 100 concurrent
flight-completion cases pass. The pure helpers compile with all warnings treated
as errors; the Android helper compiles against SDK 36. Tests use the pinned
decoded provider via `ONEUI_CAPTURE_PROVIDER`; they reject absent fixtures and
wrong/already-patched inputs.

A separate native probe observes working ashmem read-only protection and denial
of a new writable mapping after protection. A direct memfd future-write seal
fails with `EINVAL`. This does not prove the failed bitmap parcel uses that
memfd path: the observed root-process libcutils backend is ashmem. No native,
kernel, framework, policy or global property patch follows from this result.

`api-panel-baseline-receipt.json` records six matched status-bar API open/close
pairs separately for compact and expanded panels, with 500 ms pauses and metric
reset per scene. Both populated panels reach expanded fraction 1.0; protected
hashes/core PIDs and original screen-awake value 0 are retained. These scenes
provide a comparator for a future transport trial; they are not gesture proof.

Before a live bind, review the frozen candidate and guarded operator. Fresh
serial, active APK, empty stale-preoptimization directory, PID/starttime/UID,
namespace, source inode/hash and rollback ownership checks are required. Actual
normal-SystemUI loading, helper identity checks, own-layer exclusion, buffer
delivery, stock filtering and compact/full rendering must be observed. On any
load or identity failure, restore the original view and restart only SystemUI.
Only after transport works may the separately reviewed original-accessor
comparison proceed. Both trials must restore owned mounts and the original
screen-awake setting. No runtime result or persistent image is claimed here.


## Callback lifetime correction: version 4 (host only)

Review found that version 3 releases its gate when the Binder dispatch returns
and the caller finishes, even if the capture callback is still outstanding.
The v3 regression test reproduces that exact premature release. Version 3 is
held from live use; its frozen APK, source, operator and receipts are retained.

Version 4 requires three terminal events: dispatch return, actual callback
completion, and caller cleanup. The callback records completion in `finally`.
A strong static lease retains the single listener until all three finish; the
lease is retired before admitting another capture. The caller wait remains
bounded at 500 ms. If a callback never arrives, or a dispatch exception leaves
remote completion uncertain, the gate stays closed until process restart. There
is at most one dispatch/listener and no queued retries. Rejection before dispatch
can safely retire the capture after caller cleanup. Late callbacks close their
buffers through the existing ticket; duplicate old events cannot reopen or
retire a later flight.

Five boundary tests cover dispatch return before timeout/late callback, no
callback, callback before dispatch return, error callback and no-dispatch
rejection. All six completion orderings and 100 concurrent three-event cases
pass, alongside the seven ticket lifecycle cases and four provider/ZIP tests.
The original regression fails before the correction and passes afterward.

Frozen `SystemUI.capture-v4.apk` SHA-256 is
`03a8c0794415b7ee2dca7a3bf12ca0db46c3e925bb6f7bc2b158ab1b1f9384a2`.
`capture-v4-receipt.json`, `capture-v4-validation.json` and `capture-v4-source/`
pin the updated producer. All 16,599 original classes are compared again: only
the same capture-provider behavior differs; unrelated APK members/offsets and
signing-block bytes remain exact. DEX integrity and native alignment pass; the
ordinary APK signature remains invalid. There are no enforcement changes.
`capture_transport_v4_trial.py` uses a new v4 stage/receipt and exact hash;
its ownership and independent screen-awake cleanup match the reviewed v3
operator. Four host-only injected cleanup failures pass again. This packet has
not run on the phone and remains subject to host review before the live trial.

## Exact large-bitmap file-descriptor sequence

Independent analysis of the actual loaded Samsung `libhwui` identifies a direct
Bitmap Java Native Interface allocation path for ordinary pixel storage larger
than 12 KiB. With file descriptors allowed, this path creates a memfd with flags
3, writes the pixel bytes and applies seal mask `0x16`. It bypasses libcutils'
ashmem backend; the earlier ashmem probe therefore does not identify this JNI
path's behavior.

The bounded `BitmapSealProbe.c` diagnostic uses fresh file descriptors and
404,352 generated bytes for each control. On this kernel, both memfd creation
and full writes succeed. Mask `0x16` fails with error 22 (`EINVAL`) and leaves
zero seals; control mask `0x6` succeeds and reports exactly those seals. Both
descriptors close successfully. Mask `0x6` omits future-write protection and is
**only a diagnostic control**, not an authorized protection change or fix.

The actual loaded hwui hash matches the analyzed donor library. Private
`exact-bitmap-seal-probe/receipt.json` pins source and binary, selected live hwui
mappings, the kernel and output. Protected hashes/core PIDs and screen-awake
value 0 match before/after. This reproduces the failure in the independently
identified native call sequence; it does not directly trace errno inside the
failing Bitmap JNI invocation. No app, library, framework, policy, global
property or kernel was changed by this diagnostic. The app-only capture trial
continues separately.


## First v4 live attempt: scene check stopped; original view restored

The exact reviewed v4 APK/operator ran once after fresh device, active-APK,
process identity, preoptimization and disk checks. A fresh normal SystemUI
process loaded the candidate view with UID 10168 and its original platform-app
domain. The attempt stopped at the settled-Home check before either API panel
sequence. There are no capture-helper log lines, so neither buffer delivery nor
its runtime identity/permission/exclusion checks have been exercised.

The scene check queried `dumpsys window windows`, which on this build omits focus
declarations. Full window and activity dumps after rollback contain the actual
focused/resumed Home fields and keyguard false. Startup logs also continue
beyond the fixed two-second wait. This is an operator observation/readiness
failure; it does not establish an APK capture failure or success.

The regular unmount returned `EBUSY` while the process held the APK mapping.
Independent screen-awake cleanup still restored 0. A separate cleanup freshly
verified the exact owned mount ID, source, inode/hash and PID 1 namespace, then
used lazy unmount only on that bind and restarted only the guarded SystemUI
process. The original APK hash/inode/mode/owner/label, fresh process view,
protected hashes/core PIDs, complete global mount inventory and awake value
all match the original state. The failed receipt remains unchanged.

Private immutable evidence is `capture-v4-trial-receipt.json`,
`capture-v4-first-failure-runtime.log`, `capture-v4-rollback-receipt.json`,
`capture-v4-trial-summary.json` and the retained window/activity observations
under the shade work directory. No matched frame comparison, translucency,
phone reboot, image promotion or permanent fix is claimed.

A separately pinned v4b operator corrects the observation source, requires
focused and resumed Samsung Home with keyguard false, and waits for observed
SystemUI readiness and a collapsed panel with a bounded identity-checked loop.
Its cleanup permits an `EBUSY` fallback only after repeating every owned-mount
check; source drift refuses detach and cannot skip awake restoration. Six host
cleanup tests and three recorded-dump scene tests pass after failing regression
cases. `operator-v4b-red/`, `operator-v4b-green/` and
`capture-v4b-operator-plan.json` retain producer/test pins. The APK stays exactly
v4 `03a8c079…9384a2`; the operator has a new stage and receipt. A further live
attempt required review/release of this concrete operator; its released outcome
is recorded below.

## Released v4b attempt: expansion check stopped; rollback verified

The exact released v4b operator `0f050b0e…21eb4` ran once with unchanged
capture-v4 APK `03a8c079…9384a2`. Fresh normal SystemUI identity, candidate
view and settled unlocked Samsung Home passed. The first compact-panel check
failed after its fixed 500 ms pause, before screenshots or measured scenes.
Retained trial-process logs show expansion beginning at 21:58:58.890 and
reaching fraction 1.0 at 21:58:59.883. The observation rejected an unfinished
transition; neither capture success nor a capture failure was established.

The same process logs report `blurReduced=true`, `shouldBeGone=true` and
captured-container fraction 0.0. The donor view model uses reduced transparency
to hide that container, and its binder calls the generator only with positive
view alpha and no cached background. This supports a reason why the forced
opaque mode does not exercise the provider. There are no `M30sSceneCapture`
or fatal-exception lines in the retained first-failure log. Actual producer
execution, translucent appearance and matched smoothness remain unverified.

Automatic rollback handled ordinary unmount `EBUSY` by freshly checking the
owned mount ID/source/inode/hash and root namespace before detaching only that
bind. A fresh SystemUI process sees the original APK. Original target bytes,
inode/mode/owner/label, protected hashes/core PIDs, complete raw global mount
inventory and screen-awake value 0 match the before state. Both trial releases
are consumed; no automatic repeat or phone reboot occurred.

Immutable private evidence under `fw-oneui9/work/oneui-shade-20261110/`:

- `capture-v4b-trial-receipt.json`: SHA-256
  `766094b3a85128f503929e82ff2ba4db4aaf7a89e5cc3a3dc7c54fcdd6c535e7`.
- `capture-v4b-first-failure-runtime.log`: SHA-256
  `fd36248c4ef89b1ff9c39a1165a50c5afe837721852b3ca422fda3a55d0e169d`.
- `capture-v4b-trial-summary.json`, `capture-v4b-trial-panel-trace.json` and
  `capture-v4b-blur-path-trace.json` retain restoration and trial-PID extracts.

A host-only comparison APK `1b282cede7c6f6c3f267522b592a438e0b7097e352258c65cc29be0dd97f8049`
restores the exact original `SettingsHelper.isReduceTransparencyEnabled()`
accessor to the capture-v4 APK. Only `classes4.dex` changes; capture helpers in
`classes2.dex`, other members/offsets and signing-block bytes stay exact.
This honors the stock accessibility setting and also affects other SystemUI
blur surfaces that use the accessor. Ordinary APK signature validation fails;
retaining signing bytes is not a valid signature and enforcement stays intact.
The artifact is not released or deployed. The accessor hold needs independent
scope review, and a separately pinned operator must observe warm expansion
within a bound, retain failed dumps before assertions and keep the six measured
500 ms API pairs unchanged. No image or persistent-fix promotion is justified.

`tools/oneui/patch_systemui_stock_transparency.py` reproduces that frozen APK
from the two pinned inputs. Four actual-APK host tests pass without skips:
reproduction and preservation, wrong capture, wrong reference and already
restored input rejection. The original private builder/artifact/receipt stay
unchanged. Android 16 KiB native alignment passes; ordinary APK verification
reports the expected digest mismatch.

The private `capture_stock_v4c_trial.py` is prepared for independent review,
not execution. It uses a new receipt/stage and the comparison APK. Its warm
panel observation is identity checked and bounded to ten seconds, saves raw
dumps before deciding readiness, and checks capture logs from the exact trial
process before measurement. A helper warning or missing normal-identity PASS
stops the attempt. Warm observation stays outside the unchanged six open/close
API pairs with 500 ms pauses. Five scene tests and eight cleanup tests pass;
red/green evidence includes slow/never expansion, process drift, foreign PASS,
first helper failure, retained failure logs, log-collection failure and refusal
to detach after an unmount error other than `EBUSY`. Prior reviewed ownership
and independent awake restoration remain. This is host evidence only.
