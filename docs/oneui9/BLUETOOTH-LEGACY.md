# Bluetooth startup: original Samsung VaultKeeper compatibility

The native startup trial reaches **ON** without changing Bluetooth code or the
global security service. The system image passed all 19 readback windows before restart;
post-restart startup and scan checks pass. Pairing and audio remain untested.

## Two observed failures

1. `bt_main_thread` aborts when requesting `SCHED_FIFO` priority 1. UID 1002
   already has `CAP_SYS_NICE`; this kernel enables `CONFIG_RT_GROUP_SCHED`, and
   its foreground CPU group has zero real-time budget. Giving only that group
   50,000 microseconds per period clears the abort. The root remains at 950,000
   microseconds per 1,000,000-microsecond period. No capability or scheduling
   check is removed.
2. The adapter then times out in `BLE_TURNING_ON`. A live native stack shows
   `btif_storage_get_ble_local_key` → `VaultKeeperManager::read` →
   `AServiceManager_getService`, waiting for absent
   `vendor.samsung.hardware.security.vaultkeeper.ISehVaultKeeper/default`.
   The real M30s VaultKeeper daemon and its Hardware Interface Definition
   Language (HIDL) 2.0 service are running. The donor client expects the newer
   Android Interface Definition Language (AIDL) service.

The original M30s system library supports all four VaultKeeper functions imported
by this Bluetooth binary. Its actual reads, writes, return-value checks and
vendor service remain intact. This repair does not fabricate a service, replace
key storage, dump keys, or alter account, lock-screen or installation policy.

## Scoped library stage

`bluetooth_legacy.py` produces a validated `lib64` directory containing the
unchanged donor Bluetooth JNI library, original M30s `libvkmanager.so`, and its
original HIDL client library. It retains every other original Bluetooth library
link and adds a link to the existing `libhidlbase.so`.

| Input | SHA-256 |
| --- | --- |
| Donor Bluetooth APEX | `693e3a3d655b8fdc364fca9bf0051611de516ce933f01845b2858a02d5f9b3bb` |
| Unchanged `libbluetooth_jni.so` | `e205ac71b9c6cd347ddf094945b0e060fa3972b689811b52738542ae8eaccce4` |
| M30s `libvkmanager.so` | `bfe3bbd2389aba2cfc4f543ab139e8533d8ac704a1e3dc60b3b32f4043c09452` |
| M30s HIDL 2.0 client | `fc4fd697b6388d379bd5ea242c4c65ab4bc27f6a43a7ff900b91d7e92a39341c` |

Stock provenance: `M307FXXS4CWC2` system partition from the owner's existing
Samsung firmware archive. Only the two libraries were extracted; the created
scratch raw image was removed. Firmware, libraries, images and private device
captures are not committed.

```sh
python3 tools/oneui/bluetooth_legacy.py \
  --jni "$BT_INPUT/libbluetooth_jni.so" \
  --manager "$BT_INPUT/stock-libvkmanager.so" \
  --vaultkeeper "$BT_INPUT/stock-vendor.samsung.hardware.security.vaultkeeper@2.0.so" \
  --out "$BT_STAGE"
BLUETOOTH_LEGACY_INPUT="$BT_INPUT" python3 tools/oneui/test_bluetooth_legacy.py
```

Supply `--bluetooth-legacy-dir "$BT_STAGE"` to the normal source builder. The
option is off by default and rejects a different original APEX, JNI, stock
library or stage inventory. It installs the directory under
`/system/etc/bluetooth/legacy-lib64`, with original bytes, root ownership,
0644 library modes and system-library labels. Its `post-fs-data` action sets the
bounded group budget and bind-mounts that directory over Bluetooth's own `lib64`
view before `zygote-start`. The signed APEX archive and
`/system/lib64/libvkmanager.so` are unchanged.

Five host tests pass using the actual inputs: native import resolution to the
HIDL client, exact original bytes, rejection of altered firmware, preservation
of links and refusal to overwrite an existing stage.

## Runtime trial and namespace finding

A first root-namespace bind did not reach apps: init and zygote use different
mount namespaces. That ineffective trial is retained. After binding only the
Bluetooth directory in zygote's namespace and letting Bluetooth restart, its
maps show the original M30s libraries. The adapter reaches ON in about ten
seconds and remains ON through all following trial samples. Core process IDs
remain unchanged. The permanent init action must run before zygote copies its
namespace; a live root bind alone is not acceptance.

Private evidence is under
`fw-oneui9/work/experience-video-20261109/bluetooth-current/`, including the
original blocked stack, service inventory, both trial receipts and actual maps.
The screen-off screenshot is excluded from visual acceptance.

## Prepared image and operator packet

Candidate: `fw-oneui9/work/out/system-oneui9-bluetooth.img`,
5,033,164,800 bytes, SHA-256
`9643cdf725297ce4b88e5ba200afd631847b3f555526e0b60fd63f3ade741201`.
It is a clone of the verified experience/video image `fb6227c4...`. The filesystem
check exits 0; 100,298,752 bytes remain free. All 31 unique protected, restored,
modified, wallpaper-dependency and new Bluetooth file hashes pass host checks.
The candidate, previous image and older bootable rollback remain intact.

Use [FACE-REFLASH.md](FACE-REFLASH.md)'s exact host, identity, TWRP, unmounted
system, system-only stream and **all 19 readback** gates. Substitute:

```sh
task_image="$PWD/fw-oneui9/work/out/system-oneui9-bluetooth.img"
task_sha=9643cdf725297ce4b88e5ba200afd631847b3f555526e0b60fd63f3ade741201
task_verify_host
task_enter_recovery
task_write_verify_system
"$task_adb" -s "$task_serial" reboot
```

Use non-PTY `adb shell -T` for the stream; `exec-in` previously hid a remote
failure. Retain every failed comparison. No reboot is permitted before all 19
windows match. If boot fails, apply the same packet to the previous verified
experience/video image, SHA-256
`fb6227c4fffe6031c914c3138fbd89471941a12493bef9d59e85917d5c51714a`.
Never use the withdrawn no-face image or reset user storage.

After restart, require boot completion, at least five minutes of stable
system_server/SystemUI/Bluetooth process IDs and ON state, all 31 file hashes,
the actual Bluetooth process's library maps and real-time budget, original
global VaultKeeper hash, fingerprint provider and retained thermal service.
Record scan separately from ON; pairing, reconnect and headset audio require
actual devices and remain unverified until measured.

## Flash checkpoint

The single non-PTY system-only stream completed at 21:39:11 UTC with exit 0.
All 19 raw hash windows matched the unchanged candidate at 21:40:21 UTC before
normal reboot. Serial, original vendor model, TWRP, resolved partition, size and
unmounted state passed. No corrective rewrite, reset, cache deletion or other
partition write was performed. Boot and Bluetooth stability are being checked;
this readback milestone alone is not a functional Bluetooth pass.

## Measured restart and scan result

The persistent image passed all 19 raw readback windows before reboot. Eleven
samples over 300.360 seconds retained system_server 5435, SystemUI 6094 and
Bluetooth 6171, with boot completed and the adapter ON in every sample. All
31 unique file hashes match; app maps contain the original M30s VaultKeeper
client. The global donor client remains unchanged, the foreground budget is
50,000µs, root budget is 950,000µs and period is 1,000,000µs. Fingerprint reports
zero HAL deaths; SDHMS remains running. Bluetooth reports zero crashes since boot.

A later Settings screenshot renders ON and three available devices. The matched
manager dump reports discovery active. A fresh check at eleven minutes still
shows the same core and Bluetooth process IDs and adapter ON. No device was
paired or connected; pairing, reconnect and audio remain untested. Private
evidence: `bluetooth-20261109/{runtime-receipt,runtime-assessment,ui-check-receipt}.json`,
`bluetooth-settings.png` and `settings-manager.log`.
