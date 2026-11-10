# One UI 9 on Samsung Galaxy M30s

Experimental Samsung One UI 9 / Android 17 port for **SM-M307F (Exynos 9611)**, based on the Galaxy A26 donor **A266BXXUCDZJ6**. This repository holds the port tools, bounded compatibility patches, tests and device results. Donor firmware, APKs, built images and private device captures stay outside Git.

The phone uses Samsung One UI Home, SystemUI, Settings and Camera with the M30s vendor and custom Android 17 kernel. The earlier Pixel/GSI work remains in the history and [Pixel build notes](docs/phase3prep/A17-BUILD.md).

## Current status — 2026-11-09

| Component | Verified status |
| --- | --- |
| Boot and SystemUI | Latest wallpaper/Bluetooth system-only rollout passed all 19 readback windows, 40 file hashes and 11 stability samples over five minutes. Original framework retained. |
| One UI Home | Samsung launcher 18.0.07.61. The existing analog widget and sparse layout remain; a stock Samsung home arrangement is pending. `TouchWizHome_2017.apk` is a historical filename. |
| Samsung Camera photos | Rear preview restored by matching the vendor's resolutions and migrating only two incompatible saved resolution values. |
| Samsung Camera video | Encoder repair is installed and hash-verified after reboot; the pre-reboot preview trial passed. Final preview/lens checks remain open; saved recording/playback remain owner tests. |
| Notification / quick panel | The populated grid and reduced-transparency fallback remain installed. Screenshot bitmap transport failures are reproduced; a smooth translucent drawer fix is pending. See [blur diagnosis](docs/oneui9/SHADE-BLUR.md). |
| Wallpaper and style / Weather | Home/Settings entry points, clock editor, colour palette and saving the existing Samsung preset pass after restoring ClockPack and Galaxy Themes system preloads. Themes starts; its Privacy Notice remains an owner choice. The previously stalled dog/frame apply passes in a reversible DressRoom-only trial; a persistent fix for future edits and restart checks remain pending. |
| Basic apps | Galaxy Store, Clock, Messages, Calculator, Calendar, Samsung Browser, Notes and Google are installed. Home shortcut/widget placement and restart checks are in progress. |
| Fingerprint | Provider registered; physical enrollment and unlock remain unverified. |
| Thermal service | Original Samsung Device Health Manager Service retained. The donor GPU-frequency policy warning remains open. |

**Open camera issue:** switching 2× → 1× can select ultra-wide instead of the main lens in Photo and Video. This is being investigated separately; the other validated fixes are being rolled out without waiting for it.

Bluetooth stays ON after restart using the original M30s VaultKeeper libraries and a bounded CPU-group budget. All 19 readback windows, 31 file hashes and five-minute stability checks pass. Settings discovers nearby devices; pairing and headset audio remain untested. See [the Bluetooth repair](docs/oneui9/BLUETOOTH-LEGACY.md). The missing Fkeymaster service remains open. Audio, SIM calls/data, hotspot, sensors and physical fingerprint behavior have incomplete functional coverage. Enumeration of a service or hardware abstraction layer is recorded separately from a working feature.

[RESULTS.md](docs/oneui9/RESULTS.md) contains the measured outcomes and their limits. The interrupted system write was diagnosed and corrected only in the differing ranges. All 19 readbacks passed before reboot and the five-minute core stability gate passed; app and screen acceptance remains incomplete. The stable rollback image remains intact.

## Build and validation

Start with [donor provenance](docs/oneui9/DONOR.md), [fit checks](docs/oneui9/M1-FIT.md), [compatibility gaps](docs/oneui9/M2-GAPS.md) and the [preflash packet](docs/oneui9/PREFLASH.md). The main builder is `tools/oneui/build_oneui_port.py`; it edits a copy of the system image through `debugfs` and uses the existing Android 17 compatibility tooling.

Compatibility options are explicit:

- `--omit-donor-knox-guard`: donor service/client compatibility, preserving owner account verification and secure state. See [KG-REFLASH.md](docs/oneui9/KG-REFLASH.md).
- `--systemui-face-nullguard`: handles an unavailable face manager in one SystemUI method while preserving the original framework and PIN/fingerprint paths. See [FACE-REFLASH.md](docs/oneui9/FACE-REFLASH.md).
- `--opaque-systemui`: uses Samsung's existing reduced-transparency UI path; requires the face nullguard and also affects other SystemUI blur surfaces.
- `--camera-profile-dir`: applies hash-validated camera XMLs generated from the M30s hardware metadata. See [CAMERA-PROFILE.md](docs/oneui9/CAMERA-PROFILE.md).
- `--camera-lens`: optional pinned Camera zoom-frame repair; host tested, phone acceptance pending. It retains APK metadata and removes only Camera’s stale preoptimization. See [CAMERA-LENS.md](docs/oneui9/CAMERA-LENS.md).
- `--bluetooth-legacy-dir`: uses validated original M30s VaultKeeper libraries only inside Bluetooth, with unchanged native code and secure-storage checks. See [BLUETOOTH-LEGACY.md](docs/oneui9/BLUETOOTH-LEGACY.md).
- `--bounded-video-fread`: changes the pinned encoder process-name read from 512 to 254 bytes in a 255-byte buffer, preserving its terminator and Android's bounds checks. See [the encoder repair](docs/stagefright-fread-patch.md).

DressRoom and Weather are retained by the debloat list. Their original Samsung APKs and system permissions are preserved; no local APK re-signing is used for their restoration.

Host tests use the real donor inputs for binary patches. Camera XML tests also cover lens identity, supported sizes and retention of unrelated fields. Device acceptance requires hash readback, boot stability and actual UI behavior after a restart; a passing host test alone does not establish a working phone feature.

## Flash and rollback

Use the exact device-specific [system-only flash / rollback packet](docs/oneui9/FACE-REFLASH.md). Confirm serial `RZ8M9187SXD`, vendor model `SM-M307F`, TWRP, the resolved system partition and its size, and that system is unmounted. Verify all 19 raw hash windows before rebooting.

Keep the validated SystemUI image and known bootable no-Knox-Guard baseline intact. **The withdrawn `system-oneui9-no-face.img` must never be flashed:** it failed both framework and SystemUI runtime validation.

Updates preserve user data and media, the original framework, fingerprint shim and thermal service. These updates do not require a reset or cache deletion. Recovery, bootloader, modem and other partitions are outside the system-update packet. The port currently uses an unlocked bootloader and a permissive custom kernel.

## Further checks

- [Wallpaper entry points and dependencies](docs/oneui9/WALLPAPER-RESTORE.md)
- [Apps, Home and quick-panel acceptance checks](docs/oneui9/APPS-SHADE-CHECKS.md)
- [SystemUI root cause and preservation plan](docs/oneui9/SYSTEMUI-PLAN.md)
- [First-boot notes](docs/oneui9/FIRSTBOOT.md) and [device triage](docs/oneui9/TRIAGE.md)
