# Samsung Camera lens switching — HAG-11

Status: **host validated, runtime unverified.** Desk work only; no phone, adb,
policy, auth or media access. Pam is the sole device writer.

## Symptom

PHOTO or VIDEO: tap 2x, then 1x, and the ultra-wide lens opens instead of the
main lens. The checked UI tree and screenshot show two buttons only:
`Ultra wide lens` (label "1", content-desc "Zoom 1") and `Telephoto lens`
("2"). Expected: 0.5 ultra-wide, 1x main, 2x digital.

## Root cause (traced in Camera 17.0.00.85, APK sha256 `fa1b4d12…5dbf`)

Logcat from the live camera, repeated in every run since 12:35:

    ZoomPresenter: buttonList=[[BACK_CAMERA_ZOOM_WIDE, 1000], [BACK_CAMERA_ZOOM_TELE, 2000]]

1. `ud/m.n()/o()` builds the lens list from `[WIDE, NORMAL, NORMAL_X2, TELE, …]`.
   The WIDE button is listed because `BACK_WIDE_CAMERA_ID=50` makes
   `SUPPORT_BACK_WIDE_CAMERA` true. NORMAL is the constant 1000. A value that is
   already in the list is skipped.
2. The WIDE value is `cd/a.e()` → `n8/e0.E(BACK_WIDE)` → `n8/w1.b()` →
   `s8/d.j()` → vendor tag `samsung.android.scaler.availableMinDigitalZoomList`
   of camera 50, times 1000.
3. This HAL reports every physical camera in its own frame. `camera.txt`:
   camera 0 min zoom 1.0, camera 50 min zoom 1.0 (all list entries 1.0). Only
   the hidden logical camera 20 (physical ids 0+50) reports 0.5, and only for
   photo, not video (video entry 1.0). So WIDE=1000 collides with NORMAL=1000,
   WIDE wins, NORMAL is dropped, and the first button is the ultra-wide lens
   labelled "1".
4. Routing is by value: `t9/i.p()` sends the lens to `BACK_WIDE` when
   `value == vc/k.B()`, and `B()` is the same 1000. Tapping "1" therefore always
   selects camera 50. Tapping "2" selects digital 2x on camera 0.

Not the cause: the camera ID mapping (0/1/50 matches stock M30s, which also has
`BACK_WIDE_CAMERA_ID=50`, extracted from the stock system image), the
`floating_feature.xml` ids (`SUPPORT_LOGICAL_CAMERA` is absent, so unused),
`SUPPORT_SEAMLESS_ZOOM` (absent, so off), and the donor `SUPPORT_DIGITAL_TELE_ZOOM`
(that is what produces the 2x button).

### Why XML cannot fix it without removing the ultra-wide lens

No camera-feature or floating-feature key feeds the WIDE value or `B()`.
Options checked:

* `BACK_WIDE_CAMERA_ID=-1`: fixes 1x/2x but removes the ultra-wide lens. Rejected.
* `BACK_WIDE_CAMERA_ID=20`: the mode index used for the lens value reads 0.018
  from camera 20 (the list is not a zoom list past entry 2).
* `SUPPORT_SEAMLESS_ZOOM=true`: video minimum on camera 20 is 1.0, so video
  collides again; the app also hard-codes camera 20 for lens type 0.

## Fix

Rebase only the ultra-wide camera into the donor's UI frame (ultra-wide 0.5,
main 1.0). HAL frame stays untouched: UI value × 2 is sent to camera 50, which
is the field-of-view ratio (105° vs 65°: tan 52.5°/tan 32.5° ≈ 2.05).

`tools/oneui/patch_camera_lens.py` (pinned APK digest, apktool, smali):

| Site | Change |
|---|---|
| `s8/d.j(l3,e2)F` (min zoom per camera) | wrapper over the renamed original; `m30s/UwZoom.minimum()` halves a minimum ≥ 1.0 only for the camera id equal to `BACK_WIDE_CAMERA_ID` |
| `n8/t1.a` (the only place a UI zoom becomes the `samsung.android.scaler.zoomRatio` request; two sites, check and set) | `m30s/UwZoom.hal(z, vc.k)` doubles z only when the running lens is `BACK_WIDE` |
| `m30s/UwZoom` (new class) | the three helper methods |

Effect: WIDE value 500 (`B()` also 500, so routing stays consistent), NORMAL
1000, TELE 2000 → list `[500, 1000, 2000]`. 1x always routes to camera 0. The
zoom validation in `t1.a` sees min 0.5 for camera 50, so 0.5 passes.

Only `classes2.dex` and `classes4.dex` are replaced, from an apktool rebuild.
Re-decoding the result and diffing against the original decode shows: the
`s8/d` wrapper, two `n8/t1` lines, the new class, and benign
`const-string`↔`const-string/jumbo` and default-field-initialiser/blank-line
differences from the re-assembly. dexdump checksums verify. Every other APK
member keeps its bytes and offset (native-library alignment preserved); the new
dex entries are appended before the signing block, whose bytes are unchanged.
The APK no longer verifies normally, as with the SystemUI patch.

XML (`camera_profile.py`): one added change, `SUPPORT_RECORDING_LENS_CHANGE=false`
(donor value true; absent on stock M30s). With separate physical cameras a
lens button during recording would reopen the camera. The receipt now records
`lens: {ultrawide_min_zoom, back_min_zoom, ui_zoom_collision}`.

Known limits: other modes (Night, Pro) that read the same min zoom for camera 50
now see 0.5 too (consistent frame), but the HAL list entries 3–6 are not zoom
values on this vendor, so those modes' zoom ranges were already unreliable and
are untested. Pinch between 0.5 and 1.0 now zooms the ultra-wide 1.0→2.0.

## Reproduce on the host

```sh
CAM=/Users/manvindar.singh/Aistuff/m30s-pixel-port/fw-oneui9/work/systemui-nullguard-20261109/camera
python3 -m unittest discover -s tools/oneui -p 'test_camera_profile.py'
python3 -m unittest discover -s tools/oneui -p 'test_patch_camera_lens.py'
M30S_CAMERA_APK=$CAM/SamsungCamera.orig.apk APKTOOL=/opt/homebrew/bin/apktool \
  python3 -m unittest discover -s tools/oneui -p 'test_patch_camera_lens.py'   # real build
python3 tools/oneui/patch_camera_lens.py --apk $CAM/SamsungCamera.orig.apk \
  --apktool /opt/homebrew/bin/apktool --out NEW/SamsungCamera.lens.apk --receipt NEW/lens-receipt.json
python3 tools/oneui/camera_profile.py --camera-xml $CAM/camera-feature.original.xml \
  --floating-xml $CAM/floating_feature.xml --camera-dump $CAM/camera.txt \
  --apk $CAM/SamsungCamera.orig.apk --decoded-apk DECODED --out-dir NEW/profile
```

`NEW` must not exist. Built here (private, not committed):
`/Users/manvindar.singh/HarnessAgents/hive/agents/worker-hag11-camera-zoom-20261109/artifacts/`

| File | SHA-256 |
|---|---|
| `SamsungCamera.lens.apk` | `3db3f3ade0f5a4cbfb8f5bea06a802baeb21603bca19b5e5e90369e58b2c90d9` |
| `profile/camera-feature.xml` | `28398ebe61f006e543b2af4fab8817ec11eb9d580c95731598506fb0f03e9921` |
| `profile/floating_feature.xml` (unchanged) | `26a2badaad735f3fa0bf91e22700ebc72f270ac47d08f74b0f4cac18bd6c692a` |

Re-run the generators on the phone's current files if they differ from the
inputs (camera-feature original `684219c1…`, floating `cf823f91…`).

## Parent preview packet (Pam only; preview only)

No shutter, no recording, no flash/reset/app-data/permission change, no
`/sdcard`. Keep logs; never kill system_server or the camera HAL. Use the
bind-mount method and gates of `CAMERA-PROFILE.md` ("Parent-run preview
packet") for the files below, and also bind-mount the APK over
`/system/priv-app/SamsungCamera/SamsungCamera.apk` (copy owner, mode and SELinux
label from the original with `chown/chmod/chcon --reference`). The stale
`oat/arm64` odex/vdex is rejected by ART (dex checksum differs); the app runs
from the APK, only slower.

1. Baseline on the unpatched app (confirms the diagnosis): open PHOTO, collect
   `uiautomator dump`, and logcat `ZoomPresenter`/`onCamDeviceConnected`.
   Expect `buttonList=[[BACK_CAMERA_ZOOM_WIDE, 1000], [BACK_CAMERA_ZOOM_TELE, 2000]]`.
   Tap 2, tap 1 using the `zoom_lens_text_button_main` bounds, record the
   connected camera id. Repeat in VIDEO (preview only).
2. Stage and bind-mount the new `SamsungCamera.lens.apk` and
   `profile/camera-feature.xml` (floating file unchanged), verify hashes inside
   the camera process mount namespace, `am force-stop com.sec.android.app.camera`,
   relaunch.
3. PHOTO. Pass gates:
   * `buttonList=[[BACK_CAMERA_ZOOM_WIDE, 500], [BACK_CAMERA_ZOOM_NORMAL, 1000], [BACK_CAMERA_ZOOM_TELE, 2000]]`; UI tree shows three buttons.
   * 1x→2x→1x: only `cameraId=0` connects; no `cameraId=50`; zoom stays on camera 0; no `does not support zoom ratio` warning.
   * Tap 0.5: `cameraId=50` connects; preview visibly wider than camera 0; logged `samsung.android.scaler.zoomRatio` value is 1.0 (500×2/1000); no `CONNECTING->SHUTDOWN`, no native crash.
   * Tap 1x: back to `cameraId=0`; then 2x, 1x again: still camera 0.
4. VIDEO (preview only): same list and sequence; no recording started.
5. Reopen the app twice without clearing data; stored ZOOM_VALUE/lens must not
   force the ultra-wide frame wrongly.
6. 5 minutes stable: boot_completed=1, system_server/SystemUI/camera HAL pids
   unchanged, fingerprint/SDHMS gates as before.

Failure branches: if camera 50 rejects the 1.0 request or the preview is
black, stop and report logs (do not disable the lens to hide it). If the 0.5
button is present but camera 50 never connects, that is a hidden-camera access
issue in the camera service, separate from this patch (camera 50 is not one of
the 3 public ids in `dumpsys media.camera`); report the exact exception.

Rollback: force-stop only Samsung Camera, unmount the bind mounts, confirm the
original hashes, relaunch. To bake after a pass: replace the three files in an
APFS clone of the stable image with `debugfs`, keep owner/mode/label, remove
the stale `SamsungCamera` odex/vdex (as the SystemUI patch did), `e2fsck -fn`,
and prove framework/services/SDHMS/fingerprint hashes unchanged. Not done here.

## Source builder opt-in

Add `--camera-lens --apktool /opt/homebrew/bin/apktool` to the existing
`tools/oneui/build_oneui_port.py` donor build command (`apktool` resolves on
PATH when `--apktool` is omitted). The flag is off by default and requires the
pinned original SamsungCamera APK above; changed or already-patched APKs are
refused. It calls the existing build/splice/verify functions, replaces only
the APK with its original owner/mode/SELinux label, and removes only existing
`SamsungCamera.{odex,vdex}` under that app's `oat/{arm,arm64}` directories.
It preserves unrelated APK members, signing-block bytes and native alignment;
ordinary signature verification remains invalid. XML is selected separately
with `--camera-profile-dir` and its existing input/output hash checks.

`python3 -m unittest discover -s tools/oneui -p 'test_build_camera_lens.py' -v`
checks the actual donor/candidate, including one apktool build. Set
`M30S_CAMERA_APK`, `M30S_CAMERA_LENS_APK` and `APKTOOL` for alternate evidence
locations; the candidate's sibling `profile/` and original XMLs beside the donor
are used for the combined-profile check. This is source/host validation only;
parent preview, all 19 readbacks and five-minute runtime gates still apply.
