# One UI 9 on the M30s: feature results

## Measured baseline: 2026-11-08

Reference image sha256 `92b6c726...`, kernel a17, vendor-a17 unchanged. These are Pam's first-run measurements, not an attestation of the currently running image.

Method: over adb with the clean-flashed rebuilt image sitting in the first-run wizard. WORKS only where measured; HUMAN needs a person; NOT YET means no result.

| Area | Result | Evidence |
|---|---|---|
| Boot | WORKS | boot_completed in under 3 min from a clean flash, no reboot loop for 15+ min, load average above 20 for the first 10 min (dexopt) |
| Display | WORKS | screenshots: Samsung wizard Welcome and Wi-Fi pages render |
| Touch | HUMAN | `sec_touchscreen` and `sec_touchproximity` nodes present; physical taps not tried yet |
| Wi-Fi scan | WORKS | wizard lists 2.4 and 5 GHz networks (5 GHz marked); join/5 GHz link/hotspot: HUMAN (needs the owner's password) |
| Battery and charging | WORKS | `dumpsys battery`: level 100, 4.33 V, 28 C, USB powered, health good (Samsung HIDL ISehHealth path) |
| Sensors | WORKS, gap known | accelerometer, gyro, magnetometer (ICM42605M, AK09918C); proximity is `com.samsung.sensor.physical_proximity` (type 65592) under the donor framework: call test HUMAN |
| Fingerprint | HUMAN | `dumpsys fingerprint`: provider registered via the AIDL shim, 0 prints, 0 HAL deaths; enrolment after the wizard |
| Camera | partly | `dumpsys media.camera`: 3 camera devices; provider, ofi, remosaic daemons running; picture quality, front/rear: HUMAN |
| Audio | HUMAN | audioserver (Android 16 closure) running, AudioOut thread on 48 kHz, policy lists Earpiece and Speaker; sound and jack: HUMAN |
| Telephony | HAL only | both `rild` services up, Samsung RIL binds SehRadio HAL 2.1 for radio/network/data; no SIM: calls, SMS, data HUMAN; IMS not provided |
| Hotspot | NOT YET | the 5 GHz overlay from the Pixel image is not in the One UI image (config_wifi5ghzSupport is a vendor-side value on One UI; test first) |
| Performance | NOT YET | measure launcher and shade janky % after dexopt settles |
| Thermal | partial | zone temps 37-42 C at idle |

## Defects seen
- SSRM warning dialog: `limiter(GPUFreqMax) has invalid value - 845000`. The value is **845000 kHz (845 MHz)**, not 845000 MHz. The donor's encrypted thermal-policy asset targets `siop_a26x_s5e8835`, not the M30s. The original Samsung-signed APK uses `android.uid.system`; editing and locally re-signing it would break that shared identity. Keep the service. Static code has a default-policy fallback, but complete thermal-policy coverage is not proven; do not equate dismissing the dialog with repairing the policy.
- Factory Reset Protection page in the wizard: the owner must sign in with the previous account.
- `Permission not found: com.samsung.permission.WRITE_SDHMS_DATA` and BRList allowlist errors in logcat: noise.

## HAG-11 takeover: 2026-11-09

God reports the owner is past the setup wizard. The owner reports the phone is connected; host USB enumeration confirms `SAMSUNG_Android`. Dwight cannot directly collect Android measurements: Android Debug Bridge fails to create its tcp:5037 listener with `Operation not permitted` in this session. The REA inspection tool also requires unavailable approval. Pam remains the authorized device operator and supplied scrubbed, read-only captures at 07:57Z in `fw-oneui9/work/captures-2026-11-09/`. These are fresh captured observations, not functional tests or a screenshot of the screen at the time of this document update.

| Reported problem | Result | Evidence and remaining work |
|---|---|---|
| SSRM policy warning | EXPLAINED, NOT FIXED | Saved log line 76586 rejects 845000; signed APK loader and validator traced offline. Keep SDHMS intact; obtain the current supported frequencies and verify the fallback before selecting a compatible signed policy/service. |
| Serious software issue detected | SOURCE CONFIRMED, LIVE REMEDY PENDING | Donor framework resource `isrb_alert_title_issue_detected` matches exactly. Saved log lines 75147 and 583523-583525 show the startup-recovery alert and SystemUI health-check failure followed by `WARM_REBOOT`. Determine whether recovery state is stale or failures continue; do not disable the watchdog. |
| Phone cannot be used without authorization | FIXED ON THE NO-KG BASELINE | Pam's no-KG rollout receipt confirms donor service/client absent and no new Knox Guard remote-lock events after the approved media-preserving selective reset; the owner completed legitimate setup. Source commit `7f8f3d3`. The subsequent face candidate failed separate boot gates and is withdrawn; its rollback receipt is pending. This does not claim all feature tests pass. |

### Pam's read-only snapshot: 2026-11-09 07:57Z

| Area | Captured state | Functional gate still open |
|---|---|---|
| Boot/display | Boot completed; uptime 12 min; kernel 4.14.113; verified boot orange. SystemUI renders the Knox Guard security mode in logs. | Fresh screenshot/current window and longer stable runtime; orange is not proof of enrollment. |
| Touch | No physical test in these captures. | Owner taps/swipes; do not inject input into the locked session. |
| Wi-Fi/5 GHz | Wi-Fi enabled, `wlan0` up, not connected. | Actual association and traffic, with band/frequency recorded. |
| Hotspot | No second-client or traffic test. Wi-Fi capability logs have an empty 5 GHz channel list. | Owner-approved 2.4/5 GHz operation; a client scan is not enough. |
| Fingerprint | Provider registered, zero prints. | Owner enters PIN on the phone, enrolls, and confirms an unlock. |
| Audio | AudioFlinger output threads on the speaker route at 48 kHz. | Audible speaker/earpiece/jack and microphone tests; no saved recordings. |
| Cameras | Three public camera devices; no active preview clients. | Front/rear preview only; no shutter or video saving under the media boundary. |
| SIM | No SIM; Knox Guard view reports no-SIM state. | Calls/SMS/data with an owner-provided SIM; no IMS claim. |
| Battery | USB powered, level 100, temperature 29.1 C, status 5 and health 2. | Response to unplug/replug and charge/discharge over time. |
| Sensors | Nineteen hardware sensors listed, including accelerometer, gyro, magnetometer, and Samsung physical proximity. | Response to movement and proximity; enumeration is not a pass. |
| Performance | SystemUI: 2878 frames, 128 janky (4.45%), p99 200 ms. Launcher: one frame only. Load 17.08; `free` reports 5405/5607 MiB used; `top` also reports substantial cached memory. | Stable, unlocked idle benchmark; one launcher frame is not a meaningful score, and used-memory totals alone do not prove pressure. |

Capture 14 at 08:19:56Z: screen awake; current focus `NotificationShade`, focused application Settings `WifiPickerDialog`; no resumed-activity line. Shipping API is 28, Knox Guard state is `Error`, and boot-KG/recovery-alert properties are unset. Window focus alone does not prove the phone is unlocked. The no-SIM notice is in the captured Knox Guard view; the security mode is not a SIM PIN/PUK challenge. The owner's normal PIN cannot be tested because that view offers no PIN entry.

Fresh touch, Wi-Fi association/5 GHz, hotspot, fingerprint enrol/unlock, audible audio, camera previews, SIM operation, battery/charging changes, sensor response, and controlled performance tests are **NOT RUN by Dwight**. The earlier wizard baseline remains historical. A registered hardware abstraction layer (HAL), a scanned access point, or an enumerated camera is not a functional pass.

The approved `--omit-donor-knox-guard` implementation is in `tools/oneui/build_oneui_port.py`, with a bounded DEX patcher and standard-library tests. Eleven tests pass, including the private donor after the unchanged power/health services patcher. The default path retains the original services output and APK; opt-in changes one gate plus DEX header signatures/checksums and removes only `/system/priv-app/KnoxGuard/KnoxGuard.apk`. See `KG-REFLASH.md` for the exact build/operator handoff and proof limitations. No whole image was rebuilt or flashed by Dwight.

God relayed the owner's flash approval. The owner subsequently said the SD card is removed and authorized reflash/erasure; Dwight retains the narrower, `/data/media`-preserving selective-reset boundary. No full format, bootloader/modem changes, raw credential-database deletion, or automatic secure-state reset is included. Pam performs the device operation and records its results. SSRM/SDHMS and startup-recovery controls remain unchanged; the thermal warning can recur.

See `TRIAGE.md` for evidence and physical test gates. No device writes, reboot, wipe, flash, kernel change, or protected-storage access was performed by Dwight during this takeover. The skill-repo source/documentation mirror is staged as a patch for Pam to apply; that checkout and Git metadata are outside this session's writable scope. No commits or publication by Dwight.

### Owner-reported setup verification: 2026-11-09 09:07Z

The owner reports: "an unauthorised attempt has been made to reset your device to factory default settings.connect to a wifi or mobile network to verify your identity". This is consistent with Factory Reset Protection (FRP), a separate setup identity-verification gate from the recorded Knox Guard remote lock. Samsung's owner-recovery guidance calls for network access and the Google account previously linked to the device; credentials must be entered by the owner on the phone, not sent to an agent.

At this 09:07 checkpoint, Pam's build/flash/reset receipt and image hash had not yet been received by Dwight. This reported screen alone did not verify the flashed image or prove the donor Knox Guard service was absent. Do not repeat resets, erase persistent/security partitions, or attempt to bypass verification. The owner subsequently reports legitimate setup working; this is not a completed physical feature matrix. Source: Samsung Support, "Google Device Protection on your Galaxy phone or tablet", checked 2026-11-09.

### Confirmed no-KG rollout baseline: 2026-11-09 09:34Z

Pam reports a successful build and verified flash of `system-oneui9-no-kg.img`, SHA-256 `fb34cc9181cabfc5c409e3cd1af359af83a452da260744a4761d3e70e3a49a5c`, after the approved selective reset preserving media. Post-boot: `knoxguard_service` not found, `com.samsung.android.kgclient` absent, SamsungDeviceHealthManagerService retained, and no new Knox Guard remote-lock events. Its source is integrated on private `oneui9-experiment` as `7f8f3d3`. Pam later confirms this baseline set `sys.boot_completed=1`; it remains the known bootable rollback image. This is the successful Knox Guard compatibility fix only, not a face, Camera, recovery-alert or whole-feature pass. No additional data reset is authorized by the later face rollback or replacement work.

### SystemUI crash confirmed: 2026-11-09 09:16Z

After a preliminary "its working" report, the owner paused commits for personal testing and then reported a SystemUI crash. The growing host capture `fw-oneui9/work/wiz_ssrm.log` confirms repeated fatal exceptions at device log times 02:14:51, 02:14:57, 02:15:03 and 02:15:10. SystemUI calls `FaceManager.semGetSecurityLevel(boolean)` on a null object in `KeyguardUpdateMonitor.isFaceClass3()`, through `KeyguardViewMediator.scheduleNonStrongBiometricIdleTimeout` and `handleShowInner`.

The subsequent startup logs at 02:16:18 report zero declared `IFace` instances and `AuthService: Face configuration exists, but FaceService is null.` At 02:16:42 SystemUI crashes with the same null dereference again. This establishes the immediate crash path: donor lock-screen code assumes an available face service that the captured runtime does not provide. It does not establish whether a usable legacy face provider exists or which configuration change is sufficient; read-only provider/configuration checks are requested from Pam before selecting a fix.

A filtered complete Java stack and startup diagnostics are saved privately as Dwight's `artifacts/HAG-11/systemui-face-null-20261109.txt`. Other recent native aborts affect Bluetooth and `fabric_crypto`; their causes are not established by this SystemUI stack. At this diagnostic checkpoint no new code patch, flash, reset, restart, commit or device write was performed by Dwight. The subsequent unattended repair instruction supersedes the earlier testing hold; it does not authorize authentication bypasses or protected-media access.

### Unattended repair and verified no-KG rollout: 2026-11-09

Pam (`pam-mw90et5z`) reports the no-KG image flashed and booted after the selective reset preserving `/data/media`: donor KG service absent, client absent, SDHMS present and no new KG remote-lock events. Source/tests/docs are integrated as `7f8f3d3` on private `oneui9-experiment`. The owner passed the later legitimate setup verification and reported normal operation before the face-related SystemUI crash. This operator receipt supersedes the earlier unreceived-rollout notes; it does not prove the remaining physical feature gates.

The owner then requests face recognition removal, reports `safemode systemui`, authorizes unattended repair/reboots and asks for a commit after each successful fix. Recent host logs confirm SystemUI safe mode skips lock-screen/plugin effects; this is not proof that Android's entire device is in safe mode. Recovery safeguards remain enabled.

**WITHDRAWN: the `--disable-donor-face` candidate failed runtime validation.** Ten offline factory tests passed, but did not cover SystemUI's feature-gated provider or system_server consumers. The builder no longer accepts this mode. Do not apply the old source/skill packet or use the historical command in `FACE-REFLASH.md`.

Pam's `17_face_image_postboot.txt` records the correctly built and flashed candidate (`15bd055d5f3fd3b6e6470aca29996089d94c98c24901efe211666d42ee5ae61b`). At device time 03:41:34, SecureLockDeviceService.onBootCompleted receives a non-null FaceManager backed by null IFaceService and crashes in registerBiometricStateListener. This new boot blocker prevents sys.boot_completed from being set. The original SystemUI isFaceClass3 null-manager crash also recurs at 03:41:31 and 03:41:38: its provider returns null when the face feature is absent, bypassing the changed framework factory. The global nullable-factory approach is rejected; retain the original framework and face-unavailable state.

The saved `18_rollback_receipt.txt` confirms the system-only rollback to the known-good no-Knox-Guard image reached `boot_completed=1`, restored the original framework hash and performed no further reset. The original SystemUI face-null crash persisted. The replacement null guard has now passed host validation; its phone-runtime gate remains open. Preserve PIN/fingerprint, recovery safeguards, camera privacy enforcement and SamsungDeviceHealthManagerService.

The same capture confirms effective ro.product.model=SM-A266B, system/system_ext model SM-A266B and vendor/ODM model SM-M307F. About therefore reports donor identity. A separate display-only M30s correction is proposed; no hardware, security or account identity changes are authorized or recorded.

The owner reports Samsung Camera fails while Magnifier and a third-party camera work. At device log time 03:04:41 the Camera service reports Samsung Camera's UID inactive, camera privacy false, then failed client initialization mapped to `CAMERA_DISABLED`. Samsung Camera is being paused/stopped in that same interval. This is a foreground-access failure during that attempt, not proof of an enterprise policy restriction or dead hardware. Fresh first-failure diagnostics and a preview-only retest after stabilizing SystemUI are requested from Pam. No camera permission/privacy-policy bypass or camera functional pass is recorded.


### Replacement SystemUI candidate: host validation, 2026-11-09

Pam built `system-oneui9-systemui-nullguard.img`, SHA-256 `60ea39a7be2af5fa53a96f5897a86d49f654f85a0d162237144df20af4a54038`, as an APFS clone of the hash-verified, bootable no-KG baseline. Only SystemUI's validated `isFaceClass3()Z` method changes and its stale application `odex`/`vdex` files are removed. Original framework and boot-framework preoptimization are retained; services, SDHMS, fingerprint shim and runtime APEX bytes match the baseline. Read-only `e2fsck -fn` exits 0; SDK disassembly confirms the null branch. Fourteen SystemUI tests and eleven Knox Guard tests pass with real donor inputs, no skips.

The owner explicitly requests a flash. **No flash or fresh phone-runtime test was performed in this session:** The initial ADB attempt could not install its local tcp:5037 socket (`Operation not permitted`) under the then-restricted session. Permissions later changed externally to unrestricted access; per god's follow-up dispatch, phone access has not been retried and the ready package is reported before any flash. This is an offline-validated candidate, not a resolved runtime defect. See `FACE-REFLASH.md` and the private `systemui-nullguard-20261109/receipt.json` for the concrete image, gates and evidence. No data reset, protected-media access or verification-policy changes occurred.

The completed `FACE-REFLASH.md` handoff now includes exact Bash preflight, system-only stream, all 19 host/device window comparisons, known-good system-only rollback and bounded post-boot checks. Bash/embedded Python syntax checks pass; candidate/baseline hashes and read-only filesystem check were repeated successfully. No phone commands were executed for this handoff.


### Verified SystemUI rollout and camera diagnosis: 2026-11-09

The owner restored unrestricted access and god released the device-operation hold (message `2026-11-09T18-07-41-314Z-609a11`). Pam confirmed serial `RZ8M9187SXD`, vendor `SM-M307F`/`m30s`, TWRP `3.7.0_9-0`, system `/dev/block/sda25`, 5,033,164,800 bytes and unmounted state. The candidate `60ea39a7be2af5fa53a96f5897a86d49f654f85a0d162237144df20af4a54038` was streamed to system only, without reset, cache deletion, other partition writes or media access.

Initial window 0 differed because recovery transiently mounted system/read `build.prop`: a complete byte comparison of the first 256 MiB found 37 changed bytes, confined to primary-superblock mount/write metadata and inode 1954 access-time/checksums. After rechecking the unmounted state, Pam restored only candidate blocks 0 and 755 (4096 bytes each) using non-PTY ADB shell writes to EOF. TWRP's `dd` rejects `conv=notrunc`; no unsupported option was used for the successful writes. Every final read-back window 0–18 matched its host hash before reboot (18×256 MiB + 192 MiB). The host image was unchanged. Detailed original mismatch, bounded correction and all hashes are in private `systemui-nullguard-20261109/flash-receipt.json`.

| Gate | Observed outcome |
|---|---|
| Android boot | `sys.boot_completed=1` |
| Stability | Eleven samples over 300.218 seconds: system_server PID 5422 and SystemUI PID 6071 unchanged, uptime advancing; no face-null/SystemUI fatal exception in bounded captured buffers |
| Original components | All eight phone hashes match the receipt: original framework, services, SDHMS, fingerprint JAR/launcher/init, runtime APEX; modified SystemUI matches its expected APK hash |
| Keyguard/launcher | Keyguard service registered/showing; later host screenshot shows normal unlocked One UI Home. Owner-entered PIN test not performed by the agent |
| Fingerprint | Provider registered, zero enrolled prints, zero HAL deaths; enrollment and physical unlock remain owner-only |
| Thermal/KG | SDHMS installed and running (PID 7568); donor KG service and client absent; thermal policy was not changed |
| Recovery state | `debug.sysui.safemode` empty, enable_isrb false, rescue level and alert count 0. No safe-mode lines found in bounded current SystemUI PID log; owner-visible label not independently confirmed |
| Remaining native defects | Bluetooth aborts on real-time scheduling; fabric_crypto aborts because Fkeymaster service is absent. These appeared in the earlier baseline and remain separate work |

The owner then reported Camera failure and requested screenshots. Direct-to-host screenshots captured the normal home and Samsung Camera's black preview with controls. Fresh foreground logs repeatedly show `PrepareMakerRequest: picture size is not supported - 4080x3060`, followed by CONNECTING→SHUTDOWN, after the rear device successfully opens. Rear camera 0 advertises JPEG `4000×3000`, not `4080×3060`. Front defaults also target unsupported donor dimensions (`4128×3096`). The donor floating feature assigns ultra-wide camera ID 2, while this vendor reports that ID as FRONT; hidden rear camera 50 reports `3264×2448`. Camera permission is granted and AppOps allows it. This establishes a donor camera-profile mismatch, not a missing registered camera service. No photos/videos, permission/privacy changes or camera repair were performed by Pam. Evidence is private under `systemui-nullguard-20261109/camera/`.

The owner's latest instruction explicitly delegates camera repair to a subagent and expands the task to restoring normal Samsung apps and home-screen content. One camera temp was requested through Pam's own spawn-requests; it owns desk/source work only, with Pam retaining sole phone-write ownership. Apps and launcher restoration are in progress; the overall One UI port is not marked complete.

### Wallpaper, shade and video repairs: 2026-11-09

The owner requested restoring the normal One UI experience, fixing Wallpaper and style, restarting after fixes and committing each successful change. The launcher is the updated Samsung One UI Home 18.0.07.61; `TouchWizHome_2017.apk` is its historical preload filename. Galaxy Store, Clock, Messages, Calculator and Calendar are installed. Internet and Notes remain unverified.

- **Wallpaper root cause:** DressRoom, the original privileged Samsung package implementing both Home and Settings wallpaper entry points, had been removed by debloat. The revised source retains DressRoom and Weather. The candidate contains the original signed APKs and all 11 checked wallpaper library, permission and preload dependencies; no package re-signing or installation-policy change. Screen launch after the image restart remains a required gate.
- **Rear photo preview:** generated XMLs use advertised vendor sizes instead of donor dimensions. Two saved values alone were migrated: `back_camera_resolution` 275→175 and `front_camera_resolution` 32→148, preserving remaining preferences, file metadata and media. Fresh rear preview renders. Physical capture quality and front preview have incomplete coverage.
- **Shade:** matched original/trial SystemUI processes, allowed 30 seconds to initialize, retain populated full quick-setting grids and the existing Home widget/layout. Original screenshots show a transparent panel; the trial uses Samsung's reduced-transparency dark background. Earlier startup/black captures and “No controls” remain retained and are excluded from this acceptance comparison. No tile settings or layouts were reset.
- **Video root cause:** selecting FHD/30 Video calls the original media service's `ACodec::reconfigEncoder4OtherApps`. It asks `fread` for 512 bytes into a 255-byte process-name buffer, then terminates at the returned offset. Android FORTIFY aborts mediaserver before Camera can connect the recording surface, leaving a 1×1 surface and a frozen preview. The pinned repair changes the count to 254 in one ARM64 instruction (two bytes), preserving FORTIFY, the 255-byte object size, terminator, call checks and the application binary interface. Seven real-binary tests pass, including disassembly and bounded-change checks. A temporary bind trial retains the media-service PID for 29 seconds of foreground FHD/30 video preview; screenshots render the live scene, return to Photo works, and the bounded log has none of the original FORTIFY, server-death or 1×1-surface failures. The agent did not start recording; saved video and playback remain owner tests.
- **Lens switching:** the owner reports 2×→1× selects ultra-wide instead of the normal main lens in Photo and Video. A separate desk worker investigates lens/zoom routing. This is not covered by the encoder fix, and no corrected lens-switching result is claimed.

The composed candidate is `fw-oneui9/work/out/system-oneui9-experience-video.img`, SHA-256 `fb6227c4fffe6031c914c3138fbd89471941a12493bef9d59e85917d5c51714a`, 5,033,164,800 bytes. It descends from the preserved `c895095f...` experience candidate and the verified `60ea39a7...` SystemUI baseline. Read-only `e2fsck -fn` exits 0, all ten protected hashes and 11 wallpaper dependencies match, and 116,277,248 bytes remain free. Camera APK, original framework/services, fingerprint artifacts, thermal service and runtime APEX are retained.

**Rollout checkpoint:** serial `RZ8M9187SXD`, vendor `SM-M307F`/`m30s`, TWRP `3.7.0_9-0`, system `/dev/block/sda25`, size and unmounted state passed. System write ran 20:00:26–20:03:54 UTC and reported exit 0. USB disappeared before the next sync/readback command; the owner confirms the phone remains in TWRP. **No readback pass or reboot is claimed.** Verification will resume without a blind repeat write once USB is restored. The failed transport event and write receipt are retained privately under `experience-video-20261109/flash-receipt.json`. All 19 matching readbacks must precede reboot, then original component hashes, wallpaper entry points, Weather, camera previews, populated shade and at least five minutes of system stability must pass before claiming persistence.

### Recovery readback diagnosis: 2026-11-09

USB returned with the phone already booted into Android. Fresh serial and vendor identity matched `RZ8M9187SXD` / `SM-M307F` / `m30s`; boot completion was 1. All ten protected component hashes and both corrected camera XML hashes matched. DressRoom and Weather APKs were absent, SystemUI still had the earlier face-only hash, and `libstagefright.so` retained the original hash. This disproved complete installation of the latest candidate despite the earlier host command returning 0.

Pam returned the phone to TWRP and passed the serial, recovery, resolved system-partition, size and unmounted gates. The verify-only packet stopped at window 0 and did not request a reboot. A separate read-only diagnostic checked all 19 windows: 13 match the candidate; windows 8, 14, 15, 16 and 18 exactly match the older baseline. Window 0 differs by 91 bytes confined to 4 KiB blocks 0 and 755; all other bytes in that 256 MiB window match the candidate. Original failed flash and verification receipts remain unchanged.

A harmless transport probe showed `adb exec-in 'exit 7'` returning host status 0, while `adb shell -T 'exit 7'` returned 7. A 4 MiB binary stream sent through `shell -T` produced the expected SHA-256. The earlier `exec-in` return code cannot establish remote write completion. The exact transport interruption that left old data in the five windows is not established.

A bounded correction packet is prepared for those five windows and the two identified metadata blocks, using `shell -T`, immediate readback after each corrected window and a fresh complete 19-window comparison before reboot. The correction completed: all five old-data windows and the two metadata blocks passed immediate readback, then all 19 fresh windows matched the unchanged candidate before a normal reboot. The correction wrote 1,216 MiB plus 8,192 bytes to system only; the other 13 windows were retained. The private `repair-receipt.json` links the original failed flash, failed verify and diagnosis receipts by SHA-256; their bytes remain unchanged. Post-restart runtime checks are in progress. Private evidence: `experience-video-20261109/{reconnected-android,verify-receipt,diagnostic-windows,window0-byte-diagnosis,transport-probe}.json`.

### Post-recovery runtime and app failures: 2026-11-09

The unchanged `fb6227c4...` image passed all 19 fresh raw readback windows before reboot. Android then completed boot; all 25 unique protected, restored, modified and wallpaper-dependency file hashes matched. Eleven samples spanning 300.208 seconds retained system_server PID 5435 and SystemUI PID 6114. The fingerprint provider reports zero HAL deaths and zero enrolled prints; SDHMS is running. Home retains its existing analog Clock widget, shortcuts and Messages dock entry. No physical fingerprint, recording/playback or media test is claimed.

**Wallpaper is not repaired:** its main screen renders, but the owner reports editing crashes. Full Java logs show DressRoom `fi.d.onResume` failing to register a content observer for absent authority `com.samsung.android.app.aodservice.provider.LockScreenDataContent`. The AOD package is absent; removal by debloat is not established. Updated Galaxy Themes 6.0.15.5 runs as a user app without a system preload and fails to create `ContentsService` because `platformApi` is uninitialized. ThemeCenter remains installed as the original privileged package. An isolated dependency audit owns the minimum repair; no missing provider is fabricated and no permission check is bypassed. Additional current Java failures include SCPM query-user permission rejection and CellBroadcast background-service start rejection.

**Bluetooth has two observed stages:** before the trial it aborts repeatedly while requesting SCHED_FIFO priority 1. Captured `bt_main_thread` has UID 1002 and CAP_SYS_NICE, but belongs to a foreground CPU group with zero real-time budget on a kernel with `CONFIG_RT_GROUP_SCHED=y`. A guarded temporary change of only `/dev/cpuctl/foreground/cpu.rt_runtime_us` from 0 to 50,000 allows native SCHED_FIFO operation. The root budget stays 950,000 microseconds per 1,000,000-microsecond period; no capability, APK/APEX, security, framework, thermal or data change was made. All eight trial samples show the native real-time thread and stable core processes. Bluetooth nevertheless restarts after a BLE startup timeout, so it is **not functionally verified**. The legacy HIDL hardware interface initializes, resets complete, and an unsupported Samsung vendor command produces an invalid-capability response; secure-storage warnings also occur. Neither warning is yet proven to cause the timeout. The budget trial is not baked into the image. Private evidence lives under `experience-video-20261109/bluetooth-rt/`.

Fresh notification captures show the dark stock fallback with populated compact controls. Full-panel and final video/lens checks remain incomplete: screen-off captures and captures showing a different foreground app are retained and excluded. The owner requests a stock Samsung home arrangement; no launcher reset or database replacement has occurred. Internet, Notes and a Google Search widget provider are absent in the current inventory; their official installation and Home placement remain pending.

### Bluetooth startup repair: validated temporary trial, 2026-11-09

A live stack establishes the remaining timeout: Bluetooth waits inside the donor
VaultKeeper client for an absent AIDL service, while the original M30s HIDL 2.0
service and daemon are running. Original M307FXXS4CWC2 system libraries supply
all four functions imported by the unchanged donor Bluetooth JNI. No secure
storage operation, permission check or native instruction is patched.

The first directory bind in init's namespace was ineffective: Bluetooth still
mapped the original donor client from its separate app namespace. After binding
only Bluetooth's library directory in zygote's namespace and letting the manager
restart it, the process maps the genuine stock client and HIDL interface. It
reaches ON in about ten seconds, remains ON through the trial samples and later
checks, and retains system_server 5435/SystemUI 6114. The temporary 50,000µs
foreground real-time budget remains necessary; root budget remains unchanged.
The global donor libvkmanager, framework and real vendor service are retained.

Five real-input host tests pass. Candidate system-oneui9-bluetooth.img, SHA-256
9643cdf725297ce4b88e5ba200afd631847b3f555526e0b60fd63f3ade741201, preserves all
31 checked file hashes and passes e2fsck -fn; 100,298,752 bytes remain free. Its
init action runs before zygote so the scoped libraries and budget survive boot.
**Persistent system flash is verified:** the single shell-T stream completed
with exit 0 at 21:39:11 UTC; all 19 raw windows matched at 21:40:21 UTC before
normal reboot. No corrective write was needed. Post-restart acceptance remains open. The
screen-off screenshot is excluded from visual acceptance; scan, pairing,
reconnect and headset audio remain open. See BLUETOOTH-LEGACY.md for provenance,
bounded source option, operator gates and rollback.

### Bluetooth restart and discovery acceptance: 2026-11-09

All 19 raw readback windows passed before restart. Eleven runtime samples over
300.360 seconds retain system_server 5435, SystemUI 6094 and Bluetooth 6171;
boot is completed and Bluetooth is ON throughout. All 31 unique file hashes
pass, actual app maps show the original M30s VaultKeeper/HIDL libraries, the
global donor library is unchanged and foreground/root real-time budgets stay
50,000/950,000µs. Fingerprint reports zero HAL deaths and SDHMS is retained.
Bluetooth reports zero crashes since boot. The Settings screen displays ON
and three discovered devices; its manager dump reports active discovery.
At eleven minutes the same processes remain and the adapter is still ON.
No pairing or connection was performed; audio/reconnect remain owner tests.
Private evidence: `bluetooth-20261109/runtime-assessment.json`, runtime receipt,
`ui-check-receipt.json`, `bluetooth-settings.png` and `settings-manager.log`.
Wallpaper editing and stock Home layout remain separate unfinished work.

### Wallpaper provider, editors and preset save verified: 2026-11-09

The original ClockPack_v80 and Galaxy Themes preloads are restored in
`system-oneui9-wallpaper.img`, SHA-256
2c8bd3d67a376282ce6654f3945f307f1db7256ac227696d8326d54f9cb01d0f.
All 19 raw windows match before reboot; all 40 phone hashes and eleven runtime
samples over 300.344 seconds pass. system_server5432/SystemUI6091/Bluetooth6182
remain stable, Bluetooth stays ON, fingerprint has zero HAL deaths and SDHMS is
running. The original framework and all protected components remain.

ClockPack registers the missing LockScreenDataContent authority. The existing
Galaxy Themes6.0.15.5 update is retained and now receives system privileges and
MODIFY_THEME. Home and Settings entry points, lock-screen clock Font and colour,
Home wallpaper editor, Change wallpapers and Colour palette render. Saving the
existing Samsung preset to Home only passes: wallpaper ID15→22, lock ID21
unchanged. No photo/media selection or colour preference change was made.
Themes renders its catalog and runs ContentsService; the owner must handle its
Privacy Notice. Store-theme application/downloads and hardware AOD are untested.
A bounded AndroidRuntime capture contains none of the prior provider/platformApi
or related package Java failures; core and Bluetooth PIDs remain unchanged
after these actions. Full packet/evidence limits: WALLPAPER-DEPS.md. Stock Home
content and lens-switching runtime remain open.

### Further wallpaper report and app restoration checkpoint

The owner reports a wallpaper save remains on its applying animation. This is
not covered by the earlier successful preset-save check. A subsequent read-only
capture shows Home with Home wallpaper ID22 and lock ID21 still unchanged from
that test; no related Java/native crash was found in the bounded logs. The exact
wallpaper type and an active applying-screen capture are requested; no failure
cause or repair is claimed yet. Phone input is left to the owner during this
reproduction.

Samsung Browser30.0.5.27 and Samsung Notes installed from their official Samsung
Galaxy Store listings using normal installer prompts. Google installed from
Google LLC's Play Store listing with the owner's existing beta enrollment;
package paths and version dumps are retained privately. A stock Weather4x1
widget renders its existing configured forecast. Browser has a Home shortcut;
additional shortcut/Search placement, requested Weather city and a final
restart/persistence check remain open. No app history, notes or user media
were opened.

The optional lens source builder was integrated after ten fresh real-artifact
builder tests pass. It is off by default, pins the original Camera APK, preserves
unrelated APK members/signing-block bytes/native alignment and removes only
Camera's stale odex/vdex. The original Camera APK is still on the phone; lens
preview, persistent image and runtime checks remain unverified.

### Owner wallpaper apply stall captured

A fresh owner attempt reaches DressRoom's `SAVING_WAITING_OBJECT` state after
the editor reports that its object-processing result is not ready. Image saving
finishes, but Home wallpaper ID 22 and lock ID 21 remain unchanged. No parent UI
inputs were issued. IPService 12.0.07 separately waits for the missing AIDL SNAP
service while the legacy vendor's SNAP 1.2 process is present; a causal link is
under investigation. A Themes service-connection leak is also recorded, without
claiming it causes this stall. The prior built-in preset success does not cover
this path. Details and evidence limits are in WALLPAPER-DEPS.md.

System_server 5432, SystemUI 6091 and Bluetooth 6182 remain alive with unchanged
process IDs. The temporary plugged-in screen-awake setting is restored to its
original value 0. No restart, new flash or wallpaper fix is claimed here.

### DressRoom-only availability trial expired without apply acceptance

The temporary trial omitted only the ArcSoft object-capture Java Native
Interface (JNI) entry from DressRoom's isolated library view. A Java path probe
confirmed the availability gate false; the original APK, global JNI and retained
core-library hashes were unchanged. The owner's wallpaper save was not verified.

A fresh 23:41 UTC screenshot shows Home, with wallpaper IDs still Home 22 /
Lock 21. Android killed the idle DressRoom process 28619 as `empty #31` at
phone time 16:41:52; its process namespace trial expired naturally. The logs
record process exit rather than an app crash. Original APK/JNI hashes and core
process IDs 5432/6091/6182 still match; the temporary screen-awake setting is
restored to its original 0 and verified. No global fallback image was flashed.

The same owner preview is needed for a fresh guarded comparison. Applying,
wallpaper identifier change and restart persistence remain unverified. Details:
[WALLPAPER-OBJECT-WAIT.md](WALLPAPER-OBJECT-WAIT.md).

### Scoped-helper cleanup and identity hardening

Two real mount failure tests failed before the cleanup fix and pass afterward:
path overflow and unexpected file type leave zero task mounts and restore the
original library directory. Wrong-UID and stale-starttime tests also pass by
rejecting the target with exit 2. A matching-identity case passes, and its parsed
starttime matches raw process stat field 22. A separately compiled helper-only mirror passes
the Java absence check; the global mount inventory, original APK/JNI/library
hashes, core PIDs and restored screen-awake setting match exactly before/after.
The previously applied source/binary/receipt remain unchanged.

The hardened helper requires process starttime and UID in addition to the
existing command-line/namespace guards, and cleans up after the helper-only
probe. Its app-mode trial and actual wallpaper save remain pending. No phone
UI input, app mount, restart or global fallback flash occurred in this validation.

### Owner frame wallpaper Apply succeeds in a reversible app-only trial

The owner reopened the same pink dog/frame preset, already targeting both Home
and Lock (`which=7`). The fresh reviewed DressRoom-only availability trial
passes: actual SDK support is false, save enters `SAVING` with no object wait,
Done dismisses to Wallpaper and style, and the shared Home+Lock identifier
changes to 24 (previously Home 22 / Lock 21). Both settings thumbnails and actual
Home render the selected wallpaper.

The temporary library view is restored with the same guarded identity; task
mounts are absent, original APK/JNI/library hashes and global mount inventory
match, core PIDs 5432/6091/6182 remain, and screen-awake is restored to 0. The
saved wallpaper remains visible after rollback. No global candidate flash, APK
modification, reset or reboot occurred. Future edits still need a persistent
compatibility fix; normal-restart persistence and physical keyguard acceptance
are untested. Evidence and limits: [WALLPAPER-OBJECT-WAIT.md](WALLPAPER-OBJECT-WAIT.md).


### Drawer screenshot transport failure isolated; translucent repair pending

The existing populated panel and forced reduced-transparency APK remain installed.
The baseline records 159 / 491 janky frames (32.38%), including wake/scene changes.
An awake-only injected-gesture run reproduces repeated Window Manager bitmap
parcel exceptions and ends on Home; it cannot establish successful drawer
acceptance or a matched performance improvement.

Generated native-filter processing passes. Normal bitmap parcels at 64 × 64 and
216 × 468 reproduce `Could not copy bitmap to parcel blob`; the same bitmaps
converted with `asShared()` roundtrip successfully. Shared-memory creation also
works. A separate local hardware-buffer display capture and Samsung filter pass
in a root diagnostic process. All protected hashes and core process IDs are
retained, and temporary screen-awake state is restored.

These identify an actual failing transport path and a potential app-only capture
alternative. The normal SystemUI context, layer exclusion, caching, smooth
translucent rendering and persistence are unverified. The original-accessor trial
has not run, and no APK, image, native library, framework, kernel or policy change
was applied. Reproducible probes and limits: [SHADE-BLUR.md](SHADE-BLUR.md).


### SystemUI-only capture transport candidate passes host checks

The frozen capture candidate changes only the screenshot-provider behavior and
adds helper classes in one DEX. All unrelated APK members/offsets and the stock
filter are retained. Four real-provider/ZIP tests, callback lifecycle tests,
concurrent flight checks, DEX integrity and native alignment pass. The ordinary
APK signature remains invalid; enforcement and permissions are unchanged.

The candidate has not been bound or run in SystemUI. Its forced opaque accessor
remains for the first transport comparison. Normal app loading, buffer delivery,
translucent populated panels, frame timing and persistence remain unverified.
The frozen producer/receipt and live trial gates are in [SHADE-BLUR.md](SHADE-BLUR.md).


### Capture callback lifetime corrected; native sealing control measured

Version 3 failed a new dispatch-return-before-callback regression and is held
from phone use. Version 4 waits for caller, dispatch and callback completion;
missing callbacks retain one listener and keep capture closed until restart.
Late-result cleanup, five boundary cases, six event orders, 100 concurrent runs
and prior host checks pass. Its frozen APK still changes only capture transport
in one DEX; it has not been bound or accepted on the phone.

A separate generated-byte native probe reproduces `EINVAL` for the exact
large-bitmap seal mask `0x16`; creation/full writes succeed and the reduced mask
`0x6` diagnostic control succeeds. This adds evidence for the identified Bitmap
JNI sealing incompatibility, without a protection change or direct JNI errno
trace. Original app/framework/native hashes, core PIDs and awake setting remain.
Evidence and trial limits: [SHADE-BLUR.md](SHADE-BLUR.md).


### First capture-only APK trial stopped; rollback verified

The released v4 candidate loaded in the normal SystemUI process. A faulty
settled-Home observation stopped the attempt before capture-helper execution or
matched API panel scenes. Ordinary unmount was busy; fresh ownership checks
preceded a detach of only that bind and a SystemUI restart. Original APK bytes
and metadata, process view, protected hashes/core PIDs, full mount inventory and
screen-awake value 0 are verified restored in a separate linked receipt.

The corrected operator passed nine relevant host checks; its separately released
attempt and restoration are recorded below. The capture APK remains unchanged; capture, translucency,
smoothness and persistence are unverified. Details: [SHADE-BLUR.md](SHADE-BLUR.md).

### Second capture-only attempt stopped at expansion observation

The released v4b operator verified normal SystemUI and settled unlocked Home,
then rejected the first compact panel after 500 ms. Trial-process logs show
that expansion completed about one second after it began. The forced opaque
setting also hid the captured-blur container; no helper execution or matched
metrics were obtained. This establishes neither a transport pass nor a failure.

Automatic guarded rollback restored original APK bytes/metadata and process
view, protected hashes/core PIDs, complete mount inventory and screen-awake
value 0. Both exact releases are consumed. A host-only comparison restoring
the stock transparency accessor is submitted for review; no further bind,
translucency, smoothness, persistence or image promotion is claimed. Evidence:
[SHADE-BLUR.md](SHADE-BLUR.md).

### Stock-accessor comparison stopped; observation and opacity gates identified

The independently released exact v4c packet ran once after fresh gates. It
loaded the comparison APK in normal SystemUI and observed settled Home, then
stopped at compact readiness before panel screenshots or metrics. Its retained
dump shows the actual panel fully expanded; the operator also required an
unrelated notification coordinator's `panelExpanded` flag, which stayed false.
Host replay of the actual dump reproduces the rejection.

Stock transparency restoration logs `blurReduced=false`, but the active custom
color produces `maxAlpha=1.0` and hides the captured container. No capture-helper
or trial-process fatal lines are recorded. This does not establish transport,
stock-filter, translucent-panel, legibility, smoothness or persistence acceptance.

Owned rollback and independent read-only postchecks verify original APK global
and process bytes/metadata, protected hashes/core PIDs, complete raw mount
inventory, transparency settings and screen-awake value 0. The exact release
is consumed; no automatic retry or reboot occurred. Receipt/log/summary pins
and the host reproduction are recorded in [SHADE-BLUR.md](SHADE-BLUR.md).

Host follow-up now parses only the bounded notification-panel controller,
rejects ambiguous/inconsistent state and separates new interval helper lines
from startup PASS. Twenty parser/evidence tests, seven new scene-integration
tests and eight inherited cleanup tests pass. The donor's unchanged custom-color
resource path supports alpha 255 and GONE; the winning runtime overlay remains
unverified. The prepared v4d operator is host-only/unreleased and uses the same
APK, so it does not remove that entry barrier. No phone call, retry, theme or
setting change followed v4c restoration. Trace and limits:
[SHADE-CUSTOM-ALPHA.md](SHADE-CUSTOM-ALPHA.md).

One subsequently authorized read-only resource assessment on original SystemUI
resolved both requested colors to the lock-theme's `#ffe9dfcd` and the designer
boolean to false in shell context. The process dump uses a different uiMode
type, so process-equivalent RGB remains unverified. Before/after protected,
original APK, identity, settings, screen-awake and complete mount state match.

Executing the actual donor classifier corrected the earlier static claim:
the default color pair is already non-custom. The host-only proposal preserves
that classifier and changes one maxAlpha branch only: opaque custom 1.0 becomes
existing donor 0.95, with themed RGB, partial alpha and stock guard branches
retained. Ten donor tests and source syntax assembly pass. Root then authorized
host-only assembly: APK `d2e1ef7e…a9e1c4` changes only the reviewed alpha method
in `classes2.dex`; all 16,612 classes compare, other DEX/resources remain exact,
member offsets/signing bytes are retained, and integrity/alignment pass with
expected ordinary signature failure. Root released one v4e operator/postflight
comparison. It stopped at the Home awake gate after the unchanged startup
listener's application-triggered sleep. No PNG, warm helper admission, drawer
scene or measured pairs were produced. Original APK/process view, metadata,
protected state, complete mounts, transparency and stay-awake state were
restored and independently verified. The release is consumed; normal-process
maxAlpha 0.95 / shouldBeGone false logs establish entry behavior only.

Common panel appearance and all capture/visual/gesture/persistence acceptance
remain unverified. The separately prepared v4f operator retains the exact APK,
waits for actual startup sleep completion and proposes one wake before stable
Awake and screenshot boundary checks. Its host preparation was subsequently
reviewed and released once; the consumed outcome is recorded below. V4e outcome/source pins
and limits: [SHADE-STARTUP-RESTORE.md](SHADE-STARTUP-RESTORE.md).


### V4f: capture and stock background application established; drawer still held

One independently released startup-gated comparison ran and is consumed.
Both warm scenes produced new normal-process captures. All eleven captures
are followed by stock filter return and background application on the main
thread. The three saved PNGs show detailed Home but mostly flat beige drawers
with weak white-text contrast. Requested translucency/legibility, gesture
smoothness and persistence remain unaccepted. Complete original app/process,
metadata/protected/settings/stay-awake/mount state was independently restored.

Process-wide API frame summaries are 434/190 janky compact and 132/89 full;
NotificationShade alone is 202/80 and 47/45. Historical original results use
the same API stimulus but different runtime state and do not prove improvement.
Capture waits of 21.7–39.3 ms plus later filter/application work support targeted
main-thread investigation. No new phone operation is released. Frozen outcome
and measurement limits: [SHADE-V4F-OUTCOME.md](SHADE-V4F-OUTCOME.md).
