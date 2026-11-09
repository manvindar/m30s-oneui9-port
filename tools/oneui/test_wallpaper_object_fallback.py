"""Real-donor offline checks; no synthetic APK or skipped verification.

The small interpreter executes the original availability gate's smali with
File.exists/isDirectory backed by a temporary host filesystem. It does not
execute Android code, JNI, the full save state machine or a wallpaper apply.
"""
import os
from pathlib import Path
import re
import tempfile
import unittest

import wallpaper_object_fallback as fallback


class ObjectFallback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.apk = Path(os.environ['WALLPAPER_DONOR_APK'])
        cls.jni = Path(os.environ['WALLPAPER_DONOR_JNI'])
        cls.tree = Path(os.environ['WALLPAPER_DECODED'])
        cls.floating = Path(os.environ['WALLPAPER_FLOATING'])
        cls.receipt = fallback.plan(cls.apk, cls.jni, cls.tree, cls.floating)
        relative, signature, _ = fallback.METHODS[0]
        body, _ = fallback.method(cls.tree, relative, signature)
        cls.instructions = [s.strip() for s in body.splitlines()
                            if s.strip() and not s.strip().startswith('.')]

    def gate(self, root):
        """Evaluate the complete pinned isSupportObjectCapture()Z bytecode."""
        labels = {s: i for i, s in enumerate(self.instructions) if s.startswith(':')}
        registers, result, pc = {}, None, 0
        while pc < len(self.instructions):
            s = self.instructions[pc]
            pc += 1
            if s.startswith(':'):
                continue
            if m := re.fullmatch(r'const-string (v\d+), "([^"]+)"', s):
                registers[m[1]] = m[2]
            elif m := re.fullmatch(r'invoke-static \{(v\d+)\}, '
                                  r'Lcom/arcsoft/libobjectcapture/ArcObjectCaptureUtil;'
                                  r'->fileIsExist\(Ljava/lang/String;\)Z', s):
                path = root / registers[m[1]].lstrip('/')
                result = path.exists() and not path.is_dir()
            elif m := re.fullmatch(r'move-result (v\d+)', s):
                registers[m[1]] = result
            elif m := re.fullmatch(r'if-eqz (v\d+), (:\w+)', s):
                if not registers[m[1]]:
                    pc = labels[m[2]]
            elif m := re.fullmatch(r'const/4 (v\d+), (0x[01])', s):
                registers[m[1]] = int(m[2], 16)
            elif m := re.fullmatch(r'return (v\d+)', s):
                return bool(registers[m[1]])
            else:
                self.fail('unsupported donor instruction: ' + s)
        self.fail('donor gate did not return')

    def test_original_gate_requires_both_regular_files(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            jni, core = [root / p.lstrip('/') for p in (fallback.JNI_PATH, fallback.CORE_PATH)]
            jni.parent.mkdir(parents=True)
            self.assertFalse(self.gate(root))
            core.write_bytes(b'')
            self.assertFalse(self.gate(root))
            jni.write_bytes(b'')
            self.assertTrue(self.gate(root))  # A zero-byte file mask DOES NOT disable the feature.
            core.unlink()
            self.assertFalse(self.gate(root))

    def test_relocation_selects_unsupported_gate_and_restores(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            source = root / fallback.JNI_PATH.lstrip('/')
            disabled = root / fallback.DISABLED_PATH.lstrip('/')
            source.parent.mkdir(parents=True)
            disabled.parent.mkdir(parents=True)
            source.write_bytes(self.jni.read_bytes())
            (root / fallback.CORE_PATH.lstrip('/')).write_bytes(b'')
            source.rename(disabled)
            self.assertEqual(fallback.digest(disabled.read_bytes()), fallback.JNI_SHA256)
            self.assertFalse(self.gate(root))
            disabled.rename(source)
            self.assertTrue(self.gate(root))

    def test_directory_mask_is_different_from_empty_file(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            source = root / fallback.JNI_PATH.lstrip('/')
            source.mkdir(parents=True)
            (root / fallback.CORE_PATH.lstrip('/')).write_bytes(b'')
            self.assertFalse(self.gate(root))

    def test_donor_save_and_unsupported_worker_paths_are_pinned(self):
        q3, _ = fallback.method(self.tree, *fallback.METHODS[2][:2])
        before_wait = q3[:q3.index('->SAVING_WAITING_OBJECT:')]
        self.assertIn('invoke-virtual {v0}, Ld7/l;->b()Z', before_wait)
        self.assertIn('iget-boolean v0, p0, Lc7/b0;->U1:Z', before_wait)
        self.assertIn('if-eqz v0, :cond_1', before_wait)
        h1, _ = fallback.method(self.tree, *fallback.METHODS[3][:2])
        self.assertIn('->SAVING:Lc7/e;', h1)
        self.assertIn('if-ne v1, v3, :cond_0', h1)
        worker, _ = fallback.method(self.tree, *fallback.METHODS[4][:2])
        unsupported = worker[worker.index(':cond_3\n'):worker.index(':pswitch_1\n')]
        for call in ('->h3()V', '->g3(Ld7/j;)V', '->x0()V'):
            self.assertIn(call, unsupported)
        self.assertIsNone(self.receipt['xml_patch'])

    def test_changed_donor_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            changed = Path(t) / 'libobjectcapture_jni.arcsoft.so'
            data = bytearray(self.jni.read_bytes())
            data[-1] ^= 1
            changed.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'pinned donor'):
                fallback.plan(self.apk, changed, self.tree, self.floating)


if __name__ == '__main__':
    unittest.main(verbosity=2)
