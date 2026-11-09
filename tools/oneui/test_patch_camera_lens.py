#!/usr/bin/env python3
"""Ultra-wide lens frame patch: anchors, APK splice, optional real-donor build."""
import hashlib
import io
import os
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

import patch_camera_lens as lens

CAPABILITY = (
    ".class public final Ls8/d;\n.super Ljava/lang/Object;\n\n"
    ".method public final i(Lj9/l3;Lj9/e2;)F\n    .locals 1\n    return v0\n.end method\n\n"
    ".method public final j(Lj9/l3;Lj9/e2;)F\n    .locals 2\n    const/4 v0, 0x1\n    return v0\n.end method\n"
)
REQUEST = (
    "    iget-object v5, v3, Ln8/w1;->c:Lj9/l0;\n"
    "    invoke-static {v9}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;\n"
    "    move-result-object v13\n"
    "    invoke-static {v9}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;\n"
    "    move-result-object v4\n"
)


class SmaliPatchTests(unittest.TestCase):
    def test_capability_wrapper_keeps_original_body_under_new_name(self):
        patched = lens.patch_capability(CAPABILITY)
        self.assertEqual(patched.count(".method public final j(Lj9/l3;Lj9/e2;)F"), 1)
        self.assertIn(".method public final m30sMinZoom(Lj9/l3;Lj9/e2;)F\n    .locals 2\n    const/4 v0, 0x1\n    return v0\n",
                      patched)
        self.assertIn("invoke-virtual {p0, p1, p2}, Ls8/d;->m30sMinZoom(Lj9/l3;Lj9/e2;)F", patched)
        self.assertIn("CamCapability;->c:Ljava/lang/String;", patched)  # camera id, not the log tag in field a
        self.assertIn(".method public final i(Lj9/l3;Lj9/e2;)F\n    .locals 1\n    return v0\n", patched)

    def test_capability_patch_refuses_missing_duplicate_or_repeated_site(self):
        with self.assertRaisesRegex(ValueError, "found 0"):
            lens.patch_capability(CAPABILITY.replace(")F\n    .locals 2", ")I\n    .locals 2"))
        with self.assertRaisesRegex(ValueError, "found 2"):
            lens.patch_capability(CAPABILITY + CAPABILITY.split("\n\n", 2)[2])
        with self.assertRaisesRegex(ValueError, "already patched"):
            lens.patch_capability(lens.patch_capability(CAPABILITY))

    def test_request_patch_replaces_check_and_set_with_same_helper(self):
        patched = lens.patch_request(REQUEST)
        self.assertEqual(patched.count("Lm30s/UwZoom;->hal(FLvc/k;)Ljava/lang/Float;"), 2)
        self.assertNotIn("Ljava/lang/Float;->valueOf(F)", patched)
        self.assertIn("move-result-object v13", patched)

    def test_request_patch_refuses_wrong_site_count_or_repeat(self):
        with self.assertRaisesRegex(ValueError, "found 1"):
            lens.patch_request(REQUEST.replace(REQUEST.split("\n")[3] + "\n", "", 1))
        with self.assertRaisesRegex(ValueError, "found 3"):
            lens.patch_request(REQUEST + REQUEST.split("\n")[1] + "\n")
        with self.assertRaisesRegex(ValueError, "already patched"):
            lens.patch_request(lens.patch_request(REQUEST))

    def test_helper_defines_only_the_three_expected_methods(self):
        names = [line.split("(")[0].split()[-1] for line in lens.HELPER.splitlines() if line.startswith(".method")]
        self.assertEqual(names, ["isUltraWide", "minimum", "hal"])
        # Only rebase a camera that reports its own 1.0 frame, and only the configured ultra-wide id.
        self.assertIn("cmpg-float v0, p1, v0\n\n    if-ltz v0, :cond_0", lens.HELPER)
        self.assertIn("Lc5/k;->BACK_WIDE_CAMERA_ID:Lc5/k;", lens.HELPER)
        self.assertIn("const/high16 v0, 0x3f000000    # 0.5f", lens.HELPER)
        self.assertIn("const/high16 v0, 0x40000000    # 2.0f", lens.HELPER)


def synthetic_apk():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name, data in (("AndroidManifest.xml", b"manifest"), ("classes2.dex", b"old-two" * 50),
                           ("lib/arm64-v8a/liba.so", b"\x7fELF" * 100), ("classes4.dex", b"old-four" * 50),
                           ("resources.arsc", b"arsc" * 10)):
            archive.writestr(zipfile.ZipInfo(name, (2009, 1, 1, 0, 0, 0)), data)
    raw = buffer.getvalue()
    end = raw.rfind(b"PK\x05\x06")
    cd_size, cd_offset = struct.unpack_from("<II", raw, end + 12)
    pairs = b"\x00" * 40
    size = len(pairs) + 24
    block = struct.pack("<Q", size) + pairs + struct.pack("<Q", size) + lens.SIG_MAGIC
    tail = bytearray(raw[end:])
    struct.pack_into("<I", tail, 16, cd_offset + len(block))
    return raw[:cd_offset] + block + raw[cd_offset:end] + bytes(tail)


class SpliceTests(unittest.TestCase):
    def setUp(self):
        self.apk = synthetic_apk()
        self.dex = {"classes2.dex": b"new-two" * 77, "classes4.dex": b"new-four-longer" * 90}

    def test_replaced_members_changed_everything_else_identical_and_in_place(self):
        patched = lens.splice_dex(self.apk, self.dex)
        lens.verify_splice(self.apk, patched, self.dex)
        with zipfile.ZipFile(io.BytesIO(patched)) as after, zipfile.ZipFile(io.BytesIO(self.apk)) as before:
            self.assertEqual(after.read("classes2.dex"), self.dex["classes2.dex"])
            self.assertEqual(after.read("classes4.dex"), self.dex["classes4.dex"])
            self.assertEqual(after.read("lib/arm64-v8a/liba.so"), before.read("lib/arm64-v8a/liba.so"))
            for info in before.infolist():
                if info.filename not in self.dex:
                    self.assertEqual(after.getinfo(info.filename).header_offset, info.header_offset)
            for name in self.dex:
                offset = after.getinfo(name).header_offset
                extra = struct.unpack_from("<H", patched, offset + 28)[0]
                self.assertEqual((offset + 30 + len(name) + extra) % 4, 0)

    def test_signing_block_stays_immediately_before_the_central_directory(self):
        patched = lens.splice_dex(self.apk, self.dex)
        _, _, _, cd_offset = lens.eocd(patched)
        start = lens.signing_block_start(patched, cd_offset)
        old = lens.eocd(self.apk)[3]
        self.assertEqual(patched[start:cd_offset], self.apk[lens.signing_block_start(self.apk, old):old])

    def test_splice_refuses_compressed_missing_or_tampered_inputs(self):
        with self.assertRaisesRegex(ValueError, "no member"):
            lens.splice_dex(self.apk, {"classes9.dex": b"x"})
        with self.assertRaisesRegex(ValueError, "end-of-central-directory"):
            lens.splice_dex(self.apk + b"x", self.dex)
        broken = bytearray(self.apk)
        end = self.apk.rfind(b"PK\x05\x06")
        cd_offset = struct.unpack_from("<I", self.apk, end + 16)[0]
        broken[cd_offset - 3] ^= 1
        with self.assertRaisesRegex(ValueError, "signing block"):
            lens.splice_dex(bytes(broken), self.dex)

    def test_verify_rejects_unrelated_member_or_signing_block_change(self):
        patched = lens.splice_dex(self.apk, self.dex)
        tampered = bytearray(patched)
        at = patched.index(b"manifest")
        tampered[at] ^= 1
        with self.assertRaisesRegex(ValueError, "unrelated member|CRC"):
            lens.verify_splice(self.apk, bytes(tampered), self.dex)
        with self.assertRaisesRegex(ValueError, "replacement member wrong"):
            lens.verify_splice(self.apk, patched, {"classes2.dex": b"other", "classes4.dex": self.dex["classes4.dex"]})


@unittest.skipUnless(os.environ.get("M30S_CAMERA_APK") and os.environ.get("APKTOOL"),
                     "set M30S_CAMERA_APK (original donor APK) and APKTOOL to run the real build")
class RealDonorBuild(unittest.TestCase):
    def test_pinned_donor_builds_and_only_expected_members_change(self):
        raw = Path(os.environ["M30S_CAMERA_APK"]).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), lens.DONOR_APK_SHA256)
        with tempfile.TemporaryDirectory() as work:
            dex = lens.build(Path(os.environ["M30S_CAMERA_APK"]), Path(os.environ["APKTOOL"]), Path(work))
        patched = lens.splice_dex(raw, dex)
        lens.verify_splice(raw, patched, dex)
        self.assertEqual(set(dex), set(lens.REPLACED_DEX))


if __name__ == "__main__":
    unittest.main()
