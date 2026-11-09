#!/usr/bin/env python3
"""Bounded host regression checks; proprietary donor input is optional."""
import argparse
import ast
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
DONOR = None
CODE_ITEM = 0x1000


def uleb(value):
    encoded = bytearray()
    while value >= 128:
        encoded.append((value & 127) | 128)
        value >>= 7
    encoded.append(value)
    return bytes(encoded)


def seal(raw):
    raw[12:32] = hashlib.sha1(raw[32:]).digest()
    struct.pack_into('<I', raw, 8, zlib.adler32(raw[12:]) & 0xffffffff)
    return bytes(raw)


def fixture():
    strings = [
        'Lcom/android/keyguard/KeyguardUpdateMonitor;',
        'Landroid/hardware/face/FaceManager;', 'Ljava/lang/StringBuilder;',
        'Ljava/lang/String;', 'Landroid/util/Log;', 'Z', 'I', 'V',
        'isFaceClass3', 'mFaceManager', 'semGetSecurityLevel', '<init>',
        'append', 'toString', 'd', 'isFaceSupported',
        'faceSecurityLevel : ', 'KeyguardUpdateMonitor', 'IZ', 'VL', 'LI', 'L', 'ILL',
    ]
    raw = bytearray(8192)
    raw[:8] = b'dex\n039\0'
    struct.pack_into('<III', raw, 0x20, len(raw), 112, 0x12345678)
    for field, count, offset in [(0x38, len(strings), 0x80), (0x40, 8, 0x100),
                                  (0x48, 6, 0x140), (0x50, 1, 0x190),
                                  (0x58, 7, 0x1a0), (0x60, 1, 0x200)]:
        struct.pack_into('<II', raw, field, count, offset)
    cursor = 0x300
    for index, text in enumerate(strings):
        struct.pack_into('<I', raw, 0x80 + index * 4, cursor)
        encoded = uleb(len(text)) + text.encode('ascii') + b'\0'
        raw[cursor:cursor + len(encoded)] = encoded
        cursor += len(encoded)
    for index in range(8):
        struct.pack_into('<I', raw, 0x100 + index * 4, index)
    parameters = [(0x2a0, [5]), (0x2a8, [3]), (0x2b0, [6]), (0x2b8, [3, 3])]
    for offset, arguments in parameters:
        struct.pack_into('<I', raw, offset, len(arguments))
        for index, argument in enumerate(arguments):
            struct.pack_into('<H', raw, offset + 4 + index * 2, argument)
    prototypes = [(5, 5, 0), (18, 6, 0x2a0), (19, 7, 0x2a8),
                  (20, 2, 0x2b0), (21, 3, 0), (22, 6, 0x2b8)]
    for index, prototype in enumerate(prototypes):
        struct.pack_into('<III', raw, 0x140 + index * 12, *prototype)
    struct.pack_into('<HHI', raw, 0x190, 0, 1, 9)
    methods = [(0, 0, 8), (1, 1, 10), (2, 2, 11), (2, 3, 12),
               (2, 4, 13), (4, 5, 14), (0, 0, 15)]
    for index, method in enumerate(methods):
        struct.pack_into('<HHI', raw, 0x1a0 + index * 8, *method)
    struct.pack_into('<8I', raw, 0x200, 0, 1, 0xffffffff, 0, 0xffffffff, 0, 0x280, 0)
    class_data = b'\0\x01\0\x01\0\x02\0\x01' + uleb(CODE_ITEM)
    raw[0x280:0x280 + len(class_data)] = class_data
    struct.pack_into('<HHHHII', raw, CODE_ITEM, 5, 1, 2, 0, 0, 37)
    instructions = [0x4054, 0, 0x1112, 0x206e, 1, 0x10, 0x000a,
                    0x0222, 2, 0x031a, 16, 0x2070, 2, 0x32,
                    0x206e, 3, 2, 0x106e, 4, 2, 0x020c,
                    0x031a, 17, 0x2071, 5, 0x23, 0x106e, 6, 4,
                    0x040a, 0x0438, 5, 0x1033, 3, 0x010f, 0x0412, 0x040f]
    struct.pack_into('<37H', raw, CODE_ITEM + 16, *instructions)
    return seal(raw)


def apk_fixture(dex_members=None, compression=zipfile.ZIP_STORED):
    if dex_members is None:
        dex_members = [('classes.dex', fixture())]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr('AndroidManifest.xml', b'unchanged manifest')
        archive.writestr('resources.arsc', b'unchanged resources')
        for name, content in dex_members:
            archive.writestr(name, content, compress_type=compression)
    original = buffer.getvalue()
    end = original.rfind(b'PK\x05\x06')
    directory = struct.unpack_from('<I', original, end + 16)[0]
    metadata = b'structural fixture, not a valid cryptographic signature'
    pair = struct.pack('<QI', len(metadata) + 4, 0xf05368c0) + metadata
    size = len(pair) + 24
    block = struct.pack('<Q', size) + pair + struct.pack('<Q', size) + b'APK Sig Block 42'
    combined = bytearray(original[:directory] + block + original[directory:])
    struct.pack_into('<I', combined, end + len(block) + 16, directory + len(block))
    return bytes(combined)


def replay(module, raw, code_item, manager_present, level, supported):
    reader = module.DexReader(raw)
    words = struct.unpack_from('<37H', raw, code_item + 16)
    registers = [None, None, None, None, 'monitor']
    calls = []
    result = None
    position = 0
    for unused in range(100):
        instruction = words[position]
        opcode, argument = instruction & 255, instruction >> 8
        if opcode == 0x54:
            registers[argument & 15] = 'face' if manager_present else None
            position += 2
        elif opcode == 0x12:
            registers[argument & 15] = argument >> 4
            position += 1
        elif opcode in (0x0a, 0x0c):
            registers[argument] = result
            position += 1
        elif opcode == 0x22:
            registers[argument] = []
            position += 2
        elif opcode == 0x1a:
            registers[argument] = reader.string(words[position + 1])
            position += 2
        elif opcode in (0x6e, 0x70, 0x71):
            descriptor = reader.method_descriptor(words[position + 1])
            count = argument >> 4
            encoded_registers = words[position + 2]
            arguments = [registers[(encoded_registers >> (index * 4)) & 15] for index in range(count)]
            if '.semGetSecurityLevel' in descriptor:
                if arguments[0] is None:
                    raise RuntimeError('original null FaceManager dereference')
                calls.append(('security', arguments[1]))
                result = level
            elif '.<init>' in descriptor:
                arguments[0].append(arguments[1])
                result = None
            elif '.append' in descriptor:
                arguments[0].append(str(arguments[1]))
                result = arguments[0]
            elif '.toString' in descriptor:
                result = ''.join(arguments[0])
            elif descriptor.startswith('Landroid/util/Log;'):
                calls.append(('log', *arguments))
                result = 0
            elif '.isFaceSupported' in descriptor:
                calls.append(('supported',))
                result = int(supported)
            else:
                raise AssertionError('unexpected replay call: ' + descriptor)
            position += 3
        elif opcode == 0x38:
            distance = struct.unpack('<h', struct.pack('<H', words[position + 1]))[0]
            position += distance if registers[argument] in (None, 0) else 2
        elif opcode == 0x33:
            distance = struct.unpack('<h', struct.pack('<H', words[position + 1]))[0]
            position += distance if registers[argument & 15] != registers[argument >> 4] else 2
        elif opcode == 0x0f:
            return registers[argument], calls
        else:
            raise AssertionError(f'unexpected replay opcode {opcode:#x}')
    raise AssertionError('replay did not return within its bound')


class PatchTests(unittest.TestCase):
    def setUp(self):
        source = HERE / 'patch_systemui_face.py'
        self.assertTrue(source.exists(), 'SystemUI-only face null guard is not implemented')
        specification = importlib.util.spec_from_file_location('patch_systemui_face', source)
        self.module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(self.module)

    def test_same_width_guard_and_only_owned_ranges_change(self):
        original = fixture()
        patched, receipt = self.module.patch_dex(original)
        self.assertEqual(receipt['code_item'], CODE_ITEM)
        self.assertEqual(len(patched), len(original))
        self.assertEqual(struct.unpack_from('<HHHHII', patched, CODE_ITEM), (5, 1, 2, 0, 0, 37))
        self.assertEqual(patched[CODE_ITEM + 20:CODE_ITEM + 24], bytes.fromhex('38002100'))
        self.assertEqual(patched[CODE_ITEM + 16 + 64:CODE_ITEM + 16 + 74],
                         bytes.fromhex('331003000f0412040f04'))
        allowed = set(range(8, 32)) | set(range(CODE_ITEM + 16, CODE_ITEM + 90))
        self.assertTrue(all(index in allowed for index, pair in enumerate(zip(original, patched))
                            if pair[0] != pair[1]))
        self.assertEqual(patched[12:32], hashlib.sha1(patched[32:]).digest())
        self.assertEqual(struct.unpack_from('<I', patched, 8)[0], zlib.adler32(patched[12:]) & 0xffffffff)

    def test_changed_field_or_call_is_rejected(self):
        for relative_offset in [0, 2, 8, 18, 54, 62]:
            with self.subTest(relative_offset=relative_offset):
                raw = bytearray(fixture())
                raw[CODE_ITEM + 16 + relative_offset] ^= 1
                with self.assertRaises(ValueError):
                    self.module.patch_dex(seal(raw))

    def test_invalid_checksum_is_rejected(self):
        raw = bytearray(fixture())
        raw[-1] ^= 1
        with self.assertRaises(ValueError):
            self.module.patch_dex(bytes(raw))

    def test_second_application_is_rejected(self):
        patched, receipt = self.module.patch_dex(fixture())
        with self.assertRaises(ValueError):
            self.module.patch_dex(patched)


    def test_null_returns_false_without_face_or_logging_calls(self):
        original = fixture()
        with self.assertRaisesRegex(RuntimeError, 'null FaceManager'):
            replay(self.module, original, CODE_ITEM, False, 1, True)
        patched, receipt = self.module.patch_dex(original)
        self.assertEqual(replay(self.module, patched, CODE_ITEM, False, 1, True), (0, []))

    def test_non_null_boolean_and_call_order_are_equivalent(self):
        original = fixture()
        patched, receipt = self.module.patch_dex(original)
        for level in [-1, 0, 1, 2, 3, 100]:
            for supported in [False, True]:
                with self.subTest(level=level, supported=supported):
                    before = replay(self.module, original, CODE_ITEM, True, level, supported)
                    after = replay(self.module, patched, CODE_ITEM, True, level, supported)
                    self.assertEqual(after, before)
                    self.assertEqual(after[0], int(level == 1 and supported))

    def test_changed_method_metadata_is_rejected(self):
        raw = bytearray(fixture())
        struct.pack_into('<H', raw, 0x1a0 + 8, 4)
        with self.assertRaises(ValueError):
            self.module.patch_dex(seal(raw))

    def test_duplicate_class_or_changed_code_header_is_rejected(self):
        raw = bytearray(fixture())
        raw[0x220:0x240] = raw[0x200:0x220]
        struct.pack_into('<I', raw, 0x60, 2)
        with self.assertRaises(ValueError):
            self.module.patch_dex(seal(raw))
        for relative_offset in [0, 2, 4, 6, 8, 12]:
            with self.subTest(relative_offset=relative_offset):
                raw = bytearray(fixture())
                raw[CODE_ITEM + relative_offset] ^= 1
                with self.assertRaises(ValueError):
                    self.module.patch_dex(seal(raw))

    def test_stored_apk_crc_layout_and_signing_metadata_are_preserved(self):
        original = apk_fixture()
        patched, receipt = self.module.patch_apk(original)
        self.assertEqual(len(patched), len(original))
        before_directory, before_block, unused_start = self.module.apk_directory(original)
        after_directory, after_block, unused_start = self.module.apk_directory(patched)
        self.assertEqual(before_block, after_block)
        self.assertEqual(before_directory, after_directory)
        with zipfile.ZipFile(io.BytesIO(original)) as before, zipfile.ZipFile(io.BytesIO(patched)) as after:
            self.assertIsNone(after.testzip())
            for member in before.infolist():
                updated = after.getinfo(member.filename)
                self.assertEqual(member.header_offset, updated.header_offset)
                self.assertEqual(member.compress_size, updated.compress_size)
                self.assertEqual(member.extra, updated.extra)
                if member.filename != 'classes.dex':
                    self.assertEqual(before.read(member), after.read(member.filename))
            member = before.getinfo('classes.dex')
            name_length, extra_length = struct.unpack_from('<HH', original, member.header_offset + 26)
            payload = member.header_offset + 30 + name_length + extra_length
            allowed = set(range(payload + 8, payload + 32))
            allowed.update(range(payload + CODE_ITEM + 16, payload + CODE_ITEM + 90))
            allowed.update(range(member.header_offset + 14, member.header_offset + 18))
            central = before_directory['classes.dex']
            allowed.update(range(central + 16, central + 20))
            self.assertTrue(all(index in allowed for index, pair in enumerate(zip(original, patched))
                                if pair[0] != pair[1]))

    def test_missing_duplicate_or_compressed_apk_target_is_rejected(self):
        absent = bytearray(fixture())
        struct.pack_into('<I', absent, 0x100, 1)
        cases = [apk_fixture([('classes.dex', seal(absent))]),
                 apk_fixture([('classes.dex', fixture()), ('classes2.dex', fixture())]),
                 apk_fixture(compression=zipfile.ZIP_DEFLATED)]
        for original in cases:
            with self.subTest(size=len(original)):
                with self.assertRaises(ValueError):
                    self.module.patch_apk(original)

    def test_cli_rejects_unverified_input_without_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'input.apk'
            output = Path(directory) / 'output.apk'
            source.write_bytes(apk_fixture())
            result = subprocess.run([sys.executable, '-I', str(HERE / 'patch_systemui_face.py'),
                                     str(source), str(output), '--apksigner', '/nonexistent/apksigner'],
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('previously verified original donor', result.stderr)
            self.assertFalse(output.exists())

    def builder_branch(self):
        tree = ast.parse((HERE / 'build_oneui_port.py').read_text())
        branches = [node for node in tree.body if isinstance(node, ast.If)
                    and isinstance(node.test, ast.Attribute) and node.test.attr == 'systemui_face_nullguard']
        self.assertEqual(len(branches), 1, 'default-off SystemUI builder option is missing')
        return tree, branches[0]

    def test_builder_default_off_has_no_actions(self):
        tree, branch = self.builder_branch()
        flag_calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and node.args
                      and isinstance(node.args[0], ast.Constant)
                      and node.args[0].value == '--systemui-face-nullguard']
        self.assertEqual(len(flag_calls), 1)
        keywords = {keyword.arg: ast.literal_eval(keyword.value) for keyword in flag_calls[0].keywords}
        self.assertEqual(keywords['action'], 'store_true')
        self.assertFalse(keywords.get('default', False))
        exec(compile(ast.Module(body=[branch], type_ignores=[]), '<builder-default>', 'exec'),
             {'a': SimpleNamespace(systemui_face_nullguard=False)})

    def test_builder_changes_only_systemui_and_its_preoptimization(self):
        unused_tree, branch = self.builder_branch()
        replacements = []
        calls = []
        commands = []
        environment = {
            'a': SimpleNamespace(systemui_face_nullguard=True, opaque_systemui=False), 'os': os,
            'HERE': '/oneui', 'BT': '/sdk', 'cmds': commands,
            'exists': lambda path: True, 'cat': lambda path: b'original APK',
            'tmpf': lambda name, content: '/work/' + name, 'wp': lambda name: '/work/' + name,
            'py': lambda *arguments: calls.append(arguments),
            'replace': lambda destination, source: replacements.append((destination, source)),
        }
        exec(compile(ast.Module(body=[branch], type_ignores=[]), '<builder-enabled>', 'exec'), environment)
        self.assertEqual(replacements, [('/system/system_ext/priv-app/SystemUI/SystemUI.apk',
                                         '/work/SystemUI.face-nullguard.apk')])
        self.assertEqual(calls, [('/oneui/patch_systemui_face.py', '/work/SystemUI.orig.apk',
                                 '/work/SystemUI.face-nullguard.apk', '--apksigner', '/sdk/apksigner')])
        self.assertEqual(commands, ['rm /system/system_ext/priv-app/SystemUI/oat/arm64/SystemUI.' + extension
                                    for extension in ['art', 'odex', 'vdex']])

    def test_private_donor_target_and_non_null_equivalence(self):
        if DONOR is None:
            self.skipTest('private donor not supplied')
        original = DONOR.read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(), self.module.DONOR_SHA256)
        patched, receipt = self.module.patch_apk(original)
        self.assertEqual(DONOR.read_bytes(), original)
        with zipfile.ZipFile(io.BytesIO(original)) as before, zipfile.ZipFile(io.BytesIO(patched)) as after:
            for name in before.namelist():
                if name != receipt['dex']:
                    self.assertEqual(before.read(name), after.read(name))
            original_dex = before.read(receipt['dex'])
            patched_dex = after.read(receipt['dex'])
        code = receipt['code_item']
        self.assertEqual(replay(self.module, patched_dex, code, False, 1, True), (0, []))
        for level in [-1, 0, 1, 2, 3]:
            for supported in [False, True]:
                self.assertEqual(replay(self.module, original_dex, code, True, level, supported),
                                 replay(self.module, patched_dex, code, True, level, supported))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--donor-apk')
    arguments, remaining = parser.parse_known_args()
    DONOR = Path(arguments.donor_apk) if arguments.donor_apk else None
    unittest.main(argv=[__file__] + remaining)
