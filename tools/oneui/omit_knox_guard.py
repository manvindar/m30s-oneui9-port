#!/usr/bin/env python3
"""Omit only the A266B donor's KnoxGuardSeService startup; never change lock data.

The existing non-factory conditional becomes a same-width goto/16 to its original
target, after the Knox Guard registration block. Other services remain intact.
Usage: omit_knox_guard.py IN.jar OUT.jar
"""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import zipfile
import zlib

STARTUP = re.compile(
    rb'\x71\x00(?P<factory>.{2})\x00\x00\x0a(?P<result>.)'
    rb'\x39(?P=result)(?P<distance>.{2})\x1b(?P=result)(?P<label>.{4})'
    rb'\x6e\x20(?P<trace>.{2})(?P<trace_regs>.{2})'
    rb'\x1b(?P=result)(?P<service>.{4})\x22(?P<instance>.)(?P<service_type>.{2})'
    rb'\x70\x20(?P<constructor>.{2})(?P<constructor_regs>.{2})'
    rb'\x71\x20(?P<registration>.{2})(?P<registration_regs>.{2})', re.DOTALL)
SERVICE = 'Lcom/samsung/android/knoxguard/service/KnoxGuardSeService;'


def dex_headers(raw):
    headers = []
    position = 0
    while position < len(raw):
        if position + 120 > len(raw) or raw[position:position + 8] != b'dex\n041\0':
            raise ValueError('expected a complete DEX 041 container')
        length, header_size, endian = struct.unpack_from('<III', raw, position + 0x20)
        container_size, header_offset = struct.unpack_from('<II', raw, position + 0x70)
        if (header_size != 120 or endian != 0x12345678 or length < 120
                or position + length > len(raw) or container_size != len(raw) or header_offset != position):
            raise ValueError('invalid DEX 041 header or bounds')
        if raw[position + 12:position + 32] != hashlib.sha1(raw[position + 32:position + length]).digest():
            raise ValueError('invalid input DEX signature')
        if struct.unpack_from('<I', raw, position + 8)[0] != (zlib.adler32(raw[position + 12:position + length]) & 0xffffffff):
            raise ValueError('invalid input DEX checksum')
        headers.append(position)
        position += length
    if not headers:
        raise ValueError('empty DEX container')
    return headers


def table_entry(raw, header, field, index, stride):
    count, offset = struct.unpack_from('<II', raw, header + field)
    if not 0 <= index < count or offset < 120 or offset + count * stride > len(raw):
        raise ValueError('DEX table index or bounds')
    return offset + index * stride


def string_value(raw, header, index):
    entry = table_entry(raw, header, 0x38, index, 4)
    position = struct.unpack_from('<I', raw, entry)[0]
    for unused in range(5):
        if position >= len(raw):
            raise ValueError('DEX string bounds')
        value = raw[position]
        position += 1
        if not value & 0x80:
            break
    else:
        raise ValueError('invalid DEX string length')
    end = raw.find(b'\0', position)
    if end < 0:
        raise ValueError('unterminated DEX string')
    return bytes(raw[position:end]).decode('ascii')


def type_name(raw, header, index):
    entry = table_entry(raw, header, 0x40, index, 4)
    return string_value(raw, header, struct.unpack_from('<I', raw, entry)[0])


def method_name(raw, header, index):
    entry = table_entry(raw, header, 0x58, index, 8)
    owner, prototype, name = struct.unpack_from('<HHI', raw, entry)
    prototype = table_entry(raw, header, 0x48, prototype, 12)
    result, parameters = struct.unpack_from('<II', raw, prototype + 4)
    arguments = []
    if parameters:
        if parameters + 4 > len(raw):
            raise ValueError('DEX parameter-list bounds')
        count = struct.unpack_from('<I', raw, parameters)[0]
        if parameters + 4 + count * 2 > len(raw):
            raise ValueError('DEX parameter-list bounds')
        arguments = [type_name(raw, header, struct.unpack_from('<H', raw, parameters + 4 + index * 2)[0])
                     for index in range(count)]
    return type_name(raw, header, owner) + '.' + string_value(raw, header, name) + '(' + ''.join(arguments) + ')' + type_name(raw, header, result)


def omit_startup(raw):
    headers = dex_headers(raw)
    sites = []
    for match in STARTUP.finditer(raw):
        header = max(offset for offset in headers if offset <= match.start())
        end = header + struct.unpack_from('<I', raw, header + 0x20)[0]
        branch = match.start() + 8
        distance = struct.unpack('<h', match.group('distance'))[0]
        target = branch + distance * 2
        result, instance = match.group('result')[0], match.group('instance')[0]
        if (match.start() % 2 or match.end() > end or result > 15 or instance > 15
                or distance <= 0 or target < match.end() or target + 6 > end):
            continue
        try:
            resolved = {name: method_name(raw, header, struct.unpack('<H', match.group(name))[0])
                        for name in ('factory', 'trace', 'constructor', 'registration')}
            if resolved != {
                    'factory': 'Landroid/os/FactoryTest;.isFactoryBinary()Z',
                    'trace': 'Lcom/android/server/utils/TimingsTraceAndSlog;.traceBegin(Ljava/lang/String;)V',
                    'constructor': SERVICE + '.<init>(Landroid/content/Context;)V',
                    'registration': 'Landroid/os/ServiceManager;.addService(Ljava/lang/String;Landroid/os/IBinder;)V'}:
                continue
            if (string_value(raw, header, struct.unpack('<I', match.group('label'))[0]) != 'StartKnoxGuard'
                    or string_value(raw, header, struct.unpack('<I', match.group('service'))[0]) != 'knoxguard_service'
                    or type_name(raw, header, struct.unpack('<H', match.group('service_type'))[0]) != SERVICE
                    or raw[target:target + 2] != bytes([0x1b, result])
                    or string_value(raw, header, struct.unpack_from('<I', raw, target + 2)[0]) != 'StartConnectivityService'):
                continue
            trace_registers = struct.unpack('<H', match.group('trace_regs'))[0]
            constructor_registers = struct.unpack('<H', match.group('constructor_regs'))[0]
            if (trace_registers > 255 or trace_registers >> 4 != result
                    or constructor_registers > 255 or (constructor_registers & 15) != instance
                    or struct.unpack('<H', match.group('registration_regs'))[0] != (result | instance << 4)):
                continue
        except (ValueError, struct.error):
            continue
        sites.append((header, branch))
    if len(sites) != 1:
        raise ValueError(f'expected exactly one donor Knox Guard startup site, found {len(sites)}')
    header, branch = sites[0]
    raw[branch:branch + 2] = b'\x29\x00'
    end = header + struct.unpack_from('<I', raw, header + 0x20)[0]
    raw[header + 12:header + 32] = hashlib.sha1(raw[header + 32:end]).digest()
    struct.pack_into('<I', raw, header + 8, zlib.adler32(raw[header + 12:end]) & 0xffffffff)
    dex_headers(raw)
    return branch


def patch_jar(source, output):
    if Path(source).resolve() == Path(output).resolve() or Path(output).exists():
        raise ValueError('output must be a new path, distinct from the input')
    with zipfile.ZipFile(source) as archive:
        if archive.namelist().count('classes.dex') != 1:
            raise ValueError('expected exactly one classes.dex entry')
        raw = bytearray(archive.read('classes.dex'))
        branch = omit_startup(raw)
        with zipfile.ZipFile(output, 'x') as patched:
            patched.comment = archive.comment
            for member in archive.infolist():
                patched.writestr(member, bytes(raw) if member.filename == 'classes.dex' else archive.read(member))
    return branch


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    arguments = parser.parse_args()
    try:
        branch = patch_jar(arguments.source, arguments.output)
    except (ValueError, OSError, zipfile.BadZipFile) as error:
        parser.exit(1, f'Knox Guard omission refused: {error}\n')
    print(f'omitted donor Knox Guard startup at {branch:#x}; wrote {arguments.output}; user/secure state untouched')
