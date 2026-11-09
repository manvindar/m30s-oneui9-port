"""Focused builder checks using real donor APKs, without creating an image.

Extract the builder's parser and camera functions with AST: importing this
script normally would execute the entire image build. One test runs apktool;
the remaining checks reuse the previously host-validated candidate's DEX.
Missing real inputs fail rather than skipping verification.
"""
import argparse
import ast
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch
import zipfile

import patch_camera_lens as lens

HERE = Path(__file__).resolve().parent
EVIDENCE = Path('/Users/manvindar.singh/Aistuff/m30s-pixel-port/fw-oneui9/work')
DONOR = Path(os.environ.get('M30S_CAMERA_APK', EVIDENCE /
    'systemui-nullguard-20261109/camera/SamsungCamera.orig.apk'))
CANDIDATE = Path(os.environ.get('M30S_CAMERA_LENS_APK', EVIDENCE /
    'lens-review-20261109/candidate/SamsungCamera.lens.apk'))
APKTOOL = os.environ.get('APKTOOL', shutil.which('apktool'))
CAMERA = '/system/priv-app/SamsungCamera/SamsungCamera.apk'
TREE = ast.parse((HERE / 'build_oneui_port.py').read_text())


def execute(nodes, namespace):
    exec(compile(ast.Module(body=nodes, type_ignores=[]),
                 str(HERE / 'build_oneui_port.py'), 'exec'), namespace)


class CameraLensBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = DONOR.read_bytes()
        cls.candidate = CANDIDATE.read_bytes()
        if hashlib.sha256(cls.original).hexdigest() != lens.DONOR_APK_SHA256:
            raise ValueError('test donor is not the pinned original')
        if hashlib.sha256(cls.candidate).hexdigest() != \
                '3db3f3ade0f5a4cbfb8f5bea06a802baeb21603bca19b5e5e90369e58b2c90d9':
            raise ValueError('test candidate is not the reviewed patch')
        with zipfile.ZipFile(io.BytesIO(cls.candidate)) as archive:
            cls.dex = {name: archive.read(name) for name in lens.REPLACED_DEX}
        lens.verify_splice(cls.original, cls.candidate, cls.dex)

    def setUp(self):
        self.workspace = tempfile.TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.read_image = Mock(return_value=self.original)
        self.attributes = Mock(return_value=('640', 1000, 1001,
                                             'u:object_r:system_file:s0'))
        self.preopt = {f'/system/priv-app/SamsungCamera/oat/{abi}/SamsungCamera.{ext}'
                       for abi in ('arm', 'arm64') for ext in ('odex', 'vdex')}
        self.exists = Mock(side_effect=lambda path: path in self.preopt)
        self.ns = dict(os=os, Path=Path, hashlib=hashlib, shutil=shutil,
                       tempfile=tempfile, W=self.workspace.name, cmds=[], lbl={},
                       SYS='u:object_r:system_file:s0', cat=self.read_image,
                       attrs=self.attributes, exists=self.exists)
        functions = {'wp', 'tmpf', 'label_file', 'put', 'replace', 'install_camera_lens'}
        execute([node for node in TREE.body
                 if isinstance(node, ast.FunctionDef) and node.name in functions], self.ns)

    def install(self, enabled=True, apktool=APKTOOL):
        with contextlib.redirect_stdout(io.StringIO()):
            self.ns['install_camera_lens'](enabled, apktool)

    def candidate_build(self):
        return patch.object(lens, 'build', return_value=self.dex)

    def test_parser_is_opt_in_and_profile_is_independent(self):
        nodes = [node for node in TREE.body if
                 (isinstance(node, ast.Assign) and any(isinstance(target, ast.Name)
                  and target.id == 'ap' for target in node.targets)) or
                 (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                  and isinstance(node.value.func, ast.Attribute)
                  and isinstance(node.value.func.value, ast.Name)
                  and node.value.func.value.id == 'ap'
                  and node.value.func.attr == 'add_argument')]
        ns = dict(argparse=argparse, os=os)
        execute(nodes, ns)
        required = ['--base', 'base', '--out', 'out', '--a14fs', 'a14', '--vndk-dir', 'vndk']
        default = ns['ap'].parse_args(required)
        self.assertFalse(default.camera_lens)
        self.assertIsNone(default.apktool)
        profile = ns['ap'].parse_args(required + ['--camera-profile-dir', 'profile'])
        self.assertFalse(profile.camera_lens)
        selected = ns['ap'].parse_args(required + ['--camera-lens', '--apktool', 'tool',
                                                  '--camera-profile-dir', 'profile'])
        self.assertTrue(selected.camera_lens)
        self.assertEqual(selected.camera_profile_dir, 'profile')
        self.assertEqual(selected.apktool, 'tool')
        call = next(node for node in TREE.body if isinstance(node, ast.Expr)
                    and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name)
                    and node.value.func.id == 'install_camera_lens')
        ns.update(a=default, install_camera_lens=self.ns['install_camera_lens'])
        execute([call], ns)
        self.read_image.assert_not_called()

    def test_disabled_never_reads_image_or_resolves_tool(self):
        with patch.object(lens, 'build') as build, patch.object(shutil, 'which') as which:
            self.install(False, '/missing/tool')
        self.read_image.assert_not_called()
        self.attributes.assert_not_called()
        self.exists.assert_not_called()
        build.assert_not_called()
        which.assert_not_called()
        self.assertEqual(self.ns['cmds'], [])
        self.assertEqual(os.listdir(self.workspace.name), [])

    def test_real_build_preserves_members_alignment_signing_block_and_metadata(self):
        if not APKTOOL:
            self.fail('apktool required for the single real donor build')
        with patch.object(lens, 'build', wraps=lens.build) as build:
            self.install()
        build.assert_called_once()
        source, tool, work = build.call_args.args
        self.assertEqual(source.read_bytes(), self.original)
        self.assertEqual(tool, Path(shutil.which(APKTOOL)))
        self.assertFalse(work.exists())
        output = Path(self.workspace.name) / 'SamsungCamera.lens.apk'
        patched_apk = output.read_bytes()
        with zipfile.ZipFile(io.BytesIO(patched_apk)) as archive:
            dex = {name: archive.read(name) for name in lens.REPLACED_DEX}
        lens.verify_splice(self.original, patched_apk, dex)
        self.read_image.assert_called_once_with(CAMERA)
        self.attributes.assert_called_once_with(CAMERA)
        self.assertEqual(self.ns['cmds'][:5], [
            'rm ' + CAMERA, f'write {output} {CAMERA}',
            f'set_inode_field {CAMERA} mode 0100640',
            f'set_inode_field {CAMERA} uid 1000',
            f'set_inode_field {CAMERA} gid 1001'])
        self.assertEqual(self.ns['cmds'][5],
                         f'ea_set -f {self.workspace.name}/label0 {CAMERA} security.selinux')
        self.assertEqual((Path(self.workspace.name) / 'label0').read_bytes(),
                         b'u:object_r:system_file:s0\0')
        self.assertEqual(set(self.ns['cmds'][6:]), {'rm ' + path for path in self.preopt})
        self.assertTrue(all('/framework/' not in cmd and '.art' not in cmd
                            for cmd in self.ns['cmds']))

    def test_profile_and_lens_combine_using_existing_profile_validation(self):
        profile = CANDIDATE.parent / 'profile'
        originals = DONOR.parent
        image = {CAMERA: self.original,
                 '/system/cameradata/camera-feature.xml':
                     (originals / 'camera-feature.original.xml').read_bytes(),
                 '/system/etc/floating_feature.xml':
                     (originals / 'floating_feature.xml').read_bytes()}
        self.read_image.side_effect = image.__getitem__
        self.ns.update(a=types.SimpleNamespace(camera_profile_dir=str(profile)),
                       json=json, sys=sys)
        block = next(node for node in TREE.body if isinstance(node, ast.If)
                     and isinstance(node.test, ast.Attribute)
                     and node.test.attr == 'camera_profile_dir')
        with contextlib.redirect_stdout(io.StringIO()):
            execute([block], self.ns)
        xml_commands = self.ns['cmds'].copy()
        self.assertEqual({call.args[0] for call in self.attributes.call_args_list},
                         set(image) - {CAMERA})
        with self.candidate_build():
            self.install()
        self.assertEqual(self.ns['cmds'][:len(xml_commands)], xml_commands)
        self.assertEqual(self.attributes.call_args_list[-1].args, (CAMERA,))
        lens_commands = self.ns['cmds'][len(xml_commands):]
        self.assertTrue(all('camera-feature.xml' not in cmd and
                            'floating_feature.xml' not in cmd for cmd in lens_commands))

    def test_changed_and_repeated_apks_refused_before_build_or_image_edits(self):
        changed = bytearray(self.original)
        changed[1000] ^= 1
        for raw in (bytes(changed), self.candidate):
            with self.subTest(already_patched=raw == self.candidate):
                self.read_image.return_value = raw
                with patch.object(lens, 'build') as build:
                    with self.assertRaisesRegex(ValueError, 'pinned original'):
                        self.install()
                build.assert_not_called()
                self.assertEqual(self.ns['cmds'], [])
                self.assertEqual(os.listdir(self.workspace.name), [])

    def test_tool_resolved_on_path_only_when_enabled(self):
        with self.candidate_build() as build, \
                patch.object(shutil, 'which', return_value='/resolved/apktool') as which:
            self.install(apktool=None)
        which.assert_called_once_with('apktool')
        self.assertEqual(build.call_args.args[1], Path('/resolved/apktool'))

    def test_missing_tool_refused_before_build_or_image_edits(self):
        with self.candidate_build() as build, patch.object(shutil, 'which', return_value=None):
            with self.assertRaisesRegex(ValueError, 'needs apktool'):
                self.install(apktool='/missing/apktool')
        build.assert_not_called()
        self.assertEqual(self.ns['cmds'], [])
        self.assertEqual(os.listdir(self.workspace.name), [])

    def test_only_existing_camera_odex_vdex_removed(self):
        self.preopt = {'/system/priv-app/SamsungCamera/oat/arm64/SamsungCamera.vdex'}
        with self.candidate_build():
            self.install()
        self.assertEqual(self.ns['cmds'][6:], ['rm ' + next(iter(self.preopt))])
        self.assertEqual({call.args[0] for call in self.exists.call_args_list},
                         {f'/system/priv-app/SamsungCamera/oat/{abi}/SamsungCamera.{ext}'
                          for abi in ('arm', 'arm64') for ext in ('odex', 'vdex')})

    def test_unexpected_dex_members_refused_before_splice(self):
        with patch.object(lens, 'build', return_value={**self.dex, 'classes.dex': b'bad'}), \
                patch.object(lens, 'splice_dex') as splice:
            with self.assertRaisesRegex(ValueError, 'only classes2.dex and classes4.dex'):
                self.install()
        splice.assert_not_called()
        self.assertEqual(self.ns['cmds'], [])

    def test_signing_block_and_unrelated_member_tampering_refused_before_image_edits(self):
        cd = lens.eocd(self.candidate)[3]
        block = lens.signing_block_start(self.candidate, cd)
        with zipfile.ZipFile(io.BytesIO(self.candidate)) as archive:
            manifest = archive.getinfo('AndroidManifest.xml').header_offset
        for offset in (block + 8, manifest + 40):
            bad = bytearray(self.candidate)
            bad[offset] ^= 1
            with self.subTest(offset=offset), self.candidate_build(), \
                    patch.object(lens, 'splice_dex', return_value=bytes(bad)):
                with self.assertRaises((ValueError, zipfile.BadZipFile)):
                    self.install()
            self.assertEqual(self.ns['cmds'], [])
            self.attributes.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
