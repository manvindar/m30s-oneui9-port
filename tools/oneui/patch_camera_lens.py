#!/usr/bin/env python3
"""Rebase the ultra-wide lens zoom frame in the verified donor Samsung Camera.

Host-only: never talks to a phone. Reads the pinned donor APK, patches three
smali sites, rebuilds only the two affected DEX files and splices them into a
copy of the APK. Every other APK member, the signing block bytes and all
original DEX bytes stay untouched. The result is NOT validly signed; it is only
for the owner's controlled system image or a bind-mount preview.

Why: this vendor HAL reports every physical camera in its own zoom frame, so
ultra-wide camera 50 has a minimum zoom of 1.0 (its metadata is in
camera.txt). The donor app builds the 0.5x lens button from that minimum, the
button collides with the fixed 1x main-lens button, and the list builder drops
the main lens. See docs/oneui9/CAMERA-LENS.md.
"""
import argparse
import hashlib
import io
import json
import re
import struct
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path

DONOR_APK_SHA256 = "fa1b4d12272fbc8319e7b783f5b1062ca76183e945216bbe0e80c2164d3e5dbf"
SIG_MAGIC = b"APK Sig Block 42"
REPLACED_DEX = ("classes2.dex", "classes4.dex")

HELPER_PATH = "smali_classes2/m30s/UwZoom.smali"
HELPER = """.class public final Lm30s/UwZoom;
.super Ljava/lang/Object;
.source "UwZoom.java"

# Ultra-wide lens zoom frame adapter. Donor UI frame: ultra-wide 0.5, main 1.0.
# This vendor HAL frame: every physical camera starts at 1.0.

.method private static isUltraWide(Ljava/lang/String;)Z
    .locals 1

    sget-object v0, Lc5/k;->BACK_WIDE_CAMERA_ID:Lc5/k;

    invoke-static {v0}, Lc5/g;->g(Lc5/k;)I

    move-result v0

    invoke-static {v0}, Ljava/lang/Integer;->toString(I)Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    return v0
.end method

.method public static minimum(Ljava/lang/String;F)F
    .locals 2

    const/high16 v0, 0x3f800000    # 1.0f

    cmpg-float v0, p1, v0

    if-ltz v0, :cond_0

    invoke-static {p0}, Lm30s/UwZoom;->isUltraWide(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_0

    const/high16 v0, 0x3f000000    # 0.5f

    mul-float/2addr p1, v0

    :cond_0
    return p1
.end method

.method public static hal(FLvc/k;)Ljava/lang/Float;
    .locals 2

    invoke-virtual {p1}, Lvc/k;->i()Lj9/x;

    move-result-object v0

    sget-object v1, Lj9/x;->BACK_WIDE:Lj9/x;

    if-ne v0, v1, :cond_0

    const/high16 v0, 0x40000000    # 2.0f

    mul-float/2addr p0, v0

    :cond_0
    invoke-static {p0}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object p0

    return-object p0
.end method
"""

# Per-camera capability minimum zoom, read through one wrapper so every caller
# (button list, slider range, zoom validation) sees the same frame.
CAPABILITY_PATH = "smali_classes2/s8/d.smali"
CAPABILITY_ANCHOR = ".method public final j(Lj9/l3;Lj9/e2;)F\n"
CAPABILITY_WRAPPER = """.method public final j(Lj9/l3;Lj9/e2;)F
    .locals 2

    invoke-virtual {p0, p1, p2}, Ls8/d;->m30sMinZoom(Lj9/l3;Lj9/e2;)F

    move-result v0

    iget-object p0, p0, Ls8/d;->s:Lcom/samsung/android/camera/core2/CamCapability;

    iget-object p0, p0, Lcom/samsung/android/camera/core2/CamCapability;->c:Ljava/lang/String;

    invoke-static {p0, v0}, Lm30s/UwZoom;->minimum(Ljava/lang/String;F)F

    move-result v0

    return v0
.end method

.method public final m30sMinZoom(Lj9/l3;Lj9/e2;)F
"""

# The one place a UI zoom value becomes the HAL zoomRatio request value.
REQUEST_PATH = "smali_classes4/n8/t1.smali"
REQUEST_ANCHOR = "    invoke-static {v9}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;\n"
REQUEST_REPLACEMENT = "    invoke-static {v9, v5}, Lm30s/UwZoom;->hal(FLvc/k;)Ljava/lang/Float;\n"
REQUEST_SITES = 2


def replace_once(text, anchor, replacement, count=1):
    found = text.count(anchor)
    if found != count:
        raise ValueError(f"expected {count} anchor(s), found {found}: {anchor.strip()[:70]}")
    return text.replace(anchor, replacement)


def patch_capability(text):
    if "m30sMinZoom" in text:
        raise ValueError("capability class already patched")
    return replace_once(text, CAPABILITY_ANCHOR, CAPABILITY_WRAPPER)


def patch_request(text):
    if "Lm30s/UwZoom;" in text:
        raise ValueError("zoom request class already patched")
    # The check call and the set call must both send the identical value.
    return replace_once(text, REQUEST_ANCHOR, REQUEST_REPLACEMENT, REQUEST_SITES)


def eocd(raw):
    start = raw.rfind(b"PK\x05\x06")
    if start < 0 or len(raw) - start != 22:
        raise ValueError("APK must end in a comment-less end-of-central-directory record")
    disk, cd_disk, entries_here, entries, cd_size, cd_offset, comment = struct.unpack_from("<HHHHIIH", raw, start + 4)
    if disk or cd_disk or entries_here != entries or comment:
        raise ValueError("unsupported APK end-of-central-directory record")
    return start, entries, cd_size, cd_offset


def signing_block_start(raw, cd_offset):
    if raw[cd_offset - 16:cd_offset] != SIG_MAGIC:
        raise ValueError("APK signing block missing before the central directory")
    size = struct.unpack_from("<Q", raw, cd_offset - 24)[0]
    start = cd_offset - size - 8
    if start < 0 or struct.unpack_from("<Q", raw, start)[0] != size:
        raise ValueError("APK signing block bounds")
    return start


def central_entries(raw, cd_offset, count):
    offset, entries = cd_offset, {}
    for _ in range(count):
        if raw[offset:offset + 4] != b"PK\x01\x02":
            raise ValueError("APK central directory is corrupt")
        name_length, extra_length, comment_length = struct.unpack_from("<HHH", raw, offset + 28)
        name = raw[offset + 46:offset + 46 + name_length].decode("utf-8")
        entries[name] = offset
        offset += 46 + name_length + extra_length + comment_length
    return entries, offset


def splice_dex(raw, dex_by_name):
    """Append replacement stored DEX entries before the signing block.

    Original entries keep their offsets, so page alignment of native libraries
    is untouched; the replaced entries become unreferenced bytes. Android reads
    the central directory, which now points at the appended copies.
    """
    eocd_start, count, cd_size, cd_offset = eocd(raw)
    block_start = signing_block_start(raw, cd_offset)
    entries, cd_end = central_entries(raw, cd_offset, count)
    if cd_end != cd_offset + cd_size or cd_end != eocd_start:
        raise ValueError("APK central directory bounds")
    appended = bytearray()
    central_directory = bytearray(raw[cd_offset:cd_end])
    for name, data in dex_by_name.items():
        if name not in entries:
            raise ValueError("APK has no member " + name)
        at = entries[name] - cd_offset
        if struct.unpack_from("<H", central_directory, at + 10)[0]:
            raise ValueError(name + " must be a stored member")
        flags, = struct.unpack_from("<H", central_directory, at + 8)
        time, date = struct.unpack_from("<HH", central_directory, at + 12)
        encoded = name.encode()
        crc = zlib.crc32(data) & 0xffffffff
        header_offset = block_start + len(appended)
        # Pad the local extra field so the payload starts 4-byte aligned.
        pad = (-(header_offset + 30 + len(encoded))) % 4
        appended += struct.pack("<4sHHHHHIIIHH", b"PK\x03\x04", 20, flags & ~0x8, 0, time, date,
                                crc, len(data), len(data), len(encoded), pad)
        appended += encoded + b"\0" * pad + data
        struct.pack_into("<H", central_directory, at + 8, flags & ~0x8)
        struct.pack_into("<I", central_directory, at + 16, crc)
        struct.pack_into("<II", central_directory, at + 20, len(data), len(data))
        struct.pack_into("<I", central_directory, at + 42, header_offset)
    end = bytearray(raw[eocd_start:])
    struct.pack_into("<I", end, 16, cd_offset + len(appended))
    return (raw[:block_start] + bytes(appended) + raw[block_start:cd_offset]
            + bytes(central_directory) + bytes(end))


def verify_splice(original, patched, dex_by_name):
    """Prove only the named members changed and the signing block is intact."""
    _, count, _, cd_offset = eocd(patched)
    block = signing_block_start(patched, cd_offset)
    old_block_start = signing_block_start(original, eocd(original)[3])
    if patched[block:cd_offset] != original[old_block_start:eocd(original)[3]]:
        raise ValueError("signing block bytes changed")
    with zipfile.ZipFile(io.BytesIO(original)) as before, \
            zipfile.ZipFile(io.BytesIO(patched)) as after:
        if [i.filename for i in before.infolist()] != [i.filename for i in after.infolist()]:
            raise ValueError("member list changed")
        if after.testzip() is not None:
            raise ValueError("patched APK CRC mismatch")
        for info in before.infolist():
            data = after.read(info.filename)
            same = data == before.read(info.filename)
            if info.filename in dex_by_name:
                if data != dex_by_name[info.filename] or same:
                    raise ValueError("replacement member wrong: " + info.filename)
            elif not same:
                raise ValueError("unrelated member changed: " + info.filename)
            if info.filename not in dex_by_name:
                a = before.getinfo(info.filename)
                b = after.getinfo(info.filename)
                if (a.header_offset, a.compress_type, a.CRC) != (b.header_offset, b.compress_type, b.CRC):
                    raise ValueError("unrelated member moved: " + info.filename)


def run(command, cwd=None):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"{command[0]} failed: {(result.stdout + result.stderr)[-600:]}")


def build(apk_path, apktool, work):
    decoded = work / "decoded"
    run([str(apktool), "d", "-r", "-f", "-o", str(decoded), str(apk_path)])
    for rel, patcher in ((CAPABILITY_PATH, patch_capability), (REQUEST_PATH, patch_request)):
        path = decoded / rel
        path.write_text(patcher(path.read_text()))
    helper = decoded / HELPER_PATH
    if helper.exists():
        raise ValueError("helper class path already occupied")
    helper.parent.mkdir(parents=True, exist_ok=True)
    helper.write_text(HELPER)
    rebuilt = work / "rebuilt.apk"
    run([str(apktool), "b", "-o", str(rebuilt), str(decoded)])
    with zipfile.ZipFile(rebuilt) as archive:
        return {name: archive.read(name) for name in REPLACED_DEX}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", type=Path, required=True, help="original 17.0.00.85 donor APK; digest pinned")
    parser.add_argument("--apktool", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="must not exist")
    parser.add_argument("--receipt", type=Path, required=True, help="must not exist")
    args = parser.parse_args()
    if args.out.exists() or args.receipt.exists():
        raise ValueError("refusing to overwrite an output")
    raw = args.apk.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DONOR_APK_SHA256:
        raise ValueError("unsupported donor APK digest; inspect the new donor before adding support")
    with tempfile.TemporaryDirectory(prefix="camera-lens-") as temporary:
        dex = build(args.apk, args.apktool, Path(temporary))
    patched = splice_dex(raw, dex)
    verify_splice(raw, patched, dex)
    args.out.write_bytes(patched)
    receipt = {"status": "HOST_VALIDATED_RUNTIME_UNVERIFIED", "donor_apk_sha256": DONOR_APK_SHA256,
               "output_sha256": hashlib.sha256(patched).hexdigest(),
               "replaced_dex": {name: hashlib.sha256(data).hexdigest() for name, data in dex.items()},
               "patched": [CAPABILITY_PATH + " Ls8/d;->j (wrapper over m30sMinZoom)",
                           REQUEST_PATH + f" Ln8/t1;->a ({REQUEST_SITES} zoomRatio sites)",
                           HELPER_PATH + " (new class)"],
               "signature": "invalid for normal verification; original signing block bytes retained"}
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        raise SystemExit(str(error))
