# Wallpaper and style: AOD provider and Galaxy Themes dependencies

2026-11-09, donor A266BXXUCDZJ6, desk analysis only. No ADB, phone write, parent edit, data/media/account access or signing-policy change. Nothing here has been run on the phone: every runtime effect below is a prediction to be tested.

## Result

| Failure | Root cause found | Restore (original donor, unmodified) |
| --- | --- | --- |
| DressRoom crashes in `fi.d.onResume`: `Unknown authority com.samsung.android.app.aodservice.provider.LockScreenDataContent`, then `SecurityException: Failed to find provider` | The authority is declared by **`com.samsung.android.app.clockpack`** (`/system/priv-app/ClockPack_v80`). On this donor the AOD service code lives in that APK. ClockPack_v80 was on the debloat list. | `ClockPack_v80.apk` |
| Galaxy Themes `ContentsService.onCreate`: `lateinit property platformApi has not been initialized` | The installed Galaxy Themes 6.0.15.5 is a plain user app (Galaxy Store install, no system or privileged flag), so it holds none of its privileged/signature grants. Its `platformApi` is only created after it starts and binds ThemeCenter's `ThemeManagerService`, which requires `com.samsung.android.permission.MODIFY_THEME`. | `ThemeStore.apk` as a system priv-app (inference; see limits) |

Correction to the earlier assumption: there is **no** package `com.samsung.android.app.aodservice` anywhere in the donor, so debloat did not remove "AODService". What debloat removed is ClockPack_v80, which hosts that provider. No provider is invented or stubbed.

## Source change (only file changed: `tools/oneui/debloat.txt`)

Two exclusion lines became keep comments:

```diff
-/system/priv-app/ClockPack_v80                 # 39
+# Keep ClockPack_v80: it hosts the AOD provider (authority ...aodservice.provider.LockScreenDataContent) and clockpack.provider that DressRoom needs.
-/system/priv-app/ThemeStore                    # 27
+# Keep ThemeStore: Galaxy Themes needs system privilege (MODIFY_THEME) to bind ThemeCenter; see docs/oneui9/WALLPAPER-DEPS.md.
```

`erofs2ext4.py --dry-run` against the donor: 4,083 MiB kept before, 4,149 MiB after (+66 MiB), 73 paths excluded, no unmatched pattern. `DynamicLockscreen`, `Routines`, `vexfwk_service`, `/system/saiv` and the other removals are unchanged; see "Not restored".

## What was found

**AOD provider (ClockPack_v80).** I read the manifest of all 348 APKs in the donor `system.img` (`/system/app`, `/system/priv-app`, `/system/system_ext`). None has package `com.samsung.android.app.aodservice`. ClockPack_v80 (package `com.samsung.android.app.clockpack`, 8.9.65.90 / 896590100) has application class `com.samsung.android.app.aodservice.application.AODApplication` and these providers:

| Authority | Class | Protection |
| --- | --- | --- |
| `com.samsung.android.app.aodservice.provider.LockScreenDataContent` | `...aodservice.datamanager.data.AodDataProvider` (process `:provider`, exported) | `com.samsung.android.app.aodservice.permission.ACCESS_LOCK_SCREEN_DATA`, declared by ClockPack, signature\|privileged. DressRoom requests it and has the same platform signer. |
| `com.samsung.android.app.clockpack.provider` | `...clockpack.provider.LockContentProvider` | `com.samsung.android.app.clockpack.LOCK_PROVIDER` |

DressRoom's DEX also reads `content://com.samsung.android.app.clockpack.provider/lock_settings/lock_clock_recent_color_list`, so the second authority is missing for it as well. Donor `/system/etc/sysconfig/allowed-system-preload-apps.xml` lists both names `…app.aodservice` and `…app.clockpack`; only the second is a real package here.

**ThemeStore.** The saved dump (`theme-store-package.log`) shows installed `com.samsung.android.themestore` 6.0.15.5 (601505100), appId 10210, codePath `/data/app/…`, installer `com.sec.android.app.samsungapps`, first install 2026-11-09 11:56:58, `pkgFlags=[HAS_CODE ALLOW_CLEAR_USER_DATA LARGE_HEAP]` (no SYSTEM/PRIVILEGED). Its granted install permissions contain none of `MODIFY_THEME`, `SET_PROCESS_LIMIT`, `MANAGE_USERS`, `INSTALL_PACKAGES`, `INTERACT_ACROSS_USERS` and the other privileged ones, although it requests them.

In the DEX of that update, `ContentsService.onCreate` reads field `q` (`platformApi`) synchronously. `q` is only assigned at the end of `ContentsService.a()` (a per-platform-version `za.b` object) after `za.b.c()` ("bindThemePlatformService") has run `startService` and `bindService` on `com.samsung.android.themecenter` / `com.samsung.android.thememanager.ThemeManagerService`. ThemeCenter's manifest exports that service with `permission="com.samsung.android.permission.MODIFY_THEME"`. No donor APK declares that permission (it comes from the platform), and the donor lists it in both the ThemeStore privapp and signature allowlists. The `startService` call sits outside that method's try/catch. The captured logs do not show a "Permission Denial" line (only Java buffers were saved), so that exact exception is **inferred**, not observed.

The donor already ships the grant files for the system copy, all present and byte-identical in the current candidate:

- `/system/etc/permissions/privapp-permissions-com.samsung.android.themestore.xml` (21 permissions including `MODIFY_THEME`).
- `/system/etc/permissions/signature-permissions-com.samsung.android.themestore.xml`.
- `/system/etc/default-permissions/default-permissions-com.samsung.android.themestore.xml` (`POST_NOTIFICATIONS`).
- `allowed-system-preload` entry `com.samsung.android.themestore`.

The 6.0.15.5 update requests no permission that the donor 6.0.13.2 does not (it drops `…spage.permission.WRITE_CARD_DATA`), so the donor allowlist covers it.

## Components, hashes and dependencies

Both APKs are restored byte for byte from donor `/system/priv-app/<dir>/<name>.apk`: owner `root:root`, file `0644`, directory `0755`, label `u:object_r:system_file:s0`, no `lib` directory. The builder skips `oat` (as the earlier DressRoom restore did); the unmodified donor `odex`/`vdex` (about 0.5 MB per APK) are not needed.

| Item | ClockPack_v80 | ThemeStore (donor) | ThemeStore (installed update) |
| --- | --- | --- | --- |
| Package | `com.samsung.android.app.clockpack` | `com.samsung.android.themestore` | same |
| Version | 8.9.65.90 / 896590100 | 6.0.13.2 / 601302103 | 6.0.15.5 / 601505100 |
| SHA-256 | `2c5a03d0273397ed1610116445fd82c43ef9101f0f346a4c4b3ee747db72b79f` | `c8b34c08caa0dc4af2c36291970f3522afd44627705ec82a752edd0e23385a89` | `8c3c3662dad1fee3c90217f18abb8ce70ffc052541d289a6e5b5907fd1a5350b` |
| Bytes | 40,577,846 | 28,156,521 | 30,375,863 |
| Signer SHA-256 | `34df0e7a…900a42` (Samsung platform; same as DressRoom, ThemeCenter, SystemUI), v3 | `fba3af4e7757d9016e953fb3ee4671ca2bd9af725f9a53d52ed4a38eaaa08901`, v2+v3 | same signer as donor |
| Shared user | `android.uid.systemui` | none | none |
| Native code | arm64: `libDiagMonKey`, `libglide-webp`, `libtscalendar` | arm64: `libDiagMonKey`, `libglide-webp`, `libtensorflowlite_jni` | adds armeabi-v7a copies |

- **Signatures:** `apksigner verify` passes for both donor APKs (donor ClockPack: v3; donor ThemeStore: v2+v3). ClockPack shares `android.uid.systemui` with SystemUI, whose retained donor certificate is the same platform signer, so the shared-user certificate match holds even though the current SystemUI APK content is edited. The updated and donor ThemeStore share one signer; the donor version is older than the installed one.
- **Native libraries:** all stored uncompressed in the APK (`extractNativeLibs=false`); every `DT_NEEDED` (`liblog`, `libm`, `libdl`, `libc`, `libjnigraphics`, `libstdc++`, `libz`) exists in donor `/system/lib64`. Neither manifest has a `uses-native-library`; no public-library file change is needed.
- **Java libraries:** only optional `androidx.window.extensions/sidecar` (and optional `org.apache.http.legacy` for ThemeStore).
- **Policy files already in the candidate and byte-identical to the donor:** `privapp-permissions-com.samsung.android.app.clockpack.xml`, `com.samsung.feature.clockpack_v10.xml`, `com.samsung.feature.samsung_experience_mobile.xml`, `sysconfig/preinstalled-packages-com.samsung.android.app.clockpack.xml` (FULL), `sysconfig/allowed-system-preload-apps.xml`, plus the three ThemeStore files above. ThemeCenter's and DressRoom's allowlists are also identical. Only the two directories are missing.
- **Preload entries:** the donor has no `preinstalled-packages` file for ThemeStore (nothing to add).

### Image effect (dry run on an APFS clone, not flashed)

`fw-oneui9/work/out/system-oneui9-experience-video.img` (`fb6227c4…51714a`) plus both APKs: `e2fsck -fn` exit 0, both APK hashes, mode, owner and label read back correctly, six unrelated files (DressRoom, SystemUI, `libstagefright.so`, `services.jar`, ThemeCenter, preload XML) identical to the base. Result SHA-256 `7ff26de337fe9426e310b34a3a9fe7a69bd406961dc2ab1306e89004935bae09` (clone deleted). Free space falls from 116,277,248 to **47,620,096 bytes (45.4 MiB)**; the earlier candidate builder required 64 MiB free, so either lower that floor or stage ClockPack only (about 75 MB free, estimated, not built). Changed 256 MiB read-back windows against the base: **0** (6 blocks), **16** (2 blocks), **18** (16,762 blocks); the other 16 are unchanged.

## Parent apply and runtime packet

Ready, private, hash-listed files (not in the repository): `/Users/manvindar.singh/HarnessAgents/hive/agents/worker-hag11-wallpaper-deps-20261109T2125/restore/{ClockPack_v80.apk,ThemeStore.apk,SHA256SUMS}`. The builder that produced the dry run is the same directory's `build_wallpaper_deps_candidate.py` (`--only clockpack|themestore|both`, refuses to overwrite). Equivalent debugfs steps per directory: `mkdir`, `write`, `set_inode_field mode/uid/gid`, `ea_set security.selinux`.

Before flashing keep the existing gates: serial `RZ8M9187SXD`, TWRP identity, resolved `/dev/block/sda25`, unmounted, hash-compared windows 0–18 before any reboot, known-good rollback to `fb6227c4…`. After boot, read-only checks:

```sh
adb -s RZ8M9187SXD shell pm path com.samsung.android.app.clockpack
adb -s RZ8M9187SXD shell pm path com.samsung.android.themestore
adb -s RZ8M9187SXD shell dumpsys package com.samsung.android.app.clockpack | grep -E 'codePath|versionName|sharedUser|pkgFlags|privatePkgFlags|granted=false'
adb -s RZ8M9187SXD shell dumpsys package com.samsung.android.themestore | grep -E 'codePath|versionName|pkgFlags|privatePkgFlags|UPDATED_SYSTEM|MODIFY_THEME'
adb -s RZ8M9187SXD shell dumpsys package providers | grep -B1 -A2 LockScreenDataContent
adb -s RZ8M9187SXD logcat -b crash -d | grep -E 'clockpack|themestore|FATAL'
adb -s RZ8M9187SXD logcat -b events -d | grep -E 'am_crash|am_proc_died' | grep -E 'clockpack|themestore'
```

Expected: ClockPack under `/system/priv-app/ClockPack_v80`, shared user `android.uid.systemui`, the provider listed. ThemeStore with the system flag and `MODIFY_THEME` granted; whether it reports 6.0.15.5 as an updated system app or 6.0.13.2 is the first thing to record. Then test **Home → Wallpaper and style** and **Settings → Wallpaper and style** (including the style/clock editor that crashed) and the "more wallpapers" link that opens `themestore://MainPage?contentsType=WALLPAPERS`. Observe only: do not change the wallpaper, sign in to any account or open user media. Capture a bounded logcat and report the first failure verbatim. Also watch for a ClockPack crash loop, the lock-screen clock and the SystemUI process after at least 300 s.

## Not claimed fixed

- Nothing is runtime-verified. The ClockPack finding is directly evidenced (authority declaration, failing log lines, DressRoom's second clockpack URI). The ThemeStore cause is a static-analysis inference for the reason given above.
- **ThemeStore may stay a user app.** The phone already has a user-installed 6.0.15.5 (appId 10210, user data) that is newer than the donor 6.0.13.2. Android normally promotes a same-signature installed app when the system partition gains it, but I did not verify that on this build. If `dumpsys` still shows no system flag after boot, the grants will still be missing. The only remedies I can see (removing that user copy, or putting the 6.0.15.5 APK, which is original Samsung-signed, into the image) change user data or deviate from the donor and were not done or authorized here.
- ClockPack also exports a SystemUI clock plugin (`com.samsung.systemui.action.PLUGIN_CLOCK_PACK`), so the lock-screen clock may now load that plugin, which was absent before. This could change or break the lock screen; it is untested against the edited SystemUI.
- Hardware support for the Always On Display screen on the M30s is unknown; the provider existing does not mean AOD works.
- Not touched, still failing or untested: SCPM query-user permission rejection, CellBroadcast background-service start rejection, ThemeCenter's non-fatal missing `system/CSCVersion.txt`, Bluetooth, `fabric_crypto`/Fkeymaster, Galaxy Store sign-in and Themes store content. DressRoom still names removed packages in its queries (`routines`, `intellivoiceservice`, `scloud`, `stickercenter`, `photoretouching`); no failure from them is established.
- **Not restored:** `DynamicLockscreen` (its own manifest lists DressRoom, ThemeCenter and ClockPack in `queries`; I did not find DressRoom or ThemeCenter naming it), `Routines` (the other `android.uid.systemui` package) and the AI/vision models. No evidence makes them mandatory for these two failures.
- Hard limits: 45.4 MiB image free space after both APKs; the host volume showed 7.8 GiB free while I worked, below the builders' 8 GiB reserve, so reclaim space before building; `ThemeStore.apk` donor is older than the installed update; no on-device evidence exists for either cause.

## Evidence

Donor `fw-oneui9/work/img/system.img` read through `tools/oneui/erofs.py`; SDK 36.1.0 `aapt2`, `dexdump` and `apksigner` (JDK 17); `debugfs`/`e2fsck` 1.47.4 on a clone only. Private runtime evidence read: `experience-video-20261109/wallpaper-crash/{java-history.log,events.log,theme-paths.log,theme-store-package.log,aod-package.log,packages.log,ThemeStore.updated.apk}` and the debloat/Candidate receipts. Knowledge Graph search returned no matching context. REA tools were not used.

## Parent rollout and measured result

The parent restored only the two original signed APKs into the verified
Bluetooth image `9643cdf7…`. Candidate
`fw-oneui9/work/out/system-oneui9-wallpaper.img`, 5,033,164,800 bytes, SHA-256
`2c8bd3d67a376282ce6654f3945f307f1db7256ac227696d8326d54f9cb01d0f`,
passes `e2fsck -fn` and all 40 unique protected/restored/dependency hashes.
It leaves **31,641,600 free bytes**; this includes the Bluetooth stage, unlike
the worker's earlier clone. No system resize or unrelated removal was made.
Original framework, services, fingerprint, SDHMS, Bluetooth APEX/JNI and global
VaultKeeper client remain intact.

Serial/vendor/TWRP/resolved partition/size/unmounted gates passed. One non-PTY
`adb shell -T` system stream finished with exit 0 at 21:57:20 UTC. All 19 raw
readback windows matched at 21:58:30 before normal reboot. No correction or reset
was needed. Eleven samples over 300.344 seconds retain system_server 5432,
SystemUI 6091 and Bluetooth 6182, with boot completed and Bluetooth ON throughout.
All 40 phone hashes pass; fingerprint reports zero HAL deaths and SDHMS remains.

The ClockPack provider is registered at its original system path. Galaxy Themes
keeps the installed **6.0.15.5** update and now has `SYSTEM`, `UPDATED_SYSTEM_APP`,
`PRIVILEGED` and `MODIFY_THEME: granted=true`. No user update was removed.

Actual UI checks pass:

- Home → Wallpaper and style, and Settings → Wallpaper and style.
- Lock-screen preview and clock Font and colour controls render using ClockPack.
- Home wallpaper editor, Change wallpapers and Colour palette render.
- Saving the existing Samsung preset to **Home only** returns normally. Home
  wallpaper ID changes 15→22; lock-screen ID stays 21. No user photo was opened.
- Galaxy Themes renders its catalog and runs ContentsService. Its Privacy Notice
  is left for the owner; downloads, purchases and applying a store theme are untested.

The bounded AndroidRuntime capture covering these actions contains none of
the prior missing-provider, platformApi, DressRoom, ClockPack or ThemeStore
Java failures. Core and Bluetooth process IDs remain unchanged after the UI run.
This covers the tested editors and preset-save path, not every wallpaper type
or hardware Always On Display support.

Use the complete helpers and gates in [FACE-REFLASH.md](FACE-REFLASH.md):

```sh
task_image="$PWD/fw-oneui9/work/out/system-oneui9-wallpaper.img"
task_sha=2c8bd3d67a376282ce6654f3945f307f1db7256ac227696d8326d54f9cb01d0f
task_verify_host
task_enter_recovery
task_write_verify_system
"$task_adb" -s "$task_serial" reboot
```

System-only rollback uses the same gates with intact
`system-oneui9-bluetooth.img`, SHA-256
`9643cdf725297ce4b88e5ba200afd631847b3f555526e0b60fd63f3ade741201`.
Require all 19 readbacks before reboot; preserve data/media and account state.
Private receipts and screenshots are under
`fw-oneui9/work/wallpaper-deps-20261109/`: host, flash, runtime, assessment and
UI receipts, wallpaper metadata before/after, clock editor and Themes captures.

## Further apply stall: object processing

A fresh owner-controlled attempt at phone time 15:49:36–37 reaches DressRoom's
`saveObjectImageAndBounds: object result didn't yet set. need wait.` and then
`doSetWallpaper. SAVING_WAITING_OBJECT`. Image/background saving completes,
but the editor is still waiting for the object-processing result. Home wallpaper
ID 22 and lock ID 21 remain unchanged. This failure is distinct from the earlier
successful built-in Home-only preset save; the failing wallpaper type and an
applying-screen capture are still needed.

At the same time, IPService 12.0.07 waits for
`vendor.samsung.hardware.snap.ISehSnap/default`, which is not registered.
The legacy vendor's `vendor.samsung.hardware.snap@1.2-service` process is present.
These waits also precede the new apply attempt, so their causal relationship
to DressRoom's object wait must be established before choosing a repair.
Galaxy Themes also logs a `ContentsService` connection leak during cleanup;
that message alone does not explain the wallpaper stall.

Private `owner-object-wait-receipt.json` hashes the fresh logs, screenshots and
package/service metadata. Parent diagnostics during this attempt were read-only;
no wallpaper, image, app data or policy was changed. The temporary plugged-in
screen-awake setting was restored to its original value 0 and read back. Core
and Bluetooth processes retain IDs 5432/6091/6182. The apply stall remains open;
an offline investigation is tracing the object support gate and fallback.
