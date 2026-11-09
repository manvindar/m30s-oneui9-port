#!/usr/bin/env python3
"""Offline checks; optionally pass --donor-services PATH for the private donor."""
import argparse
import ast
import hashlib
import importlib.util
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
DONOR = None
HEADERS = (0, 4096)
GATE = 0x108
TARGET = 0x150


def seal(raw):
    for header in HEADERS:
        length = struct.unpack_from('<I', raw, header + 0x20)[0]
        raw[header + 12:header + 32] = hashlib.sha1(raw[header + 32:header + length]).digest()
        struct.pack_into('<I', raw, header + 8, zlib.adler32(raw[header + 12:header + length]) & 0xffffffff)


def fixture(result_register=0):
    strings = ['Landroid/os/FactoryTest;', 'isFactoryBinary',
               'Lcom/android/server/utils/TimingsTraceAndSlog;', 'traceBegin',
               'Ljava/lang/String;', 'Lcom/samsung/android/knoxguard/service/KnoxGuardSeService;',
               '<init>', 'Landroid/content/Context;', 'Landroid/os/ServiceManager;',
               'addService', 'Landroid/os/IBinder;', 'StartKnoxGuard',
               'knoxguard_service', 'StartConnectivityService', 'Z', 'V', 'VL', 'VLL']
    types = [0, 2, 4, 5, 7, 8, 10, 14, 15]
    raw = bytearray(8192)
    for header in HEADERS:
        raw[header:header + 8] = b'dex\n041\0'
        struct.pack_into('<III', raw, header + 0x20, 4096, 120, 0x12345678)
        struct.pack_into('<II', raw, header + 0x38, len(strings), 0x600)
        struct.pack_into('<II', raw, header + 0x40, len(types), 0x680)
        struct.pack_into('<II', raw, header + 0x48, 4, 0x6c0)
        struct.pack_into('<II', raw, header + 0x58, 4, 0x700)
        struct.pack_into('<II', raw, header + 0x70, len(raw), header)
    cursor = 0x800
    for index, text in enumerate(strings):
        struct.pack_into('<I', raw, 0x600 + index * 4, cursor)
        encoded = bytes([len(text)]) + text.encode() + b'\0'
        raw[cursor:cursor + len(encoded)] = encoded
        cursor += len(encoded)
    for index, string_index in enumerate(types):
        struct.pack_into('<I', raw, 0x680 + index * 4, string_index)
    for offset, parameters in ((0x760, [2]), (0x768, [4]), (0x770, [2, 6])):
        struct.pack_into('<I', raw, offset, len(parameters))
        for index, parameter in enumerate(parameters):
            struct.pack_into('<H', raw, offset + 4 + index * 2, parameter)
    for index, prototype in enumerate(((14, 7, 0), (16, 8, 0x760), (16, 8, 0x768), (17, 8, 0x770))):
        struct.pack_into('<III', raw, 0x6c0 + index * 12, *prototype)
    for index, method in enumerate(((0, 0, 1), (1, 1, 3), (3, 2, 6), (5, 3, 9))):
        struct.pack_into('<HHI', raw, 0x700 + index * 8, *method)
    body = bytearray.fromhex('710000000000')
    body += bytes([0x0a, result_register, 0x39, result_register]) + struct.pack('<h', 36)
    body += bytes([0x1b, result_register]) + struct.pack('<I', 11)
    body += bytes.fromhex('6e200100') + struct.pack('<H', 4 | result_register << 4)
    body += bytes([0x1b, result_register]) + struct.pack('<I', 12)
    body += bytes.fromhex('2203030070200200630071200300')
    body += struct.pack('<H', result_register | 3 << 4)
    raw[0x100:0x100 + len(body)] = body
    raw[TARGET:TARGET + 6] = bytes([0x1b, result_register]) + struct.pack('<I', 13)
    seal(raw)
    return raw


class PatchTests(unittest.TestCase):
    def setUp(self):
        source = HERE / 'omit_knox_guard.py'
        self.assertTrue(source.exists(), 'omit_knox_guard.py is not implemented')
        specification = importlib.util.spec_from_file_location('omit_knox_guard', source)
        self.module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(self.module)

    def test_one_site_and_only_its_opcode_and_header_change(self):
        original = fixture()
        patched = bytearray(original)
        self.assertEqual(self.module.omit_startup(patched), GATE)
        self.assertEqual(patched[GATE:GATE + 4], bytes.fromhex('29002400'))
        allowed = set(range(8, 32)) | {GATE, GATE + 1}
        self.assertTrue(all(index in allowed for index, pair in enumerate(zip(original, patched)) if pair[0] != pair[1]))
        self.assertEqual(original[4096:], patched[4096:])
        for header in HEADERS:
            self.assertEqual(patched[header + 12:header + 32], hashlib.sha1(patched[header + 32:header + 4096]).digest())
            self.assertEqual(struct.unpack_from('<I', patched, header + 8)[0], zlib.adler32(patched[header + 12:header + 4096]) & 0xffffffff)

    def test_registers_are_not_hard_coded(self):
        raw = fixture(result_register=2)
        self.assertEqual(self.module.omit_startup(raw), GATE)
        self.assertEqual(raw[GATE:GATE + 4], bytes.fromhex('29002400'))

    def test_absent_ambiguous_or_changed_site_fails_without_mutation(self):
        variants = {}
        absent = fixture(); absent[0x100] = 0; variants['absent'] = absent
        ambiguous = fixture(); ambiguous[0x300:0x356] = ambiguous[0x100:0x156]; variants['ambiguous'] = ambiguous
        for name, offset, value in (('factory', 0x102, 1), ('trace', 0x114, 0),
                                    ('startup label', 0x10e, 13), ('service name', 0x11a, 13),
                                    ('service class', 0x120, 0), ('constructor', 0x124, 0),
                                    ('registration', 0x12a, 0), ('registration registers', 0x12c, 0),
                                    ('continuation', TARGET + 2, 11), ('backward branch', GATE + 2, 0xffff),
                                    ('out of bounds branch', GATE + 2, 0x7fff)):
            raw = fixture()
            struct.pack_into('<H', raw, offset, value)
            variants[name] = raw
        for name, raw in variants.items():
            with self.subTest(name=name):
                seal(raw)
                before = bytes(raw)
                with self.assertRaises(ValueError):
                    self.module.omit_startup(raw)
                self.assertEqual(raw, before)

    def test_corrupt_or_unsupported_container_fails_without_mutation(self):
        for offset, replacement in ((0, b'dex\n035\0'), (8, b'\0\0\0\0'),
                                     (0x20, struct.pack('<I', 0x7fffffff)),
                                     (0x70, struct.pack('<I', 7)),
                                     (4096 + 0x74, struct.pack('<I', 0))):
            with self.subTest(offset=offset):
                raw = fixture(); raw[offset:offset + len(replacement)] = replacement
                before = bytes(raw)
                with self.assertRaises(ValueError):
                    self.module.omit_startup(raw)
                self.assertEqual(raw, before)

    def test_jar_other_members_and_metadata_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'in.jar', Path(directory) / 'out.jar'
            with zipfile.ZipFile(source, 'w') as archive:
                archive.comment = b'fixture comment'
                member = zipfile.ZipInfo('classes.dex', (2026, 11, 9, 0, 0, 0))
                member.compress_type = zipfile.ZIP_DEFLATED
                member.external_attr = 0o644 << 16
                archive.writestr(member, fixture())
                archive.writestr('other.txt', b'unchanged')
            self.assertEqual(self.module.patch_jar(source, output), GATE)
            with zipfile.ZipFile(source) as before, zipfile.ZipFile(output) as after:
                self.assertEqual(before.namelist(), after.namelist())
                self.assertEqual(before.comment, after.comment)
                self.assertEqual(before.read('other.txt'), after.read('other.txt'))
                for name in before.namelist():
                    original, patched = before.getinfo(name), after.getinfo(name)
                    self.assertEqual((original.date_time, original.compress_type, original.external_attr),
                                     (patched.date_time, patched.compress_type, patched.external_attr))

    def test_rejected_jar_creates_no_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'in.jar', Path(directory) / 'out.jar'
            raw = fixture(); raw[0x100] = 0; seal(raw)
            with zipfile.ZipFile(source, 'w') as archive:
                archive.writestr('classes.dex', raw)
            with self.assertRaises(ValueError):
                self.module.patch_jar(source, output)
            self.assertFalse(output.exists())

    @unittest.skipUnless(DONOR, 'pass --donor-services for the private artifact check')
    def test_private_donor_and_existing_power_patcher(self):
        with tempfile.TemporaryDirectory() as directory:
            baseline, output = Path(directory) / 'baseline.jar', Path(directory) / 'omitted.jar'
            subprocess.run([sys.executable, '-I', str(HERE / 'patch_services_oneui.py'), DONOR, str(baseline)],
                           check=True, capture_output=True, text=True)
            branch = self.module.patch_jar(baseline, output)
            with zipfile.ZipFile(baseline) as before, zipfile.ZipFile(output) as after:
                self.assertEqual(before.namelist(), after.namelist())
                original, patched = before.read('classes.dex'), after.read('classes.dex')
                headers = self.module.dex_headers(original)
                containing = max(header for header in headers if header <= branch)
                allowed = set(range(containing + 8, containing + 32)) | {branch, branch + 1}
                self.assertTrue(all(index in allowed for index, pair in enumerate(zip(original, patched)) if pair[0] != pair[1]))
                self.module.dex_headers(patched)
                for name in before.namelist():
                    if name != 'classes.dex':
                        self.assertEqual(before.read(name), after.read(name))


class BuilderTests(unittest.TestCase):
    def integration(self):
        tree = ast.parse((HERE / 'build_oneui_port.py').read_text())
        for index, statement in enumerate(tree.body):
            if isinstance(statement, ast.If) and ast.unparse(statement.test) == 'a.omit_donor_knox_guard':
                return tree.body[index - 1:index + 2]
        self.fail('builder has no default-off donor Knox Guard integration')

    def exercise(self, enabled, present=True):
        environment = {'a': SimpleNamespace(omit_donor_knox_guard=enabled), 'os': os, 'sys': sys,
                       'HERE': str(HERE), 'patched': Mock(return_value='services.p'),
                       'exists': Mock(return_value=present), 'wp': lambda name: '/temporary/' + name,
                       'py': Mock(), 'replace': Mock(), 'cmds': []}
        module = ast.Module(body=self.integration(), type_ignores=[])
        exec(compile(module, '<builder integration>', 'exec'), environment)
        return environment

    def test_default_retains_original_services_and_apk(self):
        result = self.exercise(False)
        result['patched'].assert_called_once_with(str(HERE / 'patch_services_oneui.py'), '/system/framework/services.jar', 'services')
        result['replace'].assert_called_once_with('/system/framework/services.jar', 'services.p')
        result['py'].assert_not_called()
        result['exists'].assert_not_called()
        self.assertEqual(result['cmds'], [])

    def test_opt_in_patches_service_and_removes_only_paired_apk(self):
        result = self.exercise(True)
        result['py'].assert_called_once_with(str(HERE / 'omit_knox_guard.py'), 'services.p', '/temporary/services.no-knox-guard.jar')
        result['replace'].assert_called_once_with('/system/framework/services.jar', '/temporary/services.no-knox-guard.jar')
        self.assertEqual(result['cmds'], ['rm /system/priv-app/KnoxGuard/KnoxGuard.apk'])

    def test_missing_paired_apk_stops(self):
        with self.assertRaises(SystemExit):
            self.exercise(True, present=False)

    def test_flag_default_is_off(self):
        tree = ast.parse((HERE / 'build_oneui_port.py').read_text())
        statements = [statement for statement in tree.body if isinstance(statement, ast.Expr)
                      and isinstance(statement.value, ast.Call)
                      and isinstance(statement.value.func, ast.Attribute)
                      and ast.unparse(statement.value.func) == 'ap.add_argument']
        environment = {'ap': argparse.ArgumentParser(), 'os': os}
        exec(compile(ast.Module(body=statements, type_ignores=[]), '<builder options>', 'exec'), environment)
        arguments = ['--base', 'base', '--out', 'out', '--a14fs', 'first-stage', '--vndk-dir', 'vndk']
        self.assertFalse(environment['ap'].parse_args(arguments).omit_donor_knox_guard)
        self.assertTrue(environment['ap'].parse_args(arguments + ['--omit-donor-knox-guard']).omit_donor_knox_guard)


if __name__ == '__main__':
    if '--donor-services' in sys.argv:
        position = sys.argv.index('--donor-services')
        DONOR = sys.argv[position + 1]
        del sys.argv[position:position + 2]
        PatchTests.test_private_donor_and_existing_power_patcher = PatchTests.test_private_donor_and_existing_power_patcher.__wrapped__
    unittest.main()
