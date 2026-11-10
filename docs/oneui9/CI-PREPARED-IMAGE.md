# One UI 9 prepared fixes experimental image

This GitHub Actions build starts with verified system checkpoint `2c8bd3d` and
replaces two APKs with exact reviewed artifacts. It includes all baseline boot,
fingerprint, face null guard, camera XML, bounded video fread, Bluetooth and
Samsung app preload fixes, plus:

- DressRoom ordinary-image capability candidate `947641ce`: host checks passed;
  the permanent APK still needs phone/save/reboot validation.
- SystemUI capture/stock-transparency/0.95-alpha candidate `d2e1ef7e`: the scoped
  trial passed real capture, stock filter return and background application.
  The drawer still looked predominantly beige and did not meet the requested
  translucency/legibility. Gesture smoothness is unverified.

This combined image has not been flashed or boot-tested. Changed APK content
fails ordinary APK digest verification; this build does not change signature
enforcement, permissions or security policy. The existing verified image and
rollback files remain available.

The unassembled lighter-tint proposal, optional unverified lens patch and global
JNI/framework/native changes are excluded. User-data apps, Home arrangement,
wallpapers, accounts and location are not copied into this image. Final video,
common/bouncer appearance and persistence checks remain open.

Actions verifies the original full image, checks both input APK hashes, preserves
their original owner/mode/extended attributes including SELinux labels, runs
filesystem checks and verifies all 41 pinned components after replacement.
It also verifies the compressed image roundtrip. The release contains the system
partition only, build/base receipts, the exact source and checksums.

Download every image part and `SHA256SUMS` from the same release:

```sh
sha256sum -c SHA256SUMS
cat system-oneui9.img.zst.part-* | zstd -d -c > system-oneui9.img
python3 - <<'PY'
import hashlib, json
from pathlib import Path
p = Path('system-oneui9.img')
with p.open('rb') as f:
    actual = hashlib.file_digest(f, 'sha256').hexdigest()
receipt = json.load(open('build-receipt.json'))
assert p.stat().st_size == receipt['size'] and actual == receipt['sha256']
print(actual)
PY
```

Keep the verified boot/vendor and rollback images. This release performs no
device operation; flashing requires separate owner authorization and the
existing recovery/identity/all-19-readback procedure in FACE-REFLASH.md.
