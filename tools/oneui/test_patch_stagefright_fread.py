#!/usr/bin/env python3
"""Tests for patch_stagefright_fread.py against the real donor libstagefright.so (mandatory: a missing donor FAILS, it is not skipped).
Donor: --donor PATH, $STAGEFRIGHT_DONOR, or the parent evidence copy. Run with the venv python that has capstone for the disassembly check."""
import argparse, hashlib, importlib.util, os, struct, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
DEFAULT = '/Users/manvindar.singh/Aistuff/m30s-pixel-port/fw-oneui9/work/systemui-nullguard-20261109/camera/video/libstagefright.orig.so'
DONOR = os.environ.get('STAGEFRIGHT_DONOR', DEFAULT)
spec = importlib.util.spec_from_file_location('psf', HERE / 'patch_stagefright_fread.py'); psf = importlib.util.module_from_spec(spec); spec.loader.exec_module(psf)
try: import capstone
except ImportError: capstone = None


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Path(DONOR).read_bytes()      # raises (test errors) when the donor is absent
        cls.p = psf.patch(cls.d)

    def test_pinned(self):
        self.assertEqual(hashlib.sha256(self.d).hexdigest(), psf.ORIG_SHA256)
        self.assertEqual(hashlib.sha256(self.p).hexdigest(), psf.PATCHED_SHA256)

    def test_diff_bounded_one_instruction(self):
        diff = [i for i in range(len(self.d)) if self.d[i] != self.p[i]]
        self.assertEqual(len(self.d), len(self.p))
        self.assertEqual(diff, [0xf2d14, 0xf2d15])
        self.assertEqual(self.d[0xf2d14:0xf2d18].hex(), '02408052')      # mov w2,#0x200
        self.assertEqual(self.p[0xf2d14:0xf2d18].hex(), 'c21f8052')      # mov w2,#0xfe

    def test_abi_unchanged(self):
        # ELF header, program/section headers, dynsym/dynstr/relocs untouched: the only differing byte offsets are inside .text
        self.assertEqual(self.d[:0x1000], self.p[:0x1000])
        shoff, = struct.unpack_from('<Q', self.d, 0x28); es, n = struct.unpack_from('<HH', self.d, 0x3a)
        self.assertEqual(self.d[shoff:shoff + es * n], self.p[shoff:shoff + es * n])
        text = next(s for s in (struct.unpack_from('<IIQQQQIIQQ', self.d, shoff + i * es) for i in range(n)) if s[1] == 1 and s[2] & 4 and s[4] <= 0xf2d14 < s[4] + s[5])
        self.assertTrue(text[4] <= 0xf2d14 < text[4] + text[5])

    @unittest.skipUnless(capstone, 'capstone missing')
    def test_disassembly(self):
        md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
        ins = lambda b: [f'{i.mnemonic} {i.op_str}' for i in md.disasm(b[0xf2d0c:0xf2d30], 0xf2d0c)]
        a, b = ins(self.d), ins(self.p)
        self.assertEqual([i for i in range(len(a)) if a[i] != b[i]], [2])
        self.assertEqual((a[2], b[2]), ('mov w2, #0x200', 'mov w2, #0xfe'))
        self.assertEqual(b[4], 'mov w4, #0xff')                   # __fread_chk objsize kept
        self.assertEqual(b[6], a[6]); self.assertIn('bl #', b[6])  # __fread_chk call kept
        self.assertEqual(b[7], 'cbz x0, #0xf2ea8'); self.assertEqual(b[8], 'strb wzr, [x22, x0]')    # zero-read check and terminator kept

    def test_rejects_wrong_binary(self):
        bad = bytearray(self.d); bad[0x1000] ^= 1
        with self.assertRaisesRegex(ValueError, 'not the pinned donor'): psf.patch(bytes(bad))
        with self.assertRaisesRegex(ValueError, 'not the pinned donor'): psf.patch(b'')

    def test_rejects_already_patched(self):
        with self.assertRaisesRegex(ValueError, 'already patched'): psf.patch(self.p)

    def test_rejects_shape_mismatch(self):
        for off in (0xf2d14, 0xf2d1c, 0xf2d24, 0xf2d2c):    # right digest, wrong instruction
            bad = bytearray(self.d); bad[off] ^= 0x10
            old = psf.ORIG_SHA256; psf.ORIG_SHA256 = hashlib.sha256(bad).hexdigest()
            try:
                with self.assertRaisesRegex(ValueError, 'shape mismatch'): psf.patch(bytes(bad))
            finally: psf.ORIG_SHA256 = old


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--donor'); a, rest = ap.parse_known_args()
    if a.donor: DONOR = a.donor
    unittest.main(argv=[sys.argv[0]] + rest, verbosity=2)
