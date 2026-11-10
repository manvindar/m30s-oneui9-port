"""Real-donor tests. Set ONEUI_DRESSROOM_APK to the original private APK."""
import hashlib
import importlib
import io
import os
from pathlib import Path
import struct
import unittest
import zipfile

APK = os.environ.get('ONEUI_DRESSROOM_APK')
CODE = 5052864


def evaluate_gate(dex, present):
    # Execute this pinned capability method's actual DEX instruction subset.
    from patch_systemui_face import DexReader
    reader = DexReader(dex)
    size = struct.unpack_from('<I', dex, CODE + 12)[0]
    words = struct.unpack_from('<' + str(size) + 'H', dex, CODE + 16)
    registers = [None]; result = None; pc = 0
    for _ in range(50):
        word = words[pc]; op = word & 255
        if op == 0x1a:
            registers[word >> 8] = reader.string(words[pc + 1]); pc += 2
        elif op == 0x71:
            if reader.method_descriptor(words[pc + 1]) != 'Lcom/arcsoft/libobjectcapture/ArcObjectCaptureUtil;.fileIsExist(Ljava/lang/String;)Z':
                raise AssertionError('unexpected gate call')
            result = registers[0] in present; pc += 3
        elif op == 0x0a:
            registers[word >> 8] = result; pc += 1
        elif op == 0x38:
            jump = struct.unpack('<h', struct.pack('<H', words[pc + 1]))[0]
            pc += jump if not registers[word >> 8] else 2
        elif op == 0x12:
            registers[(word >> 8) & 15] = word >> 12; pc += 1
        elif op == 0x0f:
            return bool(registers[word >> 8])
        else:
            raise AssertionError('unexpected opcode')
    raise AssertionError('gate did not return')


@unittest.skipUnless(APK, 'requires original donor ONEUI_DRESSROOM_APK')
class ActualDonor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = Path(APK).read_bytes()
        with zipfile.ZipFile(io.BytesIO(cls.raw)) as z:
            cls.dex = z.read('classes.dex')
        cls.paths = {'/system/lib64/libobjectcapture_jni.arcsoft.so', '/system/lib64/libobjectcapture.arcsoft.so'}

    def test_both_libraries_present_use_ordinary_image_branch(self):
        # Before implementation, deliberately execute the unchanged donor baseline.
        try:
            patcher = importlib.import_module('patch_wallpaper_object')
        except ModuleNotFoundError as error:
            if error.name != 'patch_wallpaper_object': raise
            candidate = self.dex
        else:
            candidate, _ = patcher.patch_dex(self.dex)
        self.assertFalse(evaluate_gate(candidate, self.paths))

    def test_original_true_and_all_compatibility_presence_cases_false(self):
        from patch_wallpaper_object import patch_dex
        self.assertTrue(evaluate_gate(self.dex, self.paths))
        patched, _ = patch_dex(self.dex)
        for present in [set(), *[{p} for p in self.paths], self.paths]:
            with self.subTest(present=present): self.assertFalse(evaluate_gate(patched, present))

    def test_only_capability_constant_and_dex_integrity_header_change(self):
        from patch_wallpaper_object import patch_dex
        patched, _ = patch_dex(self.dex)
        changed = {i for i, (a, b) in enumerate(zip(self.dex, patched)) if a != b}
        self.assertEqual(len(patched), len(self.dex))
        self.assertIn(CODE + 16 + 2 * 16 + 1, changed)
        self.assertFalse(changed - set(range(8, 32)) - {CODE + 16 + 2 * 16 + 1})

    def test_wrong_and_already_patched_inputs_rejected(self):
        from patch_wallpaper_object import patch_apk, patch_dex
        patched, _ = patch_dex(self.dex)
        with self.assertRaises(ValueError): patch_dex(patched)
        with self.assertRaises(ValueError): patch_apk(self.raw[:-1] + bytes([self.raw[-1] ^ 1]))
        candidate, _ = patch_apk(self.raw)
        with self.assertRaises(ValueError): patch_apk(candidate)

    def test_replacement_local_header_matches_central_required_version(self):
        from patch_wallpaper_object import patch_apk
        candidate, _ = patch_apk(self.raw)
        with zipfile.ZipFile(io.BytesIO(candidate)) as z:
            info = z.getinfo('classes.dex')
        local_version = struct.unpack_from('<H', candidate, info.header_offset + 4)[0]
        self.assertEqual(local_version, info.extract_version)

    def test_unrelated_zip_members_offsets_and_signing_block_retained(self):
        from patch_wallpaper_object import patch_apk
        from patch_camera_lens import verify_splice
        candidate, receipt = patch_apk(self.raw)
        with zipfile.ZipFile(io.BytesIO(candidate)) as z:
            replacement = z.read('classes.dex')
        verify_splice(self.raw, candidate, {'classes.dex': replacement})
        self.assertEqual(receipt['output_sha256'], hashlib.sha256(candidate).hexdigest())


if __name__ == '__main__': unittest.main()
