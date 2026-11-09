# HAG-11: thermal warning, startup recovery, and authorization lock

Updated 2026-11-09. Scope: SM-M307F, branch `oneui9-experiment`, Galaxy A26 donor `A266BXXUCDZJ6`. The owner is past setup according to god. Evidence comes from `fw-oneui9/work/wiz_ssrm.log`, read-only exports from the local image, and Pam's scrubbed captures at `fw-oneui9/work/captures-2026-11-09/` (07:57Z). Keep the historical log distinct from the new captured state.

## 1. Thermal-policy warning

`wiz_ssrm.log:76586` reports `limiter(GPUFreqMax) has invalid value - 845000`; line 76617 reports the parse warning. The unit is kHz: 845000 means 845 MHz. The floating-feature selector is `siop_a26x_s5e8835`, and the APK holds encrypted `assets/siop_default`, `assets/siop_model`, and `assets/ssrm_default`.

Offline disassembly of `com.sec.android.sdhms.settings.k` shows that the policy is read from APK assets. Its optional external model-document method returns null in this build. `SiopExpression.g0` validates CPU/graphics-processing-unit frequency values against supported-frequency sets. A model-policy failure attempts the default policy, then displays the warning if that fallback succeeds. The fallback exists in code; its complete live coverage has not been measured.

`SamsungDeviceHealthManagerService.apk` verifies with Samsung certificate SHA-256 `34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42`; its manifest declares shared user `android.uid.system`. Do not edit/re-sign the APK with a local key, remove the service, skip frequency validation, or invent a hardware frequency merely to suppress a dialog. The removal attempt was reverted in commit `cd2dc65`.

Next: collect the current GPU tables and SDHMS state. A hardware-appropriate Samsung-signed service/policy is a candidate only after signature and framework compatibility are checked. Kernel-side changes go to Pam. Keep model-policy failure distinct from default-policy failure; neither the warning alone nor sensor enumeration proves whether throttling works.

## 2. Serious software issue detected

The donor's `framework-res.apk` contains `isrb_alert_title_issue_detected` with this exact title. Its body says a software problem was detected during startup. The saved log records:

- Line 9292: `reboot,SecRescueParty ISRB_BOOT by com.android.systemui`.
- Line 75147: `IsrbManagerServiceImpl: SetupwizardFinished, show ISRB alert.`
- Lines 583523-583525: a SystemUI package health-check failure and rescue level `WARM_REBOOT`.

Focused SDK disassembly of `services.jar` identifies `SecRescueParty`, `IsrbManagerService`, and the handler that reads/writes `persist.sys.enable_isrb`; recovery also uses `persist.sys.rescue_level` and `persist.sys.isrb_alertnum`. This notice is separate from the thermal-policy warning and Knox Guard.

Next: compare current uptime, recovery properties, and new SystemUI/crash-recovery events. Fix ongoing crashes before clearing any stale recovery state. Do not bake a permanent watchdog-disable property into the image, clear crash evidence, force a reboot, or wipe user data to remove this notice. A live remedy is not validated yet.

## 3. Authorization lock

The original `KnoxGuard.apk` contains `automatic_lock_message`: “This phone can't be used without authorization.” The saved log shows:

- Line 28846: `knox.kg.state : Error`; line 28855: trusted-application (TA) version cannot be parsed because it is null.
- Lines 78548-78556: error state 5, valid platform signature, system-app/enabled/version checks passing.
- Lines 103195 and 103520: `getTAState : -1`, then `setRemoteLockToLockscreen`.

The new capture `12_knox_sdhms_live.txt` records `Set RemoteLock User 0 KnoxGuard(true)` at 07:48:46, via `KnoxGuardSeService` and its Binder interface. SystemUI selects `KNOXGUARD` and remains in that security mode through 07:56:44. The owner confirms "Phone locked" and "this phone cant be used without authorization", no PIN-entry option, and a no-SIM notice. Error code remains unavailable; no PIN is requested. A current screenshot was not captured by Dwight; an earlier secure-window capture was black.

Capture 14 at 08:19:56Z confirms screen awake, `NotificationShade` focus, Settings `WifiPickerDialog` as the focused application, `ro.product.first_api_level=28`, and `knox.kg.state=Error`. `ro.boot.kg`, `ro.boot.kg.bit`, and the three recovery-alert properties are unset. This is not proof of an unlocked screen. The lock was applied before the captured Knox Guard view's no-SIM callbacks; the observed security mode is Knox Guard, not a SIM PIN/PUK challenge. Inserting a SIM is not established as a remedy for the native error.

Focused disassembly of the exported `services.jar` (SHA-256 `79b02cae6fe748ca2242630ea0cb9e8c68936d43d92ad67344589e49c260a3b1`) establishes these boundaries:

- `Utils.getStateAndSetToKGSystemProperty()` calls the native trusted-application state query. A result outside 0..5 maps to state 5, `Error`; -1 is not an unlocked state.
- `SystemServer` starts `KnoxGuardSeService` outside factory binaries, without a shipping-API support gate around that registration. Both the reference vendor and live capture supply `ro.product.first_api_level=28`. Do not lower an identity property just to evade checks.
- `SystemIntentProcessor.handleBootCompleted()` checks trusted-application and client integrity; failure paths call `lockSeDevice`. Removing only `KnoxGuard.apk` can therefore introduce another integrity failure while leaving the framework service active.
- `LockSettingsService.applyRemoteLock()` stores the lock-type-specific `locked` boolean and message through lock-settings storage. `requestRemoteLockInfo()` reads the stored state for types 0..3, including Knox Guard, and restores the information to callbacks. That data survives a system-only flash; merely omitting the startup does not clear it. No lock-settings database or credential records were opened or changed on the phone.

The producer of the lock is confirmed. An incompatible donor secure backend is the leading trigger hypothesis; a missing TrustZone application, native communication failure, incompatible state format, or genuine enrollment is **not distinguished** by a null version and -1 result alone. The client's passing signature checks make an ordinary missing/re-signed client a poor explanation of the captured event. Do not blame the owner's PIN or Google account.

No attempt was made to bypass the lock, remove a device administrator, spoof secure state, modify lock settings or account records, or disable secure-window protection. Genuine administrator/account restrictions require the owner's authorized recovery path. A donor/secure-environment incompatibility requires a compatible implementation or an agreed rollback, not treating a failed TA query as an unlocked state.

### Approved default-off compatibility isolation

God approved the design and recorded the owner's prepaid, non-financed device provenance. The `--omit-donor-knox-guard` option is now **implemented and host-tested**, default off. It omits the paired donor client and only its framework startup registration, leaving other Knox services, SDHMS, the vendor, kernel, ordinary credential handling, and secure/user state unchanged. No general debloat-list removal or fake trusted-application success is used. This is experimental compatibility isolation, not yet a proven live unlock or a remedy for legitimate enrollment.

The patcher resolves complete method signatures, service type, startup/service literals, register bindings, and the existing continuation target. It accepts exactly one site in a valid DEX 041 container, converts the conditional to a same-width `goto/16`, keeps the branch distance, and regenerates only the edited logical DEX's signature/checksum. Missing/ambiguous/changed patterns or a missing paired APK stop the operation. Other JAR members remain unchanged. Eleven tests pass, including the actual donor after the existing services patcher; there was no image rebuild or phone operation here.

God relayed the user's go for Pam to build/flash. The owner then said the SD card is removed and authorized reflash/erasure; retain the narrower selective reset that preserves `/data/media`, not a full format. This clears app/settings/credential/fingerprint setup as well as the persisted remote lock; it does not clear genuine secure-world enrollment or Factory Reset Protection. Pam must use the established selective procedure, verify the data/encryption state, and preserve internal media and rollback. Never delete just the lock-settings database.

See `KG-REFLASH.md` for exact build commands, current storage constraint, artifact verification, and post-boot checks. Pam remains the sole device operator. Physical feature gates follow only after a normal owner-unlocked session; no secure screenshot bypass or PIN in commands.

## Read-only host capture

Run from an authorized host session. This Codex session cannot create the Android Debug Bridge listener. The historical M30s serial is `RZ8M9187SXD`; confirm it with `devices -l` before using it. The donor's system model says SM-A266B, so it is not a reliable physical identity check.

```sh
ADB="$HOME/Library/Android/sdk/platform-tools/adb"
SERIAL=RZ8M9187SXD
"$ADB" devices -l
"$ADB" -s "$SERIAL" shell 'getprop ro.product.vendor.device; getprop sys.boot_completed; uptime; uname -r'
"$ADB" -s "$SERIAL" shell 'getprop persist.sys.enable_isrb; getprop persist.sys.rescue_level; getprop persist.sys.isrb_alertnum; getprop knox.kg.state'
"$ADB" -s "$SERIAL" shell 'dumpsys battery; dumpsys fingerprint; dumpsys media.camera; dumpsys sensorservice; dumpsys media.audio_flinger'
"$ADB" -s "$SERIAL" shell 'cmd wifi status; getprop gsm.sim.state; cat /proc/bus/input/devices'
"$ADB" -s "$SERIAL" shell 'dumpsys gfxinfo com.sec.android.app.launcher; dumpsys gfxinfo com.android.systemui; cat /proc/loadavg; cat /proc/pressure/memory'
"$ADB" -s "$SERIAL" logcat -b main -b system -d -t 20000 | rg 'SDHMS:k.*(policy|parsing)|limiter\(GPUFreqMax\)|getTAState : -1|setRemoteLockToLockscreen|TA version not converted|IsrbManagerServiceImpl:.*(alert|PROP_ENABLE)|SecRescueParty: onHealthCheckFailed|RescueParty: Attempting rescue'
```

Store filtered results privately under `fw-oneui9/work/`; do not commit raw dumps, network/account information, or credentials. These commands do not install anything, inject input, start camera capture, change settings, reset counters, or write to the phone. Do not put a PIN into an Android Debug Bridge command: the saved log demonstrates that shell command lines can be logged.

## Physical feature gates

- Touch: owner taps/swipes and reports whether they land. Device nodes alone are insufficient.
- Wi-Fi: owner joins with their own password, which is never shared. Record association and actual 2.4/5 GHz frequency separately from scanning.
- Hotspot: owner approves changing it; a second client must associate and pass traffic. Do not infer 5 GHz support from an overlay or a client scan.
- Fingerprint: owner enters their PIN on the phone, enrolls a print, and confirms an unlock. Record only success/failure and print count.
- Audio: owner-approved speaker/earpiece/headphone/microphone checks; no unattended tones or saved recordings.
- Cameras: front/rear preview only under the current storage boundary. Do not press the shutter or save video to protected media paths; saved-photo quality remains untested.
- SIM: report HAL presence separately from calls, SMS, data, and IMS. A usable SIM is required for functional tests.
- Battery/sensors: record new charging state/temperature and response to movement/proximity, not just enumeration.
- Performance: first establish a stable, owner-unlocked idle session and thermal status. The existing bench changes UI, dismisses keyguard, and drops caches; do not run it on this locked/recovering session without owner approval.

Never touch `/sdcard`, the SD card, or `/storage/*`. No TWRP Format/Wipe Data. A selective wipe needs a known cause and explicit owner approval. No kernel patch here, no temps, no image publication. Pixel v0.3g remains the agreed rollback option; no rollback was performed.
