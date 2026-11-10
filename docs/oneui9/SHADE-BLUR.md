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
to that accessor's instruction bytes and DEX integrity header. The fingerprint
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
