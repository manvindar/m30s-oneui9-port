"""Real ext4 integration checks for the offline APK image overlay."""
import copy
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

from build_ci_prepared import TARGETS, build, debug, digest, metadata, quoted, tool


class PreparedImageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='oneui-image-test-')
        self.root = Path(self.tmp.name)
        self.image = self.root / 'system.img'
        with self.image.open('wb') as stream:
            stream.truncate(32 * 1024 * 1024)
        subprocess.run([tool('mke2fs'), '-q', '-F', '-t', 'ext4', str(self.image)], check=True)
        for directory in ['/system', '/system/priv-app', '/system/priv-app/DressRoom',
                          '/system/system_ext', '/system/system_ext/priv-app',
                          '/system/system_ext/priv-app/SystemUI', '/system/framework']:
            debug(self.image, 'mkdir ' + directory, write=True)
        self.assets = self.root / 'assets'
        self.assets.mkdir()
        self.base = {'size': self.image.stat().st_size, 'files': {}}
        self.fixes = {'replacements': [], 'included': ['prepared APKs'],
                      'excluded': ['unfinished tint'], 'pending_acceptance': ['phone boot']}
        self.label = self.root / 'label'
        self.label.write_bytes(b'u:object_r:system_file:s0\0')
        self.extra = self.root / 'extra'
        self.extra.write_bytes(b'keep-me\0')
        for index, target in enumerate(sorted(TARGETS)):
            original = self.root / ('old-' + str(index))
            original.write_bytes(b'original-apk-' + bytes([index]) * 12345)
            debug(self.image, 'write ' + quoted(original) + ' ' + target, write=True)
            debug(self.image, 'set_inode_field ' + target + ' mode 0100644', write=True)
            debug(self.image, 'ea_set -f ' + quoted(self.label) + ' ' + target + ' security.selinux', write=True)
            debug(self.image, 'ea_set -f ' + quoted(self.extra) + ' ' + target + ' user.review', write=True)
            candidate = self.assets / ('candidate-' + str(index) + '.apk')
            candidate.write_bytes(b'prepared-apk-' + bytes([index + 2]) * 65537)
            self.base['files'][target] = digest(original)
            self.fixes['replacements'].append({'target': target, 'asset': candidate.name,
                'sha256': digest(candidate), 'size': candidate.stat().st_size,
                'original_sha256': digest(original)})
        keep = self.root / 'keep'
        keep.write_bytes(b'protected-framework')
        debug(self.image, 'write ' + quoted(keep) + ' /system/framework/keep.jar', write=True)
        self.base['files']['/system/framework/keep.jar'] = digest(keep)
        self.base['sha256'] = digest(self.image)
        self.fixes['base_sha256'] = self.base['sha256']

    def tearDown(self):
        self.tmp.cleanup()

    def test_real_ext4_replacements_preserve_metadata_xattrs_and_framework(self):
        before = {target: metadata(self.image, target, self.root) for target in TARGETS}
        receipt = build(self.image, self.assets, self.base, self.fixes, self.root / 'out')
        self.assertNotEqual(receipt['sha256'], self.base['sha256'])
        self.assertEqual(receipt['sha256'], digest(self.image))
        self.assertFalse(receipt['combined_image_boot_tested'])
        for target in TARGETS:
            self.assertEqual(metadata(self.image, target, self.root), before[target])
        for target, pin in receipt['files'].items():
            self.assertEqual(hashlib.sha256(debug(self.image, 'cat ' + target)).hexdigest(), pin)

    def test_wrong_candidate_pin_rejected_before_image_mutation(self):
        wrong = copy.deepcopy(self.fixes)
        wrong['replacements'][1]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Candidate asset mismatch'):
            build(self.image, self.assets, self.base, wrong, self.root / 'out')
        self.assertEqual(digest(self.image), self.base['sha256'])
        self.assertFalse((self.root / 'out').exists())

    def test_unexpected_original_label_rejected_before_replacements(self):
        target = sorted(TARGETS)[0]
        self.label.write_bytes(b'u:object_r:unexpected:s0\0')
        debug(self.image, 'ea_set -f ' + quoted(self.label) + ' ' + target + ' security.selinux', write=True)
        self.base['sha256'] = digest(self.image)
        self.fixes['base_sha256'] = self.base['sha256']
        with self.assertRaisesRegex(ValueError, 'Unexpected original SELinux label'):
            build(self.image, self.assets, self.base, self.fixes, self.root / 'out')
        self.assertEqual(digest(self.image), self.base['sha256'])


if __name__ == '__main__':
    unittest.main()
