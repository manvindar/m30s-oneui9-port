"""Host checks against the actual Samsung Bluetooth and M30s libraries."""
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
INPUT = Path(os.environ.get('BLUETOOTH_LEGACY_INPUT', HERE.parents[1] /
    'fw-oneui9/work/experience-video-20261109/bluetooth-current'))
READELF = os.environ.get('LLVM_READELF', str(Path.home() /
    'Library/Android/sdk/ndk/26.1.10909125/toolchains/llvm/prebuilt/darwin-x86_64/bin/llvm-readelf'))


class LegacyBluetooth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('bluetooth_legacy', HERE / 'bluetooth_legacy.py')
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)
        cls.inputs = [INPUT / x for x in ('libbluetooth_jni.so', 'stock-libvkmanager.so',
            'stock-vendor.samsung.hardware.security.vaultkeeper@2.0.so')]
        for p in cls.inputs:
            p.read_bytes()  # Missing real inputs fail; there is no skipped verification.

    def stage(self, root):
        return self.module.stage(*self.inputs, Path(root) / 'stage')

    def test_real_bluetooth_imports_resolve_to_stock_service_library(self):
        with tempfile.TemporaryDirectory() as t:
            self.stage(t)
            def symbols(p, undefined):
                result = subprocess.run([READELF, '--dyn-syms', str(p)], check=True,
                    capture_output=True, text=True).stdout
                return {line.split()[-1] for line in result.splitlines()
                    if 'VaultKeeperManager' in line and (' UND ' in line) == undefined}
            needed = symbols(self.inputs[0], True)
            self.assertEqual(len(needed), 4)
            self.assertLessEqual(needed, symbols(Path(t) / 'stage/lib64/libvkmanager.so', False))
            dynamic = subprocess.run([READELF, '-d', str(Path(t) / 'stage/lib64/libvkmanager.so')],
                check=True, capture_output=True, text=True).stdout
            self.assertIn('vaultkeeper@2.0.so', dynamic)
            self.assertNotIn('vaultkeeper-V1-ndk.so', dynamic)

    def test_native_bytes_are_original(self):
        with tempfile.TemporaryDirectory() as t:
            self.stage(t)
            for source, name in zip(self.inputs, self.module.FILES):
                self.assertEqual(source.read_bytes(), (Path(t) / 'stage/lib64' / name).read_bytes())

    def test_rejects_changed_or_wrong_firmware(self):
        with tempfile.TemporaryDirectory() as t:
            for i, source in enumerate(self.inputs):
                altered = Path(t) / ('altered' + str(i))
                data = bytearray(source.read_bytes()); data[-1] ^= 1; altered.write_bytes(data)
                inputs = self.inputs.copy(); inputs[i] = altered
                with self.assertRaisesRegex(ValueError, 'pinned'):
                    self.module.stage(*inputs, Path(t) / ('out' + str(i)))
                self.assertFalse((Path(t) / ('out' + str(i))).exists())

    def test_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as t:
            self.stage(t)
            with self.assertRaises(FileExistsError):
                self.stage(t)

    def test_existing_apex_library_links_are_preserved(self):
        with tempfile.TemporaryDirectory() as t:
            self.stage(t)
            stage = Path(t) / 'stage/lib64'
            for name, target in self.module.LINKS.items():
                self.assertTrue((stage / name).is_symlink())
                self.assertEqual(os.readlink(stage / name), target)
            self.assertFalse((stage / 'libvkmanager.so').is_symlink())


if __name__ == '__main__':
    unittest.main(verbosity=2)
