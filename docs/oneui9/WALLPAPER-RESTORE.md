# Wallpaper and style restoration

2026-11-09, donor A266BXXUCDZJ6. Desk inspection only: no device access or runtime verification.

Restore the original signed `/system/priv-app/DressRoom/DressRoom.apk`. No additional mandatory APK dependency was found in the bounded manifest, caller, and native dependency checks below. This does not prove that application startup or optional features work on the M30s.

## Exact entry points

- **Home:** `com.honeyspace.ui.honeypots.homescreen.pageedit.WallpaperButton` checks that `com.samsung.android.app.dressroom` exists, then uses `com.samsung.intent.action.WALLPAPER_SETTING`. The phone branch in Home's edit handler uses the same action and `startActivityForResult` (request 10). Absence of the package accounts for the dead button.
- **Settings:** `res/xml/sec_top_level_settings.xml`, preference `top_level_wallpaper`, explicitly targets resources `config_sec_toplevel_wallpaper_package` / `config_sec_toplevel_wallpaper_class`: `com.samsung.android.app.dressroom` / `com.samsung.android.app.dressroom.presentation.settings.WallpaperSettingActivity`. It passes `from_settings=true`. `TopLevelWallpaperPreferenceController.getAvailabilityStatus()` checks the package exists.
- **Manifest component:** `com.samsung.android.app.dressroom/com.samsung.android.app.dressroom.presentation.settings.WallpaperSettingActivity`. Its manifest exports it, accepts the action above with `android.intent.category.DEFAULT`, and requires the **caller** to hold `android.permission.WRITE_SECURE_SETTINGS`.
- `android.intent.action.SET_WALLPAPER` instead resolves inside DressRoom to `com.samsung.android.app.dressroom.presentation.SetAsWallPaperActivity`; it is a different entry point.
- DeX uses `com.samsung.intent.action.WALLPAPER_SETTING_DEX` and `DexWallpaperSettingActivity`; it is not the phone screen under investigation.

## Required files and original policy

DressRoom 3.0.10.38 (301038000), minimum SDK 36 / target 37, declares `android.uid.system`. The staged APK and donor member have the same SHA-256: `03a571c1feb335403934845b63536a2ec588278abec0fe12c397cf67b1d1fd11` (68,130,297 bytes). The staged certificate report identifies Samsung signer SHA-256 `34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42`. Preserve that APK and signing identity; do not work around the reported user-install build-type rejection.

| Requirement | Donor source to retain |
| --- | --- |
| Required Java library `saiv` | `/system/etc/permissions/saiv.xml` → `/system/framework/saiv.jar` |
| Required Java library `android.test.runner` | `/system/etc/permissions/android.test.runner.xml` → `/system/framework/android.test.runner.jar`; its dependency is `android.test.base:android.test.mock`, with their original XML/JARs |
| Privileged permission allowlist | `/system/etc/permissions/privapp-permissions-com.samsung.android.app.dressroom.xml` |
| Installation by user type | `/system/etc/sysconfig/preinstalled-packages-com.samsung.android.app.dressroom.xml`: FULL and PROFILE |
| System preload entry | DressRoom entry in `/system/etc/sysconfig/allowed-system-preload-apps.xml` |

These files exist in the donor and are outside the parent's current debloat exclusions. Candidate-image presence must still be checked by the parent. Removing `/system/saiv` models does **not** remove `/system/framework/saiv.jar`.

The original privileged allowlist grants `WRITE_SECURE_SETTINGS`, `SUBSTITUTE_SHARE_TARGET_APP_NAME_AND_ICON`, `DIAGMON`, `INTERACT_ACROSS_PROFILES`, `INTERACT_ACROSS_USERS`, `GET_INTENT_SENDER_INTENT`, `BROADCAST_CLOSE_SYSTEM_DIALOGS`, and `MANAGE_USERS`. Keep it intact on the same system partition as the restored privileged APK. No new permission grants, manifest edits, or policy changes are recommended.

Donor directory metadata: 0755, root:root; APK: 0644, root:root; SELinux label `u:object_r:system_file:s0`. Preserve the original system placement and metadata. The donor directory contains APK and oat files, with no separate native `lib` directory.

## Native and optional feature dependencies

The manifest's 30 unique `uses-native-library` names all have `required=false`. `androidx.window.extensions` and `androidx.window.sidecar` are also optional. Required libraries are the two Java libraries above.

The unchanged APK embeds four ARM64 libraries and uses `extractNativeLibs=false`: `libSuggestStyleNative.so`, `libonnxruntime_suggeststyle.so`, `libtensorflowlite_gpu_jni.so`, and `libtensorflowlite_jni.so`. Their ELF `DT_NEEDED` entries resolve to another bundled library or donor-system `libjnigraphics`, `liblog`, `libm`, `libdl`, `libc`, `libGLESv3`, and `libEGL`. No missing donor-system direct dependency was found. Preserve the original ZIP; do not unpack/repack its libraries.

Keep existing public-library declarations and matching libraries, particularly `/system/etc/public.libraries-media.samsung.txt` and `public.libraries-vexfwk.samsung.txt`. Manifest-optional does not establish that every runtime load is safely guarded.

| Current debloat removal | Bounded recommendation |
| --- | --- |
| `ThemeStore` (`com.samsung.android.themestore`) | Required for Galaxy Themes/store features, not declared as a required library for this screen. Keep `ThemeCenter`, which the saved installed-package inventory already lists. Restore the original ThemeStore only if those features are in scope. |
| `DynamicLockscreen` | Dynamic lock-screen service is absent; check that service separately. No manifest installation dependency on it was found. |
| `vexfwk_service`, `/system/saiv`, object/reflection removal and style-transfer model directories | Vision/AI features may remain unavailable. Do not restore all models or services to solve intent resolution without a matching startup/linker/service failure. |
| `Routines`, `SamsungIntelliVoiceServices` | Manifest permissions/queries refer to their integrations; those declarations alone do not make these APKs mandatory startup dependencies. |

`SpriteWallpaper` (`com.samsung.android.wallpaper.live`), `wallpaper-res`, `LiveWallpapersPicker`, `WallpaperCropper`, and `ThemeCenter` appear in the parent's saved installed-package inventory and are outside the current debloat list. They are not additional missing packages in that snapshot. SamsungWeather is now retained by the parent's uncommitted debloat edit; restoration of its package remains the parent's task.

## Parent checks after restoration

Before flashing, verify the candidate contains the exact APK, original metadata, required XML/JARs, and original allowlists above. Preserve the existing flash/readback/runtime gates; this investigation authorizes no device operation.

After the parent's approved system-only update, use serial `RZ8M9187SXD` throughout:

```sh
adb -s RZ8M9187SXD shell pm path com.samsung.android.app.dressroom
adb -s RZ8M9187SXD shell pm list libraries
adb -s RZ8M9187SXD shell cmd package resolve-activity --brief -a com.samsung.intent.action.WALLPAPER_SETTING -p com.samsung.android.app.dressroom
adb -s RZ8M9187SXD shell dumpsys package com.samsung.android.app.dressroom
```

Expect a system priv-app path, the required shared libraries, the exact component above, and no disabled/hidden/suspended state or missing required grants. Then test **Home → Wallpaper and style** and **Settings → Wallpaper and style** separately, including the internal color-palette/style page. Observe UI without opening user media or accounts or changing wallpaper. Use a bounded logcat dump to check for `FATAL EXCEPTION`, `ClassNotFoundException`, `UnsatisfiedLinkError`, missing shared libraries, provider/service failures, and permission denials. If the action resolves but startup fails, report the exact first failure before adding another donor component. Do not bypass a permission or installation rejection.

## Evidence and limits

Sources: parent `tools/oneui/debloat.txt` read on 2026-11-09; donor `fw-oneui9/work/img/system.img`; parent `systemui-nullguard-20261109/app-audit/stage/DressRoom.apk`, certificate report, and `installed.txt`. Used SDK 36.1.0 `aapt2` manifest/resource dumps and `dexdump` on selected Home/Settings DEX members; read only small donor configuration files and packaged ELF headers. No full donor or full APK extraction. REA's Android inspection call was blocked by the client's never-approve policy; no REA-derived claims are made. Knowledge Graph search returned no matching context. Static coverage does not establish transitive native runtime resolution, vendor graphics compatibility, feature availability, or successful launch.
