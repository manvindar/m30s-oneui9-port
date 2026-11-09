#!/usr/bin/env python3
"""Stage original Samsung libraries for Bluetooth's Android 11 VaultKeeper HAL.

No binary instructions, secure-storage calls or permission checks are patched.
The directory replaces only the Bluetooth APEX's lib64 view before zygote starts.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

APEX_SHA256 = '693e3a3d655b8fdc364fca9bf0051611de516ce933f01845b2858a02d5f9b3bb'
FILES = {
    'libbluetooth_jni.so': 'e205ac71b9c6cd347ddf094945b0e060fa3972b689811b52738542ae8eaccce4',
    'libvkmanager.so': 'bfe3bbd2389aba2cfc4f543ab139e8533d8ac704a1e3dc60b3b32f4043c09452',
    'vendor.samsung.hardware.security.vaultkeeper@2.0.so':
        'fc4fd697b6388d379bd5ea242c4c65ab4bc27f6a43a7ff900b91d7e92a39341c',
}
LINKS = {name: '/system/lib64/' + name for name in (
    'libScalable_Encoder.so', 'libbase.so', 'libbt-iopdb.so', 'libbt-iopdb_mod.so',
    'libc++.so', 'libcrypto.so', 'libcutils.so', 'libutils.so',
    'vendor.samsung.hardware.security.vaultkeeper-V1-ndk.so', 'libhidlbase.so')}
ROOT = '/system/etc/bluetooth/legacy-lib64'
INIT = """# M30s: existing foreground cgroup needs a bounded real-time budget.
# Root budget, scheduling checks and process capabilities remain unchanged.
on post-fs-data
    write /dev/cpuctl/foreground/cpu.rt_runtime_us 50000
    # Before zygote copies its mount namespace; global libvkmanager is untouched.
    mount none /system/etc/bluetooth/legacy-lib64 /apex/com.android.bt/lib64 bind
"""


def validate(directory):
    directory = Path(directory)
    receipt = json.loads((directory / 'receipt.json').read_text())
    if receipt.get('status') != 'HOST_VALIDATED_RUNTIME_REQUIRED':
        raise ValueError('Bluetooth stage has no host-validation receipt')
    lib = directory / 'lib64'
    if {p.name for p in lib.iterdir()} != set(FILES) | set(LINKS):
        raise ValueError('Bluetooth directory inventory differs from the validated profile')
    for name, expected in FILES.items():
        p = lib / name
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            raise ValueError('Bluetooth library is not the pinned original: ' + name)
    for name, target in LINKS.items():
        p = lib / name
        if not p.is_symlink() or os.readlink(p) != target:
            raise ValueError('Bluetooth library link differs: ' + name)
    if (directory / '00_bluetooth_legacy.rc').read_text() != INIT:
        raise ValueError('Bluetooth init actions differ from the validated profile')
    if receipt.get('files') != FILES or receipt.get('links') != LINKS:
        raise ValueError('Bluetooth receipt inventory differs')
    return receipt


def stage(jni, manager, vaultkeeper, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(str(output))
    sources = [Path(p) for p in (jni, manager, vaultkeeper)]
    contents = [p.read_bytes() for p in sources]
    for name, data in zip(FILES, contents):
        if hashlib.sha256(data).hexdigest() != FILES[name]:
            raise ValueError('Bluetooth input is not the pinned original: ' + name)
    lib = output / 'lib64'
    lib.mkdir(parents=True)
    for name, data in zip(FILES, contents):
        (lib / name).write_bytes(data)
        (lib / name).chmod(0o644)
    for name, target in LINKS.items():
        (lib / name).symlink_to(target)
    (output / '00_bluetooth_legacy.rc').write_text(INIT)
    receipt = {'status': 'HOST_VALIDATED_RUNTIME_REQUIRED', 'files': FILES,
        'links': LINKS, 'destination': ROOT,
        'sources': {name: str(p.resolve()) for name, p in zip(FILES, sources)},
        'stock_firmware': 'M307FXXS4CWC2', 'donor_firmware': 'A266BXXUCDZJ6',
        'scope': 'Bluetooth APEX lib64 view only; original JNI and global library retained',
        'foreground_rt_runtime_us': 50000, 'runtime': 'must be checked after restart'}
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    validate(output)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jni', required=True)
    parser.add_argument('--manager', required=True)
    parser.add_argument('--vaultkeeper', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(stage(args.jni, args.manager, args.vaultkeeper, args.out), indent=2))
