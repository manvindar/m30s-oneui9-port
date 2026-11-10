#!/usr/bin/env python3
"""Verify the immutable One UI checkpoint without mounting or changing it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--manifest', type=Path, default=Path(__file__).with_name('ci_checkpoint.json'))
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    if args.image.stat().st_size != manifest['size'] or digest(args.image) != manifest['sha256']:
        raise SystemExit('Checkpoint size/hash mismatch')
    subprocess.run(['e2fsck', '-fn', str(args.image)], check=True)
    checked = {}
    for path, expected in manifest['files'].items():
        result = subprocess.run(['debugfs', '-R', 'cat ' + path, str(args.image)], capture_output=True, check=True)
        actual = hashlib.sha256(result.stdout).hexdigest()
        if actual != expected:
            raise SystemExit('Component mismatch: ' + path)
        checked[path] = actual
    # Read-only verification must preserve the exact artifact bytes.
    if digest(args.image) != manifest['sha256']:
        raise SystemExit('Image changed during verification')
    args.receipt.write_text(json.dumps({
        'image_sha256': manifest['sha256'], 'size': manifest['size'],
        'source_commit': os.environ.get('GITHUB_SHA', 'local'),
        'run_url': os.environ.get('ONEUI_RUN_URL', 'local'),
        'input_release': manifest['input_release'], 'verified_files': checked,
        'filesystem_check': 'e2fsck -fn exit 0',
        'mode': manifest['build_mode'], 'included': manifest['included'],
        'excluded': manifest['excluded'], 'device_flash': False,
        'runtime_evidence': 'Historical verified checkpoint; CI performs host checks only'
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
