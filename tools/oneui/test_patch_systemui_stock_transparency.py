"""Actual pinned APK regressions; no phone operations or synthetic donor."""
import hashlib
import io
import os
from pathlib import Path
import unittest
import zipfile

import patch_systemui_stock_transparency as patch
from patch_systemui_face import apk_directory


class StockAccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        work = Path(os.environ.get('ONEUI_SHADE_WORK', root / 'fw-oneui9/work/oneui-shade-20261110'))
        cls.source = (work / 'SystemUI.capture-v4.apk').read_bytes()
        cls.stock = (work.parent / 'systemui-nullguard-20261109/SystemUI.face-nullguard.apk').read_bytes()

    def test_actual_comparison_reproduces_frozen_artifact(self):
        candidate, receipt = patch.restore_stock_accessor(self.source, self.stock)
        self.assertEqual(hashlib.sha256(candidate).hexdigest(),
                         '1b282cede7c6f6c3f267522b592a438e0b7097e352258c65cc29be0dd97f8049')
        self.assertEqual(receipt['dex'], 'classes4.dex')
        self.assertEqual(len(candidate), len(self.source))
        with zipfile.ZipFile(io.BytesIO(self.source)) as before, \
             zipfile.ZipFile(io.BytesIO(candidate)) as after, \
             zipfile.ZipFile(io.BytesIO(self.stock)) as stock:
            self.assertEqual(before.namelist(), after.namelist())
            for entry in before.infolist():
                self.assertEqual(entry.header_offset, after.getinfo(entry.filename).header_offset)
                if entry.filename == 'classes4.dex':
                    self.assertEqual(after.read(entry.filename), stock.read(entry.filename))
                else:
                    self.assertEqual(before.read(entry.filename), after.read(entry.filename))
        self.assertEqual(apk_directory(candidate)[1:], apk_directory(self.source)[1:])

    def test_modified_capture_input_is_rejected(self):
        with self.assertRaises(ValueError):
            patch.restore_stock_accessor(self.source[:-1] + b'X', self.stock)

    def test_modified_stock_input_is_rejected(self):
        with self.assertRaises(ValueError):
            patch.restore_stock_accessor(self.source, self.stock[:-1] + b'X')

    def test_already_restored_input_is_rejected(self):
        candidate, _ = patch.restore_stock_accessor(self.source, self.stock)
        with self.assertRaises(ValueError):
            patch.restore_stock_accessor(candidate, self.stock)


if __name__ == '__main__': unittest.main()
