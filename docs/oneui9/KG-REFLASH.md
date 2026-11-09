# HAG-11: donor Knox Guard compatibility rollout

## Scope and authorization

God approved the default-off design and relayed the owner's flash go. The owner confirms a personally owned prepaid device with no financing plan, the lock text "this phone cant be used without authorization", no PIN-entry option, and no SIM. They subsequently authorized reflash/erasure with the SD card removed. Retain the narrower selective reset that preserves `/data/media`; no full format, bootloader/modem changes, credential-database surgery, or secure-world modification.

Dwight supplies the reviewed source and tests. Pam is the sole build/device operator. **The phone is not yet verified fixed.** Do not publish images or donor files. Keep Pixel v0.3g rollback available.

## What changes

- `--omit-donor-knox-guard` defaults off. Without it, the original services patcher and APK retention path are unchanged.
- With it, `omit_knox_guard.py` validates one exact donor startup block, changes the existing non-factory condition to a same-width `goto/16` to its original continuation, and regenerates the edited logical DEX signature/checksum. It does not change native TA results or other services.
- The builder removes only `/system/priv-app/KnoxGuard/KnoxGuard.apk` after the JAR patch succeeds. Missing paired APK or zero/multiple/changed bytecode sites stop the build. Existing stale services oat removal remains unchanged.
- Other Knox components, SDHMS, ordinary credential handling, vendor, kernel, audio closure, Google stage, and fingerprint shim remain unchanged.
- No safe SIOP asset edit is included: 845000 kHz means 845 MHz; the encrypted Samsung-signed shared-UID APK cannot be casually edited/re-signed. Keep thermal controls intact; the warning can recur. Recovery watchdogs are not disabled.

## Verification already completed

```sh
python3 -I tools/oneui/test_omit_knox_guard.py --donor-services fw-oneui9/work/ref/bin/services.jar -v
```

Eleven tests pass without skips, including the private donor after the existing power/health patcher. They cover default-off behavior, exactly one site, register variation, absent/ambiguous/changed blocks, malformed/checksum-invalid containers, other JAR members, paired APK scope, and rejection without output. The real branch is at `0x23d374`, to existing continuation `0x23d3bc`; only its opcode and DEX signature/checksum change relative to the existing services-patched JAR. Source donor JAR SHA-256 is `79b02cae6fe748ca2242630ea0cb9e8c68936d43d92ad67344589e49c260a3b1`.

There was no whole-image A/B build here. The existing builder generates fresh APEX signing material, so default behavior/component-byte checks must not be represented as a repeated whole-image hash equality result. The unchanged default services patcher and builder branch are the tested guarantee.

## Exact rebuild command for Pam

Run in `/Users/manvindar.singh/Aistuff/m30s-pixel-port` on `oneui9-experiment`, after reviewing the patch/tests. The required inputs below exist. Preserve Pam's **10 GiB free-space floor**; Dwight's 08:42Z check found 15 GiB available. Do not overwrite the base, current port, or rollback image. The existing builder replaces its named output. The agreed output below already existed at 08:42Z: coordinate with Pam before running another build, and do not treat an image's presence as proof of build success.

```sh
python3 -I tools/oneui/build_oneui_port.py \
  --base fw-oneui9/work/out/system-oneui9.img \
  --out fw-oneui9/work/out/system-oneui9-no-kg.img \
  --a14fs fw-oneui9/work/inputs/a14fs \
  --vndk-dir fw-oneui9/work/inputs/vndk30 \
  --audio-closure fw-oneui9/work/lineage16/closure \
  --google-stage fw-oneui9/work/gl/stage \
  --fphal \
  --build-tools "$HOME/Library/Android/sdk/build-tools/36.1.0" \
  --omit-donor-knox-guard
```

Use the same already-working JDK and tool environment as the previous build. A failing command or assertion means the output is **not flashable**, even if an image copy remains on disk. After success, hash the new image, run read-only filesystem checks, inspect the donor APK's absence and SDHMS/shim presence, and confirm the services branch/checksums in the dumped JAR. Pam commits only source/tests/docs and applies the skill mirror; never commit the image, JARs, raw captures, or credentials.

## Persisted lock: why system-only flashing is insufficient

The donor `LockSettingsService.applyRemoteLock()` stores the lock-type boolean/message in user lock-settings storage. `requestRemoteLockInfo()` reads types 0..3, including Knox Guard, and restores their callbacks. Those records survive a system-only reflash. Omitting the service prevents new locks from that donor service/client; it does not clear the stored lock.

For this approved rollout, Pam must use the established **selective data reset preserving `/data/media`** in `PREFLASH.md` section "Data: the wipe must be selective", not TWRP Format/Wipe Data. It resets installed apps, settings, account/PIN configuration, and fingerprint enrollment; the owner must set them up again. Verify current data/encryption state first so retained media remains readable. Do not delete only a credential/lock database. Factory Reset Protection or genuine secure-world enrollment is not reset by this procedure; use the owner's legitimate recovery/sign-in path if encountered.

The no-SIM label comes from the captured Knox Guard view, not a SIM PIN/PUK challenge. Inserting a SIM is not a demonstrated fix for TA state `Error`; cellular tests remain unavailable until the owner supplies a usable SIM.

## Post-boot gates

1. Verify boot completion, stable uptime, normal owner-accessible keyguard/setup, and no new `Set RemoteLock ... KnoxGuard(true)` events. A secure black screenshot is not proof of a blank UI.
2. `service check knoxguard_service` must report no registered donor service; `pm path com.samsung.android.kgclient` must return no APK. Do not fake `Completed` if any KG property is still `Error`.
3. Confirm SDHMS still installed/running, capture the policy warning/fallback and supported GPU frequencies, and check for fresh SystemUI/rescue failures. Do not suppress watchdogs or confuse the three warnings.
4. The owner enters any PIN only on the phone. Repeat touch, Wi-Fi association/5 GHz, owner-approved hotspot with a second client, fingerprint enrollment/unlock, audio, and front/rear preview tests. No photo/video saving under the media boundary.
5. Record SIM limitations, battery/charging response, sensor response, and a settled, unlocked performance sample in `RESULTS.md`. A HAL listing is not a functional pass.

No `/sdcard`, SD card, or `/storage/*` access; no temps; no kernel patch here. Further captures go through god to Pam. Record the resulting image hash and actual observed outcomes, not an assumed successful unlock.
