# Wallpaper apply waits for an object result

The owner’s apply attempt reaches `SAVING_WAITING_OBJECT`. In the original
DressRoom APK, that state prevents the apply call until the object-result
callback arrives. This explains the applying screen. It does **not** establish
that the concurrent missing SNAP service caused the missing callback.

Offline diagnosis and a guarded fallback **plan** only. No phone operation,
image build, APK modification, signature change or runtime success is claimed.

## Saved evidence

`fw-oneui9/work/wallpaper-deps-20261109/owner-apply-watch.log` covers
15:49:36.093–15:50:36.040 on November 9. SHA-256:
`a8e13945be0da980a8bde0455ce6899ec6dffe67e8e08f80085ca4dc9aaa2545`.

- Line 83: DressRoom PID 28619 reports ArcSoft capture supported.
- Line 84, 15:49:36.609: `saveObjectImageAndBounds` says the object result is
  absent and needs to wait.
- Line 393: ordinary image saving completes.
- Line 406, 15:49:37.603: `doSetWallpaper. SAVING_WAITING_OBJECT`.
- This particular capture contains no `runGetObject`, `initObjectCapture`, or
  `captureObject done` records. It starts after the editor was opened; absence
  here cannot identify where the producer stopped.
- Separate PID 19267 repeatedly requests
  `vendor.samsung.hardware.snap.ISehSnap/default`, which init cannot find.

## Exact APK path

Decode the supplied original `experience-20261109/DressRoom.apk` with
`apktool d -r` (Apktool 3.0.3). Locations below refer to that output. Pinned
method hashes and a machine-readable plan are in
[wallpaper-object-plan.json](wallpaper-object-plan.json).

1. `ObjectCaptureProvider.getInstance`, `smali_classes2/com/samsung/android/app/sdk/deepsky/objectcapture/ObjectCaptureProvider.smali`:
   `VIDEO_CONFIG_VIDEO_CLIPPING_MODE` containing `unifiedclipper` selects Srib;
   otherwise it constructs ArcSoft. The current floating-feature file has no
   clipping-mode value and selects ArcSoft, consistent with the saved log.
2. `ArcSoftObjectCaptureImpl.isObjectCaptureSupported`, line 1694, calls
   `ArcObjectCaptureUtil.isSupportObjectCapture`, line 44 in
   `smali/com/arcsoft/libobjectcapture/ArcObjectCaptureUtil.smali`.
   This returns true only when **both** `/system/lib64/libobjectcapture_jni.arcsoft.so`
   and `/system/lib64/libobjectcapture.arcsoft.so` exist and are not directories.
   It does not test the engine, hardware, SNAP service, or an XML enable flag.
3. `d7/l.b()` calls that capability method. `c7/b0.D1()`, line 213, uses it to
   set `U1`, the controller’s object-capture support field.
4. `c7/b0.q3(Size)`, line 3832, checks support, `U1`, and the null
   `o6/d.y` object result. When all three conditions hold, it changes `E1` to
   `SAVING_WAITING_OBJECT`, logs the observed wait, and returns null.
5. `c7/b0.H1()`, line 779, invokes `P2()` only when `E1 == SAVING`.
   The observed waiting state therefore returns without applying.
6. `c7/w.run()`, line 30, submits the object request through `d7/l.a()`.
   Its unsupported branch calls `h3()`, `g3(null)`, and `x0()` instead of
   submitting capture. The worker in `androidx/work/impl/d.run()` runs capture,
   face analysis and image categorization before calling its consumer.
7. The consumer in `c7/z.accept()`, around lines 3199–3288, calls
   `onObjectCaptureFinish`, changes a waiting controller back to `SAVING`,
   saves its object data and calls `P2()`.

No configuration-only XML fallback was found in this traced gate.
`SEC_FLOATING_FEATURE_COMMON_DISABLE_NATIVE_AI` gates other AI features but
does not reach `ArcObjectCaptureUtil.isSupportObjectCapture`. Changing the
clipping mode would select a different capture engine, not disable capture.

## SNAP is a separate compatibility gap

The saved stock vendor manifest, `work/ref/vendor/etc/vintf/manifest.xml`
lines 376–384, declares **Hardware Interface Definition Language (HIDL)**
`vendor.samsung.hardware.snap@1.2::ISehSnap/default` over `hwbinder`.
The missing donor request is **Android Interface Definition Language (AIDL)**
`vendor.samsung.hardware.snap.ISehSnap/default`. The donor supplies the V3 AIDL
stub; these are different interfaces and transports. Registering the legacy
service under the new name would not make their transactions compatible.

The traced ArcSoft capture path calls `ArcObjectCaptureWrapperImpl.capture`
and `ArcObjectCaptureJNI.OBJECT_CAPTURE_Process` directly. Its ELF
`DT_NEEDED` dependencies, checked with the Android Native Development Kit’s
`llvm-readelf -d`, are:

| Library | Direct dependencies |
| --- | --- |
| `libobjectcapture_jni.arcsoft.so` | `liblog`, `libjnigraphics`, `libobjectcapture.arcsoft`, `libmpbase`, `libm`, `libdl`, `libc` |
| `libobjectcapture.arcsoft.so` | `libmpbase`, `liblog`, `libc`, `libm`, `libdl` |

Neither directly links the SNAP AIDL client. This is a bounded observation;
dynamic loading and all transitive native calls were not recovered. The saved
logs contain no DressRoom thread stack or IPC trace connecting its request to
PID 19267. SNAP causality remains **unproven**. Do not modify framework,
vendor interfaces, service registration or policy on the strength of these logs.

## Smallest signature-preserving availability candidate

[wallpaper_object_fallback.py](../../tools/oneui/wallpaper_object_fallback.py)
only emits a plan. It applies nothing and is not integrated into the image
builder. It pins the donor APK, five decoded method bodies, and JNI library;
it rejects a configuration that selects Srib.

The plan relocates the original 240,232-byte JNI library from
`/system/lib64/libobjectcapture_jni.arcsoft.so` to
`/system/etc/m30s-disabled-features/libobjectcapture_jni.arcsoft.so`, retaining
its bytes, mode, ownership and label. Rollback restores the original path.
This makes the original capability check false and bypasses the object wait.
**A global relocation also disables ArcSoft capture in other consumers.**
It is a capability reduction, not an XML tweak or a repair of the native engine.
Keep it opt-in; first evaluate a reversible, process-isolated availability
trial if Pam can establish its namespace scope. No mount recipe is supplied or
claimed tested here. A zero-byte regular-file overlay is ineffective: the
original gate checks existence, not content or size.

APK, framework, signatures, floating features, camera profile, permissions,
authentication and user media remain outside this candidate. The static
prediction is limited to bypassing this wait; another save dependency may fail.

## Host validation and remaining runtime check

Five focused tests pass against the supplied real donor, with zero skips.
They execute the original availability-gate smali in a small host interpreter,
verify both-file presence, empty-file versus directory behavior, reversible
relocation with unchanged JNI bytes, the pinned wait/apply/unsupported branches,
and rejection of an altered native input. They do not execute Android or JNI.

Reproduce after decoding the APK and extracting the exact JNI library with
`tools/oneui/erofs.py` from the original donor `work/img/system.img`:

```sh
WALLPAPER_DONOR_APK=/absolute/path/DressRoom.apk \
WALLPAPER_DONOR_JNI=/absolute/path/libobjectcapture_jni.arcsoft.so \
WALLPAPER_DECODED=/absolute/path/apktool-output \
WALLPAPER_FLOATING=/absolute/path/current-floating_feature.xml \
python3 -m unittest discover -s tools/oneui -p test_wallpaper_object_fallback.py -v
```

Pam’s acceptance check remains the owner’s **same image/frame and target**:
open a fresh editor, prove support is false and the object wait is absent,
press Done, observe applying dismiss and the actual wallpaper identifier change,
then verify Home/lock appearance and normal-restart persistence. Recheck the
prior built-in preset path. Capture the first new failure if it still stalls.
Do not label successful host tests or the earlier preset save as that acceptance.

For the native root cause, a fresh request-start log plus DressRoom worker
stacks is still needed to distinguish init, capture, categorization, cancellation
and callback delivery. This desk task did not acquire those device observations.

## Parent review and host candidate

Five real-donor checks pass again after a fresh parent Apktool decode. Parent
process maps show both ArcSoft object-capture libraries actually loaded in
DressRoom; a missing loader dependency is not established. A bounded DEX
literal scan of all 348 donor APKs finds related code in 11 packages: HoneyBoard,
SmartCapture, StickerCenter, VideoTrimmer, DressRoom, PhotoEditor, PhotoRemaster,
Contacts, Gallery, VideoPlayer and vexfwk. This scan identifies potential
consumers, not measured use or guaranteed safe fallback in each app.

An unflashed parent candidate relocates only the pinned JNI file as described
above. It is cloned from the working wallpaper/Bluetooth image, SHA-256
`2c8bd3d67a376282ce6654f3945f307f1db7256ac227696d8326d54f9cb01d0f`.
Private candidate:

```text
/Users/manvindar.singh/Aistuff/m30s-pixel-port/fw-oneui9/work/out/system-oneui9-wallpaper-basic.img
SHA-256 f768585a84d1f776a6cad7d26ab55200c5078c90b936de027e8b07fb320b8a3c
Size 5,033,164,800 bytes
```

`e2fsck -fn` exits 0. All 40 baseline protected/restored/dependency hashes,
the original ArcSoft core library and the relocated JNI bytes pass (42 checks).
The original JNI path is absent; its backup retains mode 0644, owner/group 0,
original timestamps and `u:object_r:system_lib_file:s0`. The image has
31,637,504 free bytes. Host windows 0/3/7/8/16/18 differ; these are host
comparisons, not phone readbacks. The source and rollback image remain intact.

The private composer, command log, filesystem-check log, candidate receipt,
native dependencies, process maps and consumer inventory are retained under
`fw-oneui9/work/wallpaper-object-native-20261109/`. A metadata parser stopped
the first composition before image edits; the unchanged task clone was
hash-verified and discarded before the corrected run.

This is a **global capability reduction awaiting scope review**, not a deployed
wallpaper fix. No phone mount, file relocation, flash or restart was performed.
DressRoom has a distinct mount namespace, but no overlay filesystem is
registered in the saved `/proc/filesystems` output; an isolated mount trial was
not implemented or attempted. The parent's next decision is whether this global
fallback is acceptable or a narrower runtime remedy is required.

If this exact candidate is accepted, the existing system-only helpers in
[FACE-REFLASH.md](FACE-REFLASH.md) provide serial, vendor, TWRP, resolved
partition/size, unmounted, write and all 19 readback gates:

```sh
task_image="$PWD/fw-oneui9/work/out/system-oneui9-wallpaper-basic.img"
task_sha=f768585a84d1f776a6cad7d26ab55200c5078c90b936de027e8b07fb320b8a3c
task_verify_host
task_enter_recovery
task_write_verify_system
"$task_adb" -s "$task_serial" reboot
```

Rollback uses the same gates with `system-oneui9-wallpaper.img` and its
`2c8bd3d…` hash above. Neither packet has been run for this candidate. Before
completion, require the owner's exact stalled apply path, actual identifier
change, normal-restart persistence, prior preset/editor checks and at least
300 seconds of core/Bluetooth/fingerprint/SDHMS observation. Also check basic
launches and crash logs for retained potential consumer apps. No photo, message,
contact, history or media content needs to be opened for those basic checks.
