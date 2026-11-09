#!/usr/bin/env python3
"""Use Samsung's existing opaque UI fallback on this M30s SystemUI build.

The legacy graphics stack cannot render the donor shade blur. This opt-in
changes one UI settings accessor, retaining Samsung's visibility, animation,
colour and 95% opacity paths. It also affects other SystemUI blur surfaces.
It retains the validated face nullguard and all authentication consumers.
The modified APK retains certificate metadata but has an invalid signature;
use only in this owner's existing controlled system image. No verifier change.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zlib

from patch_systemui_face import DexReader, patch_apk

SOURCE_SHA256 = '2eb066de109acdf53c0d542a571abddadb274bd86392ae497b1d6e493f857021'
OWNER = 'Lcom/android/systemui/util/SettingsHelper;'
TARGET = OWNER + '.isReduceTransparencyEnabled()Z'


def method_codes(reader):
    count, offset = reader.table(0x60, 32)
    found = []
    for index in range(count):
        definition = offset + index * 32
        if reader.type_name(struct.unpack_from('<I', reader.raw, definition)[0]) != OWNER:
            continue
        position = struct.unpack_from('<I', reader.raw, definition + 24)[0]
        if not position:
            raise ValueError('settings helper has no class data')
        counts = []
        for unused in range(4):
            value, position = reader.uleb(position)
            counts.append(value)
        for member_count in counts[:2]:
            for unused in range(member_count):
                unused_difference, position = reader.uleb(position)
                unused_access, position = reader.uleb(position)
        for member_count in counts[2:]:
            method_index = 0
            for unused in range(member_count):
                difference, position = reader.uleb(position)
                method_index += difference
                access, position = reader.uleb(position)
                code, position = reader.uleb(position)
                if reader.method_descriptor(method_index) == TARGET:
                    if access != 1:
                        raise ValueError('opacity accessor access changed')
                    found.append(code)
    if len(found) > 1:
        raise ValueError('duplicate opacity accessor')
    return found


def patch_opacity_dex(raw):
    reader = DexReader(raw)
    codes = method_codes(reader)
    if not codes:
        return raw, None
    code = codes[0]
    reader.bounds(code, 16 + 36)
    if struct.unpack_from('<4H', raw, code) != (2, 1, 2, 0):
        raise ValueError('opacity accessor register/try shape changed')
    if struct.unpack_from('<I', raw, code + 12)[0] != 18:
        raise ValueError('opacity accessor length changed')
    words = list(struct.unpack_from('<18H', raw, code + 16))
    expected = [0x1154, 0, 0x001a, 0, 0x206e, 0, 0x0001, 0x010c,
                0x106e, 0, 0x0001, 0x010a, 0x0138, 4, 0x1112, 0x010f,
                0x0112, 0x010f]
    dynamic = {1, 3, 5, 9}
    if any(word != expected[i] for i, word in enumerate(words) if i not in dynamic):
        raise ValueError('opacity accessor instructions changed or already patched')
    if reader.field_descriptor(words[1]) != OWNER + '.mItemLists:Lcom/android/systemui/util/SettingsHelper$ItemMap;':
        raise ValueError('unexpected settings field')
    if reader.string(words[3]) != 'accessibility_reduce_transparency':
        raise ValueError('unexpected opacity setting')
    if reader.method_descriptor(words[5]) != 'Lcom/android/systemui/util/SettingsHelper$ItemMap;.get(Ljava/lang/String;)Lcom/android/systemui/util/SettingsHelper$Item;':
        raise ValueError('unexpected settings map call')
    if reader.method_descriptor(words[9]) != 'Lcom/android/systemui/util/SettingsHelper$Item;.getIntValue()I':
        raise ValueError('unexpected settings value call')
    patched = bytearray(raw)
    # const/4 v0, 1; return v0; unused tail stays in the same code item as nops.
    struct.pack_into('<18H', patched, code + 16, 0x1012, 0x000f, *([0] * 16))
    patched[12:32] = hashlib.sha1(patched[32:]).digest()
    struct.pack_into('<I', patched, 8, zlib.adler32(patched[12:]) & 0xffffffff)
    DexReader(patched)
    return bytes(patched), {'method': TARGET, 'code_item': code,
                           'ui_behavior': 'Samsung reduce-transparency fallback always enabled'}


def patch_opaque_apk(raw):
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError('expected the validated face-nullguard SystemUI APK')
    return patch_apk(raw, dex_patcher=patch_opacity_dex)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error('refusing to overwrite output')
    patched, receipt = patch_opaque_apk(args.source.read_bytes())
    with args.output.open('xb') as stream:
        stream.write(patched)
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
