#!/usr/bin/env python3
"""Replace two pinned APKs in the verified offline system image; never touch a device."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

TARGETS = {
    '/system/priv-app/DressRoom/DressRoom.apk',
    '/system/system_ext/priv-app/SystemUI/SystemUI.apk',
}


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def tool(name):
    found = shutil.which(name)
    if found:
        return found
    fallback = Path('/opt/homebrew/opt/e2fsprogs/sbin') / name
    if fallback.is_file():
        return str(fallback)
    raise RuntimeError('Missing tool: ' + name)


def debug(image, command, write=False):
    args = [tool('debugfs')]
    if write:
        args.append('-w')
    result = subprocess.run(args + ['-R', command, str(image)], capture_output=True, check=True)
    errors = result.stderr.decode(errors='replace')
    if re.search(r'not found|not enough|no space|no such|permission denied|usage:', errors, re.I):
        raise RuntimeError('debugfs failed: ' + errors)
    return result.stdout


def quoted(path):
    return '"' + str(path).replace('\\', '\\\\').replace('"', '\\"') + '"'


def metadata(image, target, scratch):
    stat = debug(image, 'stat ' + target).decode()
    mode = re.search(r'Type:\s+regular\s+Mode:\s+0?(\d+)', stat)
    owner = re.search(r'User:\s+(\d+)\s+Group:\s+(\d+)', stat)
    if not mode or not owner:
        raise RuntimeError('Target is not a regular file: ' + target)
    attrs = debug(image, 'ea_list ' + target).decode()
    names = re.findall(r'^\s+([\w.]+)\s+\(\d+\)', attrs, re.M)
    xattrs = {}
    for name in names:
        dest = scratch / ('attr-' + name)
        dest.unlink(missing_ok=True)
        debug(image, 'ea_get -f ' + quoted(dest) + ' ' + target + ' ' + name)
        xattrs[name] = dest.read_bytes()
    return {'mode': int(mode[1], 8), 'uid': int(owner[1]), 'gid': int(owner[2]), 'xattrs': xattrs}


def build(image, assets, base, fixes, out):
    if fixes['base_sha256'] != base['sha256'] or digest(image) != base['sha256']:
        raise ValueError('Original image hash mismatch')
    if image.stat().st_size != base['size']:
        raise ValueError('Original image size mismatch')
    entries = fixes['replacements']
    if len(entries) != 2 or {e['target'] for e in entries} != TARGETS:
        raise ValueError('Exactly the two reviewed APK targets are required')
    # Validate every input before any filesystem mutation.
    for entry in entries:
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', entry['asset']):
            raise ValueError('Unsafe asset name')
        source = assets / entry['asset']
        if digest(source) != entry['sha256'] or source.stat().st_size != entry['size']:
            raise ValueError('Candidate asset mismatch: ' + entry['asset'])
        if entry['original_sha256'] != base['files'][entry['target']]:
            raise ValueError('Wrong original target pin')
    for target, expected in base['files'].items():
        if hashlib.sha256(debug(image, 'cat ' + target)).hexdigest() != expected:
            raise ValueError('Original component mismatch: ' + target)
    subprocess.run([tool('e2fsck'), '-fn', str(image)], check=True)
    with tempfile.TemporaryDirectory(prefix='oneui-apk-metadata-') as tmp:
        scratch = Path(tmp)
        before = {}
        for entry in entries:
            m = metadata(image, entry['target'], scratch)
            if (m['mode'], m['uid'], m['gid']) != (0o644, 0, 0):
                raise ValueError('Unexpected original permissions: ' + entry['target'])
            label = m['xattrs'].get('security.selinux', b'').rstrip(b'\0')
            if label != b'u:object_r:system_file:s0':
                raise ValueError('Unexpected original SELinux label: ' + entry['target'])
            before[entry['target']] = m
        for entry in entries:
            target = entry['target']
            source = (assets / entry['asset']).resolve()
            m = before[target]
            debug(image, 'rm ' + target, write=True)
            debug(image, 'write ' + quoted(source) + ' ' + target, write=True)
            for field, value in [('mode', '0100644'), ('uid', '0'), ('gid', '0')]:
                debug(image, 'set_inode_field ' + target + ' ' + field + ' ' + value, write=True)
            for name, value in m['xattrs'].items():
                path = scratch / ('restore-' + name)
                path.write_bytes(value)
                debug(image, 'ea_set -f ' + quoted(path) + ' ' + target + ' ' + name, write=True)
            if metadata(image, target, scratch) != m:
                raise RuntimeError('APK metadata/xattrs not preserved: ' + target)
    subprocess.run([tool('e2fsck'), '-fn', str(image)], check=True)
    expected_files = dict(base['files'])
    for entry in entries:
        expected_files[entry['target']] = entry['sha256']
    for target, expected in expected_files.items():
        if hashlib.sha256(debug(image, 'cat ' + target)).hexdigest() != expected:
            raise RuntimeError('Output component mismatch: ' + target)
    if image.stat().st_size != base['size']:
        raise RuntimeError('Image size changed')
    out.mkdir(parents=True, exist_ok=True)
    result = {
        'schema': 1, 'base_sha256': base['sha256'], 'sha256': digest(image),
        'size': image.stat().st_size, 'files': expected_files,
        'included': fixes['included'], 'excluded': fixes['excluded'],
        'pending_acceptance': fixes['pending_acceptance'],
        'source_commit': os.environ.get('GITHUB_SHA', 'local'),
        'run_url': os.environ.get('ONEUI_RUN_URL', 'local'),
        'mode': 'Offline verified-checkpoint plus two pinned APK replacements',
        'apk_metadata': {
            p: {'mode': oct(m['mode']), 'uid': m['uid'], 'gid': m['gid'],
                'xattrs': {n: v.hex() for n, v in m['xattrs'].items()}}
            for p, m in before.items()
        },
        'filesystem_check': 'e2fsck -fn exit 0 before/after',
        'verified_components': len(expected_files),
        'device_flash': False, 'combined_image_boot_tested': False,
        'signature_note': 'Changed APK content invalidates normal APK digest verification; no signature enforcement or permission policy is changed by this build.',
    }
    (out / 'build-receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--base', type=Path, default=Path(__file__).with_name('ci_checkpoint.json'))
    parser.add_argument('--fixes', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    build(args.image, args.assets, json.loads(args.base.read_text()), json.loads(args.fixes.read_text()), args.out)


if __name__ == '__main__':
    main()
