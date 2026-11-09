#!/usr/bin/env python3
"""Emit a guarded, UNTESTED native-availability fallback plan; apply nothing.

The original DressRoom APK uses two native-file presence checks as its ArcSoft
capture capability gate. There is no XML switch in that gate. This tool pins
the APK, decoded method bodies and JNI library before describing a reversible
single-file relocation for the parent to review. A global relocation also
disables ArcSoft capture in other consumers. It is never enabled by the image
builder, and this tool has no device, image-writing or APK-rebuilding code.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET

APK_SHA256 = '03a571c1feb335403934845b63536a2ec588278abec0fe12c397cf67b1d1fd11'
JNI_SHA256 = '1de88658450c81dcb17557c5d0edafe94817cf5350e84b9df9b9de99d286c5be'
JNI_PATH = '/system/lib64/libobjectcapture_jni.arcsoft.so'
CORE_PATH = '/system/lib64/libobjectcapture.arcsoft.so'
DISABLED_PATH = '/system/etc/m30s-disabled-features/libobjectcapture_jni.arcsoft.so'
METHODS = (
    ('smali/com/arcsoft/libobjectcapture/ArcObjectCaptureUtil.smali',
     'public static isSupportObjectCapture()Z',
     '40e1c59727927bac429c7e4602851520984f6247f2825f296f6d773b49be381e'),
    ('smali/com/arcsoft/libobjectcapture/ArcObjectCaptureUtil.smali',
     'public static fileIsExist(Ljava/lang/String;)Z',
     '3821e5665e20c3ca2a9228ceafd67ac8856c8ed0ecc5b43e9e428075e5d8033b'),
    ('smali_classes2/c7/b0.smali',
     'public q3(Landroid/util/Size;)Landroid/graphics/Bitmap;',
     '69fea651ff699da185b4c1ab90380a9b0ff4173871ab58a0b104dd65e244489f'),
    ('smali_classes2/c7/b0.smali', 'public final H1()V',
     'e2053b4b7289499a304e025f338fcf861954188264e1c8f84bde9bf43d8442f7'),
    ('smali_classes2/c7/w.smali', 'public final run()V',
     '9d2879046a5257c95bde87fff047c26d1db7637ddffb53e137c74520ce21b57e'),
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def method(tree, relative, signature):
    text = (Path(tree) / relative).read_text()
    matches = list(re.finditer(r'^\.method ' + re.escape(signature) +
                              r'\n.*?^\.end method$', text, re.M | re.S))
    if len(matches) != 1:
        raise ValueError(f'expected one method: {relative}: {signature}')
    match = matches[0]
    return match[0], text[:match.start()].count('\n') + 1


def plan(apk, jni, decoded, floating):
    for path, expected in ((apk, APK_SHA256), (jni, JNI_SHA256)):
        if digest(Path(path).read_bytes()) != expected:
            raise ValueError(f'not the pinned donor input: {path}')
    evidence = []
    for relative, signature, expected in METHODS:
        body, line = method(decoded, relative, signature)
        if digest(body.encode()) != expected:
            raise ValueError(f'decoded method differs from pinned Apktool 3.0.3 output: {signature}')
        evidence.append(dict(path=relative, signature=signature, line=line, sha256=expected))
    floating_bytes = Path(floating).read_bytes()
    root = ET.fromstring(floating_bytes)
    nodes = root.findall('SEC_FLOATING_FEATURE_VIDEO_CONFIG_VIDEO_CLIPPING_MODE')
    if len(nodes) > 1:
        raise ValueError('ambiguous clipping-mode configuration')
    clipping = (nodes[0].text or '') if nodes else ''
    if 'unifiedclipper' in clipping:
        raise ValueError('configuration selects Srib, not the measured ArcSoft path')
    return {
        'status': 'OFFLINE_CANDIDATE_ONLY_NOT_APPLIED_NOT_RUNTIME_VERIFIED',
        'apk_sha256': APK_SHA256,
        'floating_sha256': digest(floating_bytes),
        'clipping_mode': clipping,
        'provider': 'ArcSoftObjectCaptureImpl',
        'xml_patch': None,
        'method_evidence': evidence,
        'candidate': {
            'operation': 'relocate_one_regular_file',
            'from': JNI_PATH,
            'to': DISABLED_PATH,
            'sha256_before_and_after': JNI_SHA256,
            'size_bytes': 240232,
            'preserve_mode_uid_gid_and_selinux_label': True,
            'rollback': {'from': DISABLED_PATH, 'to': JNI_PATH},
            'scope': 'GLOBAL ArcSoft capture capability; other consumers affected',
            'activation': 'requires parent review and a reversible runtime trial first',
        },
        'expected_static_effect':
            'Absent JNI pathname -> support false -> U1 false -> q3 bypasses object wait; '
            'runGetObject uses unsupported fallback. This predicts only bypass of the '
            'object wait, not successful wallpaper completion.',
        'snap_causality': 'UNPROVEN; do not attribute the object stall to concurrent IPService logs',
        'retain': [CORE_PATH, 'original APK bytes and signatures', 'floating_feature.xml',
                   'framework/services/auth/policy/media and camera profile'],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('apk', 'jni', 'decoded', 'floating'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(plan(args.apk, args.jni, args.decoded, args.floating), indent=2))


if __name__ == '__main__':
    main()
