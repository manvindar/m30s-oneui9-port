# SystemUI face-null compatibility candidate

## Current candidate: 2026-11-09

`fw-oneui9/work/out/system-oneui9-systemui-nullguard.img`

- Size: 5,033,164,800 bytes (4800 MiB).
- SHA-256: `60ea39a7be2af5fa53a96f5897a86d49f654f85a0d162237144df20af4a54038`.
- **FLASHED AND READ-BACK VERIFIED:** all 19 windows matched before reboot; boot completed and SystemUI/system_server stayed stable over five minutes. Physical PIN/fingerprint tests remain pending. Detailed runtime result: `RESULTS.md`.
- Based on the verified no-Knox-Guard baseline (`fb34cc9181cabfc5c409e3cd1af359af83a452da260744a4761d3e70e3a49a5c`) using an Apple File System clone. This avoids repeating unrelated patches/APEX signing and preserves the 10 GiB free-space floor.

Only `KeyguardUpdateMonitor.isFaceClass3()Z` in donor SystemUI changes: a missing face manager returns false. Existing non-null behavior remains equivalent. Only SystemUI's stale `odex` and `vdex` files are removed. APK mode 0644, owner/group 0/0 and SELinux label are preserved.

The original framework SHA-256 remains `ec86c199acacd252ae945acb1c28fdca8612bbd44cbca7f9f4792f212d8a21ee`. Services, SamsungDeviceHealthManagerService, fingerprint shim and runtime APEX bytes match the known bootable baseline. Framework boot preoptimization remains intact. Face hardware remains unavailable. PIN, account handling, camera privacy and recovery safeguards are unchanged.

The modified APK fails ordinary full-signature verification as expected; the original donor passed before mutation. Its original certificate metadata and signing block are retained solely for the existing trusted-system-directory scan. Do not sideload it or modify verification policy. Runtime compatibility still requires a phone test.

## Host evidence

Private preparation/receipt directory: `fw-oneui9/work/systemui-nullguard-20261109/`.

- `build_candidate.py`: bounded, no-device preparation from the exact baseline; refuses output overwrite and requires an APFS clone.
- `receipt.json`: image/APK/protected-file hashes and retained attributes.
- `window-sha256.json`: all 19 host verification-window hashes, freshly regenerated before handoff.
- `debugfs.commands`, `debugfs.log`, `e2fsck.log`: exact filesystem changes and clean read-only check (exit 0).
- `isFaceClass3.patched.dexdump.txt`: Android SDK disassembly confirms the null branch reaches the false return.

Validation commands:

```sh
python3 -I tools/oneui/test_patch_systemui_face.py --donor-apk fw-oneui9/work/systemui-nullguard-20261109/SystemUI.orig.apk -v
python3 -I tools/oneui/test_omit_knox_guard.py --donor-services fw-oneui9/work/ref/bin/services.jar -v
git diff --check
```

All 14 SystemUI tests and 11 Knox Guard tests pass with private donor inputs and no skips. The build option `--systemui-face-nullguard` remains default-off for a full rebuild from the original donor base. The prepared candidate instead applies exactly that option's SystemUI changes to the verified no-KG baseline.

## Flash gate and authorized operator

The owner explicitly requested the latest fixes flashed. The earlier restricted ADB attempt was denied; the human restored unrestricted access and god released the hold in `2026-11-09T18-07-41-314Z-609a11`. Pam completed the verified system-only rollout. The following commands remain the reproducible operator packet; do not perform a duplicate flash merely because this packet exists. See the recorded receipt first.

In an authorized device session, run the following in **Bash** from `/Users/manvindar.singh/Aistuff/m30s-pixel-port`. The historical serial must match a freshly identified connected M30s; never auto-select an arbitrary device. Report the package ready before running these commands. Each failed gate stops the rollout.

```bash
set -euo pipefail
cd /Users/manvindar.singh/Aistuff/m30s-pixel-port

task_adb=/Users/manvindar.singh/Library/Android/sdk/platform-tools/adb
task_serial=RZ8M9187SXD
task_image="$PWD/fw-oneui9/work/out/system-oneui9-systemui-nullguard.img"
task_sha=60ea39a7be2af5fa53a96f5897a86d49f654f85a0d162237144df20af4a54038

# Inspect fresh enumeration and positively identify this serial as the M30s.
"$task_adb" devices -l

task_verify_host() {
    python3 -I - "$task_image" "$task_sha" <<'PYHOST'
import hashlib, pathlib, sys
image = pathlib.Path(sys.argv[1])
assert image.stat().st_size == 5033164800, 'wrong image size'
with image.open('rb') as stream:
    assert hashlib.file_digest(stream, 'sha256').hexdigest() == sys.argv[2], 'wrong image hash'
print('Host image hash/size verified')
PYHOST
}

task_enter_recovery() {
    task_state="$("$task_adb" -s "$task_serial" get-state | tr -d '\r')"
    case "$task_state" in
        device)
            test "$("$task_adb" -s "$task_serial" shell getprop ro.product.vendor.model | tr -d '\r')" = SM-M307F
            "$task_adb" -s "$task_serial" reboot recovery
            "$task_adb" -s "$task_serial" wait-for-device
            ;;
        recovery) ;;
        *) printf 'Unexpected ADB state: %s\n' "$task_state" >&2; return 1 ;;
    esac
    test "$("$task_adb" -s "$task_serial" get-serialno | tr -d '\r')" = "$task_serial"
    task_twrp="$("$task_adb" -s "$task_serial" shell getprop ro.twrp.version | tr -d '\r')"
    test -n "$task_twrp"
    test "$("$task_adb" -s "$task_serial" shell readlink -f /dev/block/by-name/system | tr -d '\r')" = /dev/block/sda25
    test "$("$task_adb" -s "$task_serial" shell blockdev --getsize64 /dev/block/by-name/system | tr -d '\r')" = 5033164800
    "$task_adb" -s "$task_serial" shell 'cat /proc/mounts'
    # Refuse a mounted system block device, including aliases and bind mounts.
    "$task_adb" -s "$task_serial" shell 'for source in $(awk "{print \$1}" /proc/mounts); do if [ "$(readlink -f "$source")" = /dev/block/sda25 ]; then echo "STOP: system is mounted" >&2; exit 1; fi; done'
    printf 'Confirmed serial %s, TWRP %s, unmounted 4800 MiB system partition\n' "$task_serial" "$task_twrp"
}

task_write_verify_system() {
    # Stream directly; no staging on the phone and no other partition writes.
    "$task_adb" -s "$task_serial" shell -T 'dd of=/dev/block/by-name/system bs=1048576' < "$task_image"
    "$task_adb" -s "$task_serial" shell sync
    python3 -I - "$task_adb" "$task_serial" "$task_image" <<'PYWINDOWS'
import hashlib, re, subprocess, sys
adb, serial, image = sys.argv[1:]
with open(image, 'rb') as stream:
    for window in range(19):
        mib = 256 if window < 18 else 192
        data = stream.read(mib * 1048576)
        assert len(data) == mib * 1048576, 'host window truncated'
        expected = hashlib.sha256(data).hexdigest()
        command = f'dd if=/dev/block/by-name/system bs=1048576 skip={window * 256} count={mib} 2>/dev/null | sha256sum'
        result = subprocess.run([adb, '-s', serial, 'shell', command], check=True, capture_output=True, text=True)
        fields = result.stdout.split()
        assert fields and re.fullmatch('[0-9a-f]{64}', fields[0]), f'invalid window {window} output'
        assert fields[0] == expected, f'window {window} mismatch; stay in recovery'
        print(f'Window {window:02d}: {mib} MiB verified', flush=True)
    assert not stream.read(1), 'unexpected image tail'
print('All 19 windows verified')
PYWINDOWS
}

task_verify_host
task_enter_recovery
# If the mounted-system gate fails, remain in recovery. Unmount only the
# system mount listed above (for example /system_root), then rerun preflight.
# Do not unmount, browse, erase or format user storage.
task_write_verify_system
"$task_adb" -s "$task_serial" reboot
```

If the phone enumerates before TWRP is ready, wait until recovery is ready and rerun `task_enter_recovery`; do not skip the TWRP gate. If system is mounted at `/system_root`, the exact system-only unmount is `"$task_adb" -s "$task_serial" shell 'umount /system_root'`. Use that only when the mount listing confirms that path belongs to system. No data reset, package-cache deletion, credential changes or other partition flash is part of this candidate.

## Exact system-only rollback

If candidate boot or SystemUI validation fails, record the failure and enter TWRP. Retain the functions/variables from the Bash block above. Set the known bootable no-KG image, then run the same complete gates and read-back verification:

```bash
task_image="$PWD/fw-oneui9/work/out/system-oneui9-no-kg.img"
task_sha=fb34cc9181cabfc5c409e3cd1af359af83a452da260744a4761d3e70e3a49a5c
task_verify_host
task_enter_recovery
task_write_verify_system
"$task_adb" -s "$task_serial" reboot
```

If Android cannot accept `reboot recovery`, the owner must bring up TWRP with the established hardware-key procedure. Resume only after serial, TWRP and partition gates pass. Do not convert a failed connection into an erasure or a different partition flash.

No `/sdcard`, SD card, `/storage/*` or `/data/media` access. Preserve the no-KG rollback, original donor base and Pixel rollback. If boot fails, use the known bootable no-KG **system-only** rollback without another reset; record the failure.

## Runtime gates

After reconnecting to Android, use the same confirmed serial. Allow up to ten minutes for normal code rebuilding; failure to reach boot completion stops the runtime pass.

```bash
"$task_adb" -s "$task_serial" wait-for-device
"$task_adb" -s "$task_serial" shell 'getprop sys.boot_completed; uptime; pidof system_server; pidof com.android.systemui'
"$task_adb" -s "$task_serial" shell 'sha256sum /system/framework/framework.jar /system/system_ext/priv-app/SystemUI/SystemUI.apk /system/etc/m30s-fphal.jar'
"$task_adb" -s "$task_serial" shell 'service check knoxguard_service; pm path com.samsung.android.kgclient; pm path com.sec.android.sdhms'
"$task_adb" -s "$task_serial" shell 'dumpsys fingerprint'
"$task_adb" -s "$task_serial" shell 'getprop debug.sysui.safemode; getprop persist.sys.enable_isrb; getprop persist.sys.rescue_level'
"$task_adb" -s "$task_serial" shell 'logcat -b crash -d -t 200'
# Observe process IDs and uptime every 30 seconds for at least five minutes.
for task_sample in {0..10}; do
    "$task_adb" -s "$task_serial" shell 'getprop sys.boot_completed; uptime; pidof system_server; pidof com.android.systemui'
    if test "$task_sample" -lt 10; then sleep 30; fi
done
"$task_adb" -s "$task_serial" shell 'logcat -b crash -d -t 200'
```

Require boot completion 1, stable SystemUI/system_server process IDs and no new face-null/SystemUI fatal exception during the observation window. APK/framework/shim hashes must match `receipt.json`; KG service/client must be absent and SDHMS/fingerprint retained. Keyguard usability, owner-entered PIN and physical fingerprint enrollment/unlock require the owner; service enumeration alone is not a functional pass.

Observe recovery and SystemUI safe-mode state without disabling watchdogs or clearing application data. Retest sustained foreground Samsung Camera preview only; no saved photos/videos or privacy-policy changes. Identity restoration and the thermal-policy warning are separate work, not included in this candidate. Report actual outcomes in `RESULTS.md`.

## Withdrawn factory-patch history

`system-oneui9-no-face.img` (SHA-256 `15bd055d5f3fd3b6e6470aca29996089d94c98c24901efe211666d42ee5ae61b`) failed boot in SecureLockDeviceService and still crashed SystemUI. The builder no longer accepts `--disable-donor-face`. Do not flash that image or apply its old packets.

`18_rollback_receipt.txt` confirms the later no-KG system-only rollback reached `boot_completed=1` with the original framework restored and no further reset. SystemUI's original face-null crash persisted, which is the reason for this narrower candidate.

The performed rollout required restoring two exact candidate metadata blocks after recovery transiently mounted system and read build.prop. No donor content was changed for that correction; all final 19 raw windows matched. Never waive a mismatch: identify every differing byte and retain the failed result before a bounded correction. Detailed evidence is in `flash-receipt.json`; current validated image can serve as the SystemUI-fix rollback for later app/camera work.
