"""Real-donor opacity, APK preservation and rejection tests."""
import hashlib
import io
import os
from pathlib import Path
import struct
import unittest
import zipfile
import zlib

from patch_systemui_face import DexReader, apk_directory
from patch_systemui_opaque import method_codes, patch_opaque_apk, patch_opacity_dex


class OpaqueSystemUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(os.environ.get('ONEUI_NULLGUARD_APK',
            'fw-oneui9/work/systemui-nullguard-20261109/SystemUI.face-nullguard.apk'))
        if not source.exists():
            raise unittest.SkipTest('supply ONEUI_NULLGUARD_APK for real-donor tests')
        cls.original = source.read_bytes()
        cls.patched, cls.receipt = patch_opaque_apk(cls.original)

    def test_only_settings_dex_changes_face_guard_and_resources_retained(self):
        with zipfile.ZipFile(io.BytesIO(self.original)) as before, zipfile.ZipFile(io.BytesIO(self.patched)) as after:
            self.assertEqual(before.namelist(), after.namelist())
            changed = [n for n in before.namelist() if before.read(n) != after.read(n)]
            self.assertEqual(changed, ['classes4.dex'])
            self.assertEqual(before.read('classes.dex'), after.read('classes.dex'))
            self.assertIsNone(after.testzip())

    def test_original_layout_and_certificate_metadata_retained(self):
        self.assertEqual(len(self.original), len(self.patched))
        self.assertEqual(apk_directory(self.original)[1:], apk_directory(self.patched)[1:])

    def test_instruction_change_stays_inside_one_ui_accessor(self):
        with zipfile.ZipFile(io.BytesIO(self.original)) as a, zipfile.ZipFile(io.BytesIO(self.patched)) as b:
            before, after = a.read('classes4.dex'), b.read('classes4.dex')
        code, = method_codes(DexReader(after))
        self.assertEqual(struct.unpack_from('<18H', after, code + 16), (0x1012, 0x000f) + (0,) * 16)
        self.assertEqual(before[32:code + 16], after[32:code + 16])
        self.assertEqual(before[code + 52:], after[code + 52:])
        self.assertEqual(before[:8], after[:8])

    def test_wrong_apk_and_duplicate_application_rejected(self):
        with self.assertRaisesRegex(ValueError, 'validated face-nullguard'):
            patch_opaque_apk(self.original + b'x')
        with self.assertRaisesRegex(ValueError, 'validated face-nullguard'):
            patch_opaque_apk(self.patched)

    def test_changed_instruction_shape_rejected_after_valid_checksums(self):
        with zipfile.ZipFile(io.BytesIO(self.original)) as archive:
            raw = bytearray(archive.read('classes4.dex'))
        code, = method_codes(DexReader(raw))
        struct.pack_into('<H', raw, code + 16, 0)
        raw[12:32] = hashlib.sha1(raw[32:]).digest()
        struct.pack_into('<I', raw, 8, zlib.adler32(raw[12:]) & 0xffffffff)
        with self.assertRaisesRegex(ValueError, 'instructions changed'):
            patch_opacity_dex(bytes(raw))

    def test_already_patched_dex_rejected(self):
        with zipfile.ZipFile(io.BytesIO(self.patched)) as archive:
            raw = archive.read('classes4.dex')
        with self.assertRaisesRegex(ValueError, 'instructions changed'):
            patch_opacity_dex(raw)


if __name__ == '__main__':
    unittest.main()
