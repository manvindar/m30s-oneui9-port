# Samsung Camera profile compatibility — HAG-11

Status: **host validated, runtime unverified**. No phone operations were performed
by the camera temp. Pam is the sole device writer. This is an XML profile
candidate for the installed Samsung Camera 17.0.00.85, not a claim that the
camera is repaired. Generated donor files, APKs, images and logs stay private
under ignored `work/` directories.

## Evidence and scope

The retained `fw-oneui9/work/systemui-nullguard-20261109/camera/live-camera.txt`
records `PrepareMakerRequest` failing with `picture size is not supported -
4080x3060`, `cameraId=BACK`, `frontCameraResolution=4128x3096`. Permissions and
AppOps were already allowed. The original donor image's
`/system/cameradata/camera-feature.xml` contains those exact sizes.

Offline apktool 3.0.3 disassembly of the original APK confirms:

- `c5/i.g()` selects `/system/cameradata/<first four model characters after the
  hyphen>` when that directory exists, otherwise `/system/cameradata`.
- `c5/h.accept()` accepts filenames starting with `camera-feature`; the loader
  selects the first matching file. Do not leave a second matching backup file
  or a stale model-specific override in that directory.
- `c5/i` reads each `local` element and its attributes. `c5/f` reads photo sizes,
  normal front ID, ultra-wide ID, crop and high-resolution capabilities from
  these fields. `c5/f.Y0()` uses floating-feature IDs when logical-camera support
  is enabled, otherwise camera-profile IDs.
- `j9/e2` already contains every selected M30s size constant. The APK needs no
  code, signature or permission change.
- `c5/f.Z1()` returns an empty string for a missing high-resolution field;
  `SUPPORT_BACK_HIGH_RESOLUTION` is false when that string is empty.
- `j9/x` uses `FRONT_NORMAL_CAMERA_ID` when configured; `FRONT_WIDE_CAMERA_ID=-1`
  leaves the additional front-wide feature unavailable.

These are static observations from ordinary offline tools. REA's
`inspect_android_package` was rejected by the client before execution with
`MCP tool call requires approval, but approval policy is never`; no REA evidence
or execution claim is made.

The full retained `camera.txt` static HAL metadata supplies these mappings:

| Role | ID | Facing | Focal length | 4:3 | 16:9 | Square | Full ratio |
|---|---|---|---|---|---|---|---|
| Rear normal | 0 | BACK | 4.6000 mm | 4000×3000 | 4000×2250 | 2992×2992 | 4000×1844 |
| Front normal | 1 | FRONT | 3.4000 mm | 3824×2868 | 3824×2152 | 2864×2864 | 3824×1764 |
| Rear ultra-wide candidate | 50 | BACK | 1.4200 mm | 3264×2448 | 3264×1836 | 2448×2448 | 3264×1504 |

Camera 2 faces FRONT with 4608×3456 JPEG, so donor floating-feature ultra-wide ID
2 is invalid. The donor camera profile's ultra-wide ID 58 and macro ID 60 are
absent from this vendor. ID 52 faces BACK and exposes 2576×1932 with focal length
1.9000 mm; its role is unverified and it is not assigned as a macro. IDs 20/23
share the rear-normal characteristics and are not selected. ID 50's shorter
focal length and reported sizes support the ultra-wide interpretation; actual
field of view and successful preview still need runtime confirmation.

The patch changes only named camera XML fields and the three camera ID fields
in `floating_feature.xml`. It corrects all normal photo ratios and video JPEG
snapshot sizes, maps rear/front/ultra-wide to 0/1/50, disables the absent macro
path, and removes donor high-resolution and front crop sizes. Front dynamic
field of view and sensor crop stay disabled for the initial normal-front test;
the additional front ID 2 is unverified. Other modes, processing libraries,
permissions, framework, SystemUI, fingerprint and thermal services are not
edited. Processing ABI or vendor-tag incompatibilities may remain after the
known size error is fixed.

## Reproduce on the host

Run from the repository. Set `CAMERA_EVIDENCE` to Pam's retained evidence
directory and `DONOR_IMAGE` to the original private donor image. Outputs must be
new directories; do not overwrite a previous candidate.

```sh
CAMERA_EVIDENCE=/Users/manvindar.singh/Aistuff/m30s-pixel-port/fw-oneui9/work/systemui-nullguard-20261109/camera
DONOR_IMAGE=/Users/manvindar.singh/Aistuff/m30s-pixel-port/fw-oneui9/work/out/system-oneui9.img
E2_DEBUGFS=/opt/homebrew/opt/e2fsprogs/sbin/debugfs
mkdir -p work/camera-repair
"$E2_DEBUGFS" -R 'dump /system/priv-app/SamsungCamera/SamsungCamera.apk work/camera-repair/SamsungCamera.apk' "$DONOR_IMAGE"
"$E2_DEBUGFS" -R 'dump /system/cameradata/camera-feature.xml work/camera-repair/camera-feature.xml' "$DONOR_IMAGE"
apktool d -f -o work/camera-repair/decoded work/camera-repair/SamsungCamera.apk
python3 -m unittest discover -s tools/oneui -p test_camera_profile.py -v
python3 tools/oneui/camera_profile.py \
  --camera-xml work/camera-repair/camera-feature.xml \
  --floating-xml "$CAMERA_EVIDENCE/floating_feature.xml" \
  --camera-dump "$CAMERA_EVIDENCE/camera.txt" \
  --apk work/camera-repair/SamsungCamera.apk \
  --decoded-apk work/camera-repair/decoded \
  --out-dir work/camera-repair/profile
```

The generator rejects incomplete metadata, missing/duplicate donor fields,
incorrect lens facing, an ultra-wide lens without a shorter focal length,
unsupported JPEG aspect ratios or preview size, a changed donor APK, and sizes
missing from the donor APK's enum. It preserves unrelated XML fields and checks
that preservation before writing. Twelve host tests cover ID parsing across
`dumpState` boundaries, wrapped arrays, selection, unsupported maps, missing
metadata and preservation.

Observed private inputs and outputs on 2026-11-09:

| File | SHA-256 |
|---|---|
| Original SamsungCamera.apk | `fa1b4d12272fbc8319e7b783f5b1062ca76183e945216bbe0e80c2164d3e5dbf` |
| Original camera-feature.xml | `684219c18f72edf189777ac1210ceb5897b38ef4187b93983cc75da103cd69e7` |
| Generated camera-feature.xml | `94e11cedcb35ad70829ce5ba7831700728d2e267d0dc332f15c99c29e6b709a5` |
| Generated floating_feature.xml | `26a2badaad735f3fa0bf91e22700ebc72f270ac47d08f74b0f4cac18bd6c692a` |

`receipt.json` records the input dump digest, selected metadata, every changed or
removed field, and output digests. The source contains no donor XML or binaries.

## Parent-run preview packet

Pam runs this on serial `RZ8M9187SXD` only. Preserve the current stable
no-KG + SystemUI nullguard image. No flash, reset, app-data clear, permission or
privacy change is required for this first test. No `/sdcard`, `/storage/*`,
`/data/media`, shutter press or video recording. This temp must not run it.

First collect baseline identity, process IDs and hashes into a new private host
evidence directory. Confirm shell is already root; if it is not, stop and let
Pam choose the established root route (do not restart adbd or alter policy).

```sh
CAMERA_ADB=/Users/manvindar.singh/Library/Android/sdk/platform-tools/adb
"$CAMERA_ADB" -s RZ8M9187SXD shell id
"$CAMERA_ADB" -s RZ8M9187SXD shell getprop ro.vendor.product.model
"$CAMERA_ADB" -s RZ8M9187SXD shell getprop sys.boot_completed
"$CAMERA_ADB" -s RZ8M9187SXD shell pidof system_server com.android.systemui
"$CAMERA_ADB" -s RZ8M9187SXD shell 'find /system/cameradata -maxdepth 2 -type f -name "camera-feature*"'
"$CAMERA_ADB" -s RZ8M9187SXD shell 'sha256sum /system/cameradata/camera-feature.xml /system/etc/floating_feature.xml /system/priv-app/SamsungCamera/SamsungCamera.apk /system/priv-app/SystemUI/SystemUI.apk /system/framework/framework.jar /system/framework/services.jar'
```

Confirm the app reads the base profile directory: no matching model-specific
override, exactly one camera-feature file. Confirm the phone's two profile
digests match the generator inputs. If they differ, regenerate from the current
files so unrelated parent changes are retained. Capture the actual mode,
owner/group and SELinux label with `ls -lnZ` for both files.

For a reversible first test, Pam can stage the two generated files in a new
`/data/local/tmp/camera-profile-test` directory and bind-mount each over its
original system path in the root namespace. Preserve owner/group, modes and
labels using `chown --reference`, `chmod --reference` and `chcon --reference`
if available; otherwise use the captured exact attributes. Confirm the mounts
and hashes in the camera process's mount namespace. Do not remount or write the
original system partition for the preview test. Do not create another
`camera-feature*` filename within `/system/cameradata`.

Parent commands after those gates (the directory must be new, not reused):

```sh
"$CAMERA_ADB" -s RZ8M9187SXD shell mkdir /data/local/tmp/camera-profile-test
"$CAMERA_ADB" -s RZ8M9187SXD push work/camera-repair/profile/camera-feature.xml /data/local/tmp/camera-profile-test/camera.xml
"$CAMERA_ADB" -s RZ8M9187SXD push work/camera-repair/profile/floating_feature.xml /data/local/tmp/camera-profile-test/floating.xml
# Apply the captured owner/group/mode/label before mounting, then:
"$CAMERA_ADB" -s RZ8M9187SXD shell 'mount --bind /data/local/tmp/camera-profile-test/camera.xml /system/cameradata/camera-feature.xml'
"$CAMERA_ADB" -s RZ8M9187SXD shell 'mount --bind /data/local/tmp/camera-profile-test/floating.xml /system/etc/floating_feature.xml'
"$CAMERA_ADB" -s RZ8M9187SXD shell 'am force-stop com.sec.android.app.camera'
"$CAMERA_ADB" -s RZ8M9187SXD shell 'am start -W -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n com.sec.android.app.camera/.Camera'
```

Collect a bounded host-side logcat stream without clearing existing logs, then
inspect only preview. Use the visible lens/ratio controls or their checked UI
hierarchy; do not guess tap coordinates near the shutter. Test rear normal,
front normal, then ultra-wide, each for at least 30 seconds. For each lens,
select 4:3, 16:9, square and full ratio and return to 4:3. Front stays on normal
ID 1. No switch to recording or capture modes is needed.

Pass gates:

1. The new camera process sees both generated XML hashes and logs the expected
   profile path. If a bind mount is invisible to that process, stop; the test
   did not apply the candidate.
2. Device opens are BACK/0, FRONT/1 and ultra-wide/50. Selected sizes match the
   receipt. No unsupported picture-size exception, `CONNECTING->SHUTDOWN`,
   `Camera failed`, native camera crash or new framework/vendor-tag exception.
3. Live previews visibly update for all three lenses. ID 50 has a wider field
   of view than ID 0. Camera service has a repeating preview stream; a process
   merely remaining alive is insufficient.
4. Reopen the app twice without clearing its data. Existing stored preferences
   must not force an old unsupported size. If they do, record that separately;
   do not reset app data or silently declare the profile fixed.
5. Over at least five minutes, `boot_completed=1`, system_server and SystemUI
   remain stable; their original hashes plus framework/services/APK hashes are
   unchanged. Fingerprint and thermal-service checks remain Pam's existing
   acceptance gates; XML-only generation has not executed those checks.

Rollback the test by force-stopping only Samsung Camera, unmounting the two
bind mounts, verifying both original profile hashes and reopening the app if
desired. Retain logs and staged files until Pam records the result. Never kill
system_server, camera HAL or unrelated phone processes to make this test pass.

If previews pass, bake only these two XML changes into an APFS-cloned copy of
the latest stable parent image, preserving each file's original debugfs inode
mode, uid/gid and SELinux xattr. Compare the replacement bytes to the receipt,
run `e2fsck -fn`, and prove the original Samsung Camera, nullguard SystemUI,
framework, services, SDHMS, fingerprint artifacts and runtime APEX hashes are
unchanged before Pam uses the established system-only flash packet. This temp
has not staged or flashed such an image.

## Alternative donor search

The owner suggested a similar Samsung camera layout, then requested searching
any Android 17 phone. The temp has no web-search tool and its broker requests
failed (old URL refused; refreshed URL `Operation not permitted`). A request
with the exact owner steering was sent to Pam for the network-capable search.
No alternative Android 17 donor has been verified here.

The already-local A26 donor APK reports minimum and target SDK 37, version
17.0.00.85. An app from an arbitrary Android 17 phone is not a drop-in Samsung
Camera substitute: compare its private framework APIs, native libraries,
vendor tags and profile reader as well as sensor sizes and ID mapping. The
stock M30s firmware is present locally as a compressed system image but has
not been extracted or evaluated for this task; its older app is not established
as compatible with the Android 17 Samsung framework.
