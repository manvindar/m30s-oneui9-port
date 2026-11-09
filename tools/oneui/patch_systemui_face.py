#!/usr/bin/env python3
"""Patch only the verified donor's missing-FaceManager SystemUI crash.

The modified APK is not validly Samsung-signed. It is only for this owner's
controlled system image and its existing trusted-directory certificate scan.
No framework, authentication service or signature-verification policy changes.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import zipfile
import zlib

DONOR_SHA256 = '4b15669568ff1675aacb1651c0bb4bcff8ced69b1ab252d78b082b937518a9c4'
OWNER = 'Lcom/android/keyguard/KeyguardUpdateMonitor;'
TARGET = OWNER + '.isFaceClass3()Z'
APK_MAGIC = b'APK Sig Block 42'


class DexReader:
    def __init__(self, raw):
        self.raw = raw
        if len(raw) < 112 or raw[:8] != b'dex\n039\0':
            raise ValueError('expected the donor SystemUI DEX 039 format')
        if struct.unpack_from('<III', raw, 0x20) != (len(raw), 112, 0x12345678):
            raise ValueError('invalid DEX header or bounds')
        if raw[12:32] != hashlib.sha1(raw[32:]).digest():
            raise ValueError('invalid DEX SHA-1')
        if struct.unpack_from('<I', raw, 8)[0] != zlib.adler32(raw[12:]) & 0xffffffff:
            raise ValueError('invalid DEX Adler-32')

    def bounds(self, offset, length):
        if offset < 112 or length < 0 or offset + length > len(self.raw):
            raise ValueError('DEX data bounds')

    def table(self, field, stride):
        count, offset = struct.unpack_from('<II', self.raw, field)
        if count:
            self.bounds(offset, count * stride)
        elif offset:
            raise ValueError('empty DEX table has an offset')
        return count, offset

    def entry(self, field, index, stride):
        count, offset = self.table(field, stride)
        if not 0 <= index < count:
            raise ValueError('DEX table index')
        return offset + index * stride

    def uleb(self, offset):
        value = 0
        for shift in range(0, 35, 7):
            self.bounds(offset, 1)
            encoded = self.raw[offset]
            offset += 1
            if shift == 28 and encoded > 15:
                raise ValueError('invalid DEX ULEB128')
            value |= (encoded & 127) << shift
            if not encoded & 128:
                return value, offset
        raise ValueError('invalid DEX ULEB128')

    def string_bytes(self, index):
        offset = struct.unpack_from('<I', self.raw, self.entry(0x38, index, 4))[0]
        unused_length, offset = self.uleb(offset)
        end = self.raw.find(b'\0', offset)
        if end < 0:
            raise ValueError('unterminated DEX string')
        return self.raw[offset:end]

    def string(self, index):
        return self.string_bytes(index).decode('ascii')

    def type_name(self, index):
        index = struct.unpack_from('<I', self.raw, self.entry(0x40, index, 4))[0]
        return self.string(index)

    def method_descriptor(self, index):
        owner, prototype, name = struct.unpack_from('<HHI', self.raw, self.entry(0x58, index, 8))
        prototype = self.entry(0x48, prototype, 12)
        result, parameters = struct.unpack_from('<II', self.raw, prototype + 4)
        arguments = []
        if parameters:
            self.bounds(parameters, 4)
            count = struct.unpack_from('<I', self.raw, parameters)[0]
            self.bounds(parameters + 4, count * 2)
            arguments = [self.type_name(struct.unpack_from('<H', self.raw, parameters + 4 + index * 2)[0])
                         for index in range(count)]
        return self.type_name(owner) + '.' + self.string(name) + '(' + ''.join(arguments) + ')' + self.type_name(result)

    def field_descriptor(self, index):
        owner, field_type, name = struct.unpack_from('<HHI', self.raw, self.entry(0x50, index, 8))
        return self.type_name(owner) + '.' + self.string(name) + ':' + self.type_name(field_type)

    def target_methods(self):
        found = []
        count, offset = self.table(0x60, 32)
        method_count, unused_offset = self.table(0x58, 8)
        field_count, unused_offset = self.table(0x50, 8)
        for class_index in range(count):
            definition = offset + class_index * 32
            type_index = struct.unpack_from('<I', self.raw, definition)[0]
            string_index = struct.unpack_from('<I', self.raw, self.entry(0x40, type_index, 4))[0]
            if self.string_bytes(string_index) != OWNER.encode('ascii'):
                continue
            position = struct.unpack_from('<I', self.raw, definition + 24)[0]
            if not position:
                raise ValueError('target class has no class data')
            counts = []
            for unused in range(4):
                value, position = self.uleb(position)
                counts.append(value)
            if sum(counts[:2]) > field_count or sum(counts[2:]) > method_count:
                raise ValueError('invalid encoded-member counts')
            for member_count in counts[:2]:
                field_index = 0
                for unused in range(member_count):
                    difference, position = self.uleb(position)
                    field_index += difference
                    self.entry(0x50, field_index, 8)
                    unused_access, position = self.uleb(position)
            class_targets = []
            for member_count in counts[2:]:
                method_index = 0
                for unused in range(member_count):
                    difference, position = self.uleb(position)
                    method_index += difference
                    entry = self.entry(0x58, method_index, 8)
                    access, position = self.uleb(position)
                    code, position = self.uleb(position)
                    name_index = struct.unpack_from('<I', self.raw, entry + 4)[0]
                    if self.string_bytes(name_index) != b'isFaceClass3':
                        continue
                    if self.method_descriptor(method_index) != TARGET or access != 1:
                        raise ValueError('target method signature/access changed')
                    self.bounds(code, 16)
                    if code % 4:
                        raise ValueError('unaligned target code item')
                    class_targets.append(code)
            if len(class_targets) != 1:
                raise ValueError('target method absent or ambiguous in declaring class')
            found.extend(class_targets)
        if len(found) > 1:
            raise ValueError('duplicate target classes')
        return found


def patch_dex(raw):
    reader = DexReader(raw)
    targets = reader.target_methods()
    if not targets:
        return raw, None
    code = targets[0]
    if struct.unpack_from('<HHHHII', raw, code) != (5, 1, 2, 0, 0, 37):
        raise ValueError('target code-item dimensions/debug information changed')
    start = code + 16
    reader.bounds(start, 74)
    words = struct.unpack_from('<37H', raw, start)
    dynamic = {1, 4, 8, 10, 12, 15, 18, 22, 24, 27}
    expected = [0x4054, 0, 0x1112, 0x206e, 0, 0x10, 0x000a,
                0x0222, 0, 0x031a, 0, 0x2070, 0, 0x32,
                0x206e, 0, 2, 0x106e, 0, 2, 0x020c,
                0x031a, 0, 0x2071, 0, 0x23, 0x106e, 0, 4,
                0x040a, 0x0438, 5, 0x1033, 3, 0x010f, 0x0412, 0x040f]
    if any(value != expected[index] for index, value in enumerate(words) if index not in dynamic):
        raise ValueError('target instruction shape changed or already patched')
    if reader.field_descriptor(words[1]) != OWNER + '.mFaceManager:Landroid/hardware/face/FaceManager;':
        raise ValueError('target does not read the expected face manager')
    calls = {
        4: 'Landroid/hardware/face/FaceManager;.semGetSecurityLevel(Z)I',
        12: 'Ljava/lang/StringBuilder;.<init>(Ljava/lang/String;)V',
        15: 'Ljava/lang/StringBuilder;.append(I)Ljava/lang/StringBuilder;',
        18: 'Ljava/lang/StringBuilder;.toString()Ljava/lang/String;',
        24: 'Landroid/util/Log;.d(Ljava/lang/String;Ljava/lang/String;)I',
        27: OWNER + '.isFaceSupported()Z',
    }
    if any(reader.method_descriptor(words[index]) != wanted for index, wanted in calls.items()):
        raise ValueError('target call identity changed')
    if (reader.type_name(words[8]) != 'Ljava/lang/StringBuilder;'
            or reader.string(words[10]) != 'faceSecurityLevel : '
            or reader.string(words[22]) != 'KeyguardUpdateMonitor'):
        raise ValueError('target type/logging identity changed')
    body = raw[start:start + 4] + bytes.fromhex('38002100') + raw[start + 4:start + 60]
    body += bytes.fromhex('331003000f0412040f04')
    if len(body) != 74:
        raise ValueError('internal code-width mismatch')
    patched = bytearray(raw)
    patched[start:start + 74] = body
    patched[12:32] = hashlib.sha1(patched[32:]).digest()
    struct.pack_into('<I', patched, 8, zlib.adler32(patched[12:]) & 0xffffffff)
    DexReader(patched)
    return bytes(patched), {'method': TARGET, 'code_item': code, 'instructions_start': start}


def apk_directory(raw):
    end = raw.rfind(b'PK\x05\x06', max(0, len(raw) - 65557))
    if end < 0 or end + 22 > len(raw):
        raise ValueError('APK end-of-central-directory missing')
    disk, directory_disk, disk_count, count, length, offset, comment = struct.unpack_from('<4H2IH', raw, end + 4)
    if disk or directory_disk or disk_count != count or count == 65535 or end + 22 + comment != len(raw):
        raise ValueError('unsupported APK multi-disk/ZIP64/end structure')
    if offset + length != end or offset < 24 or raw[offset - 16:offset] != APK_MAGIC:
        raise ValueError('APK signing block missing or directory bounds changed')
    size = struct.unpack_from('<Q', raw, offset - 24)[0]
    block_start = offset - size - 8
    if size < 24 or block_start < 0 or struct.unpack_from('<Q', raw, block_start)[0] != size:
        raise ValueError('invalid APK signing-block bounds')
    position = block_start + 8
    identifiers = []
    while position < offset - 24:
        if position + 8 > offset - 24:
            raise ValueError('truncated APK signing pair')
        pair_length = struct.unpack_from('<Q', raw, position)[0]
        position += 8
        if pair_length < 4 or position + pair_length > offset - 24:
            raise ValueError('invalid APK signing pair')
        identifiers.append(struct.unpack_from('<I', raw, position)[0])
        position += pair_length
    if position != offset - 24 or 0xf05368c0 not in identifiers:
        raise ValueError('expected the original v3 signing block')
    entries = {}
    position = offset
    for unused in range(count):
        if position + 46 > end or raw[position:position + 4] != b'PK\x01\x02':
            raise ValueError('invalid APK directory entry')
        name_length, extra_length, comment_length = struct.unpack_from('<3H', raw, position + 28)
        entry_end = position + 46 + name_length + extra_length + comment_length
        if entry_end > end:
            raise ValueError('APK directory entry bounds')
        name = raw[position + 46:position + 46 + name_length].decode('utf-8')
        if name in entries:
            raise ValueError('duplicate APK member')
        entries[name] = position
        position = entry_end
    if position != end:
        raise ValueError('APK directory size/count mismatch')
    return entries, raw[block_start:offset], block_start


def patch_apk(raw, dex_patcher=None):
    dex_patcher = patch_dex if dex_patcher is None else dex_patcher
    entries, signing_block, block_start = apk_directory(raw)
    targets = []
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        if len(members) != len(entries) or archive.testzip() is not None:
            raise ValueError('APK member inventory/CRC mismatch')
        for member in members:
            if not (member.filename.startswith('classes') and member.filename.endswith('.dex')):
                continue
            if member.compress_type != zipfile.ZIP_STORED or member.flag_bits & 0x49:
                raise ValueError('DEX must be stored without encryption or data descriptors')
            original_dex = archive.read(member)
            patched_dex, receipt = dex_patcher(original_dex)
            if receipt is not None:
                targets.append((member, patched_dex, receipt))
    if len(targets) != 1:
        raise ValueError('SystemUI classification method absent or ambiguous across DEX members')
    member, patched_dex, receipt = targets[0]
    local = member.header_offset
    if local < 0 or local + 30 > block_start or raw[local:local + 4] != b'PK\x03\x04':
        raise ValueError('APK local-header bounds')
    flags, compression = struct.unpack_from('<HH', raw, local + 6)
    crc, compressed_size, size, name_length, extra_length = struct.unpack_from('<IIIHH', raw, local + 14)
    payload = local + 30 + name_length + extra_length
    central = entries[member.filename]
    if (flags != member.flag_bits or compression or compressed_size != size
            or size != len(patched_dex) or crc != member.CRC or payload + size > block_start
            or raw[local + 30:local + 30 + name_length].decode('utf-8') != member.filename
            or struct.unpack_from('<I', raw, central + 42)[0] != local):
        raise ValueError('APK local/central metadata mismatch')
    patched = bytearray(raw)
    patched[payload:payload + size] = patched_dex
    crc = zlib.crc32(patched_dex) & 0xffffffff
    struct.pack_into('<I', patched, local + 14, crc)
    struct.pack_into('<I', patched, central + 16, crc)
    unused_entries, new_signing_block, unused_start = apk_directory(patched)
    if signing_block != new_signing_block or len(patched) != len(raw):
        raise ValueError('APK signing block or layout changed')
    with zipfile.ZipFile(io.BytesIO(patched)) as archive:
        if archive.testzip() is not None:
            raise ValueError('patched APK CRC mismatch')
    receipt.update(dex=member.filename, source_sha256=hashlib.sha256(raw).hexdigest(),
                   output_sha256=hashlib.sha256(patched).hexdigest(),
                   signing_block_sha256=hashlib.sha256(signing_block).hexdigest())
    return bytes(patched), receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--apksigner', required=True, type=Path)
    arguments = parser.parse_args()
    temporary_path = None
    try:
        if arguments.output.exists() or arguments.output.is_symlink():
            raise ValueError('refusing to overwrite an output APK')
        raw = arguments.source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != DONOR_SHA256:
            raise ValueError('input is not the previously verified original donor SystemUI APK')
        verified = subprocess.run([str(arguments.apksigner), 'verify', str(arguments.source)],
                                  capture_output=True, text=True)
        if verified.returncode:
            raise ValueError('original donor full-signature verification failed: ' + verified.stderr[-1000:])
        patched, receipt = patch_apk(raw)
        with tempfile.NamedTemporaryFile(dir=arguments.output.parent, suffix='.apk', delete=False) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(patched)
        checked = subprocess.run([str(arguments.apksigner), 'verify', str(temporary_path)],
                                 capture_output=True, text=True)
        if not checked.returncode:
            raise ValueError('modified APK unexpectedly passes normal full-signature verification')
        os.link(temporary_path, arguments.output)
        receipt['normal_full_signature'] = 'invalid, expected for modified contents'
        receipt['original_certificate_metadata'] = 'unchanged; controlled system-image use only'
        print(json.dumps(receipt, sort_keys=True))
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, str(error) + '\n')
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
