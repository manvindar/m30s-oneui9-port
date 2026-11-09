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
| Phone cannot be used without authorization | COMPATIBILITY PATCH HOST-VALIDATED, ROLLOUT PENDING | Capture 12 records `Set RemoteLock User 0 KnoxGuard(true)` and SystemUI `KNOXGUARD`. Capture 14 confirms live `knox.kg.state=Error` and shipping API 28. The owner confirms "this phone cant be used without authorization", no PIN-entry option, and no SIM. The approved default-off builder flag omits only the donor client and its startup registration; tests include the private donor. Stored lock metadata survives a system-only flash and requires the approved selective reset or an authorized recovery path. No phone state changed by Dwight. |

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

Pam's build/flash/reset receipt and image hash have not yet been received by Dwight. This reported screen alone does not verify the flashed image or prove the donor Knox Guard service is absent. Do not repeat resets, erase persistent/security partitions, or attempt to bypass verification. Hold physical feature tests until legitimate owner verification and normal setup complete. Source: Samsung Support, "Google Device Protection on your Galaxy phone or tablet", checked 2026-11-09.
