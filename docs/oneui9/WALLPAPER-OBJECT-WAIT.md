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

## Parent process-scoped availability trial

The global image remains **unflashed**. A narrower runtime trial now hides the
JNI entry only in the existing DressRoom process's mount namespace. The helper
source is in [wallpaper_scope_probe](../../tools/oneui/wallpaper_scope_probe/).
It makes a temporary library-directory view using 1,411 original file bind
mounts, six directories and seven original symlinks, omitting exactly the JNI
filename. It copies no library payload and modifies no system file or APK.
Directory/symlink ownership, mode, labels and timestamps are preserved; regular
file bind mounts expose the original inodes and bytes.

The first helper experiment used a regular proc-file mask. Actual Android
`File.exists` still returned true, so that approach was rejected. The new
helper-only mirror test returns `exists=false directory=false gate=false` for
the omitted JNI entry and true for the retained core library. Core, libmpbase,
libandroid_runtime and libstagefright hashes match the original namespace.
The original namespace, JNI hash and core process IDs are unchanged. The
test asserting an unavailable gate failed on the first approach and passed
on the mirror. A separate wrong-process identity test failed before the
identity guard was implemented and now rejects PID 1 with exit 2.

App mode requires the exact DressRoom process name, its freshly measured mount
namespace and exactly one existing member of that namespace. It refuses a
missing/changed JNI or duplicate trial. Rollback checks that the visible
library-directory device and inode equal the owned task mirror before detaching
it. The originally applied helper had two error branches that bypassed cleanup;
they are corrected in the separate hardened checkpoint described below. Default mode
always creates a new helper namespace and cannot alter an existing app view.

The owner answered Ready for the test. Fresh gates identify PID 28619 as
DressRoom, alone in `mnt:[4026534143]`, with unchanged original APK/JNI hashes.
The bounded app-only mount succeeds. A Java probe inside that namespace confirms
the availability gate is false; the original global JNI/APK, four retained
library hashes and system_server/SystemUI/Bluetooth process IDs remain unchanged.
No wallpaper-save, whole-phone restart or persistent repair was verified during
this trial. At 23:41 UTC, fresh inspection found Home, unchanged wallpaper IDs
22/21 and no DressRoom process. Android's event log records PID 28619 killed
as `empty #31` at phone time 16:41:52, followed by `am_proc_died`. This removed
the temporary process namespace naturally; no restore command was issued to a
missing process. Original global APK/JNI hashes and core process IDs still match.

This is a volatile process view. Process exit or reboot removes it; it is not
integrated into init or the firmware builder. Object/depth cutouts are unavailable
inside this DressRoom process during the trial. Other app namespaces retain
their original library view. The temporary plugged-in screen-awake value 3 has been restored to its original
value 0 and verified. The same owner preview must be reopened before a fresh
comparison; Home alone cannot establish success.

Private source hashes, red/green receipts, app preflight, apply receipt, namespace
probe and live logs are under
`fw-oneui9/work/wallpaper-object-native-20261109/scope-probe/`. The repository
helper bytes match the compiled private source recorded by the app receipt.
The prior operator commands are shown below for provenance. PID 28619 has exited;
**do not run these commands with its stale identity**. Any fresh trial requires
new process, namespace, hash and exclusive-membership gates:

```sh
task_adb=/Users/manvindar.singh/Library/Android/sdk/platform-tools/adb
task_serial=RZ8M9187SXD
task_helper=/data/local/tmp/pam-object-scope-probe-20261109/dressroom_helper
# Use only after fresh identity/hash/exclusive-namespace gates and owner UI readiness.
"$task_adb" -s "$task_serial" shell "$task_helper --apply 28619 mnt:[4026534143]"
# Roll back the owned view after the bounded trial; refuse a changed PID/namespace.
"$task_adb" -s "$task_serial" shell "$task_helper --restore 28619 mnt:[4026534143]"
"$task_adb" -s "$task_serial" shell settings put global stay_on_while_plugged_in 0
```

The apply command above ran once. Its process view expired naturally when the
process exited. Private `expired-trial-receipt.json` records the event log,
current hashes, unchanged wallpaper IDs and restored screen-awake setting.
Recompile with the installed Android NDK's
`aarch64-linux-android26-clang -O2 -Wall -Wextra -Werror`; compile PamPathProbe
with `javac --release 8` and SDK `d8 --min-api 26`. Only the generated binary/DEX
and probe script are staged in the named private phone scratch directory.

## Separate hardened helper checkpoint

The original app-applied source and receipt remain unchanged: producer SHA-256
`d7693a7bfc0ead1f04ed4d49057ddf1345b366ec8906fab5b2f46103897d3f75`.
The new source and binary are separate from that completed trial. The original
app binary on the phone was not replaced.

The path-overflow and unexpected-file-type failures now call the common owned
rollback. Rollback detaches the recursive library view and task mirror, including
its nested file binds, and removes a newly created empty mountpoint. A failed
detach reports failure; it does not silently retry. Helper-only mode waits for
its Java probe, rolls back on either probe success or failure, and returns the
probe's status. Apply success intentionally retains the process view until its
guarded restore or process exit.

Apply/restore now require the freshly captured process starttime (Linux process
stat field 22) and user identifier (UID) 1000. The helper checks all four process
UIDs, starttime, exact command line, expected namespace and exclusive target
membership before entering the namespace, and again after entering it, before
any owned mount. It rejects its caller's namespace. Starttime protects against
process identifier reuse; a namespace inode by itself can be recycled after an
old namespace dies. APK/JNI hashes, actual foreground preview and active package
path remain mandatory outer packet gates before any app trial.

`test_cleanup.c` exercises real mounts in a newly created private helper
namespace, with a parent holding that namespace to inspect it after the child
fails. Before the fix both failure paths left two task mounts and covered the
original library directory. After the fix both return exit 1, leave zero task
mounts and restore the original directory inode/device. Additional tests reject
a wrong UID and stale process starttime with exit 2. A positive UID/starttime
case passes, with the starttime independently checked against raw process stat. A helper-only full mirror
run passes the Java absence gate and retained library hashes. Exact global mount
inventory, core process IDs, original APK/JNI/library hashes and screen-awake
setting match before/after. No DressRoom mount or wallpaper apply occurred in
these tests.

Build both source files with the NDK command documented above. Private immutable
proof is under `fw-oneui9/work/wallpaper-object-native-20261109/scope-hardened/`:
`red.log`, `green.log`, frozen sources/binaries, `hardened-receipt.json` and
the expanded five-check `hardened-receipt-v2.json`.

Pinned new source SHA-256:
`23fed0a43713e35a459f2cb75c5e04ff8055fce762bceddf1ce4b2746f6211c2`;
new operator binary SHA-256:
`db94746f742b5a9db720e98a216ebf7b1c25235c6d258c70f80a7f7854d2859d`.

New operator interface, **for a fresh reviewed app packet only**:

```sh
# Values must come from a fresh, recorded identity and protected-hash preflight.
task_hardened_helper=/data/local/tmp/pam-object-scope-probe-20261109/dressroom-helper-hardened
# The previous PID 28619 / namespace tuple must not be reused.
"$task_adb" -s "$task_serial" shell -T \
  "$task_hardened_helper --apply $task_pid '$task_namespace' $task_starttime 1000"
# Same recorded PID, namespace and starttime, checked again before restore.
"$task_adb" -s "$task_serial" shell -T \
  "$task_hardened_helper --restore $task_pid '$task_namespace' $task_starttime 1000"
```

The hardened app interface has not been exercised against DressRoom yet.
The pending acceptance remains the owner's same image/frame/target, actual
DressRoom support false, no object-wait state, Done dismissal and changed
wallpaper identifier. No persistent capability change or global fallback flash
is approved by these helper tests.

## Actual owner preview Apply passes with the scoped fallback

On 2026-11-10 the owner reopened the original pink dog frame preset. The fresh
preflight identified DressRoom PID 15023, starttime 2051098, UID 1000 and
exclusive namespace `mnt:[4026534153]`, with the pinned original system APK/JNI
and separately reviewed helper hashes. The preview already had target `which=7`
(both Home and Lock); no target, image, frame or colour selector was changed.

The reviewed app-only mirror applied once. After one Done tap, actual DressRoom
logs at phone time 20:44:03.298 report `isObjectCaptureSupported, isSupported: false`.
At 20:44:03.302 the save path reports `saveObjectImageAndBounds is false. false`,
and 20:44:04.251 reports `doSetWallpaper. SAVING`. The bounded post-tap log
contains no `SAVING_WAITING_OBJECT`. The applying screen dismissed to Wallpaper
and style, and both thumbnails show the selected dog/frame. The native save
request retained `targetWhich=3` / `which=7`; the shared Home+Lock wallpaper
identifier is now 24, replacing the earlier separate Home 22 / Lock 21.

Guarded restore with the same PID/starttime/namespace returned exit 0. The JNI
file availability is true again in DressRoom; task mirror mounts are absent.
Original APK/JNI/core-library hashes, core PIDs and global mount inventory
match exactly before/after. The temporary screen-awake value is restored to
0. The selected wallpaper remains visibly rendered on actual Home after
rollback; the existing sparse launcher layout is unchanged.

This proves the ordinary-image fallback completes this previously stalled
frame save. It does not repair the native object producer, install a persistent
new-edit fix or establish reboot persistence. Separate physical keyguard and
fingerprint behavior remain owner tests. The original signed APK and shared
libraries remain unchanged; the global fallback image was not flashed.

Private immutable proof: `scope-owner-trial-20261110/app-trial-receipt.json`,
`apply-dressroom.log`, `original-preview.log`, `trial-assessment.json`, under
`fw-oneui9/work/wallpaper-object-native-20261109/`; screenshots/XML are under
`work/wallpaper-deps-20261109/` with the `scope-*-20261110` names. The assessment
pins the source captures and receipts by SHA-256.

The owner subsequently reports the applied result working. A separate, pinned
[app-only capability candidate](WALLPAPER-APP-GATE.md) is host tested and ready
for root review; it has not been installed or included in an image.
