#!/usr/bin/env python3
"""Pinned DressRoom ordinary-image fallback; host only, no device operations.

Changes one success constant in isSupportObjectCapture()Z from true to false.
Original APK signing-block bytes are preserved; normal signature verification
of the modified APK is invalid. Never change enforcement to deploy it.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile
import zlib

from patch_camera_lens import splice_dex, verify_splice
from patch_systemui_face import DexReader

APK_SHA256 = '03a571c1feb335403934845b63536a2ec588278abec0fe12c397cf67b1d1fd11'
DEX_SHA256 = '4932865c7ba4aea56e7758add89655baca36993e297384a26bd6b33116816f19'
METHOD_SHA256 = 'd8b3bb7bf14de0b648cbae03180d1b2b7ea3e7a29b3b9751c5bb664022d0e972'
OWNER = 'Lcom/arcsoft/libobjectcapture/ArcObjectCaptureUtil;'
TARGET = OWNER + '.isSupportObjectCapture()Z'
CODE = 5052864
EXPECTED_WORDS = (26, 5866, 4209, 58127, 0, 10, 56, 12, 26, 5865,
                  4209, 58127, 0, 10, 56, 4, 4114, 15, 18, 15)


def method_offsets(reader):
    count, offset = reader.table(0x60, 32)
    found = []
    for index in range(count):
        definition = offset + index * 32
        if reader.type_name(struct.unpack_from('<I', reader.raw, definition)[0]) != OWNER:
            continue
        position = struct.unpack_from('<I', reader.raw, definition + 24)[0]
        if not position: raise ValueError('capability class has no class data')
        counts = []
        for _ in range(4):
            value, position = reader.uleb(position); counts.append(value)
        for member_count in counts[:2]:
            for _ in range(member_count):
                _, position = reader.uleb(position); _, position = reader.uleb(position)
        for member_count in counts[2:]:
            method_index = 0
            for _ in range(member_count):
                difference, position = reader.uleb(position); method_index += difference
                access, position = reader.uleb(position); code, position = reader.uleb(position)
                if reader.method_descriptor(method_index) == TARGET:
                    if access != 9: raise ValueError('expected public static capability')
                    found.append(code)
    return found


def patch_dex(raw):
    if hashlib.sha256(raw).hexdigest() != DEX_SHA256:
        raise ValueError('wrong or already patched original DressRoom DEX')
    reader = DexReader(raw)
    if method_offsets(reader) != [CODE]: raise ValueError('capability method absent/moved/ambiguous')
    if struct.unpack_from('<4H', raw, CODE) != (1, 0, 1, 0):
        raise ValueError('capability register/try shape changed')
    if struct.unpack_from('<I', raw, CODE + 12)[0] != 20:
        raise ValueError('capability instruction length changed')
    if struct.unpack_from('<20H', raw, CODE + 16) != EXPECTED_WORDS:
        raise ValueError('capability instructions changed')
    if hashlib.sha256(raw[CODE:CODE + 56]).hexdigest() != METHOD_SHA256:
        raise ValueError('capability method hash changed')
    if reader.method_descriptor(58127) != OWNER + '.fileIsExist(Ljava/lang/String;)Z':
        raise ValueError('unexpected file capability call')
    if [reader.string(i) for i in (5866, 5865)] != [
            '/system/lib64/libobjectcapture_jni.arcsoft.so', '/system/lib64/libobjectcapture.arcsoft.so']:
        raise ValueError('unexpected capability files')
    patched = bytearray(raw)
    # Keep both original file checks and branches; the success path returns false.
    struct.pack_into('<H', patched, CODE + 16 + 2 * 16, 0x0012)
    patched[12:32] = hashlib.sha1(patched[32:]).digest()
    struct.pack_into('<I', patched, 8, zlib.adler32(patched[12:]) & 0xffffffff)
    DexReader(patched)
    return bytes(patched), {'method': TARGET, 'code_item': CODE,
                            'original_method_sha256': METHOD_SHA256,
                            'changed_constant_word': 16,
                            'behavior': 'existing unsupported ordinary-image branch; object/depth capture unavailable'}


def patch_apk(raw):
    if hashlib.sha256(raw).hexdigest() != APK_SHA256:
        raise ValueError('wrong or already patched original DressRoom APK')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        dex, method = patch_dex(archive.read('classes.dex'))
        required_version = archive.getinfo('classes.dex').extract_version
    patched = bytearray(splice_dex(raw, {'classes.dex': dex}))
    with zipfile.ZipFile(io.BytesIO(patched)) as archive:
        offset = archive.getinfo('classes.dex').header_offset
    # The shared splice emits version 20; retain this donor's stored-member version 10.
    struct.pack_into('<H', patched, offset + 4, required_version)
    patched = bytes(patched)
    verify_splice(raw, patched, {'classes.dex': dex})
    receipt = {'input_sha256': APK_SHA256, 'output_sha256': hashlib.sha256(patched).hexdigest(),
               'dex_input_sha256': DEX_SHA256, 'dex_output_sha256': hashlib.sha256(dex).hexdigest(),
               'method': method, 'replaced_members': ['classes.dex'],
               'preservation': 'other members/offsets/native alignment/signing-block bytes unchanged',
               'signature': 'invalid for normal verification; enforcement must remain unchanged',
               'runtime': 'unverified; no device operation performed'}
    return patched, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path); parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink(): parser.error('refusing to overwrite output')
    patched, receipt = patch_apk(args.source.read_bytes())
    with args.output.open('xb') as stream: stream.write(patched)
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__': main()
