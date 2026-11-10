#!/usr/bin/env python3
"""Host-only: restore Samsung's exact stock transparency setting accessor.

Accepts only the frozen capture-v4 APK and the validated face-nullguard reference.
Capture helpers and the stock filter remain unchanged. Other SystemUI blur
surfaces also return to stock setting behavior. The resulting APK has an invalid
ordinary signature; this tool neither deploys it nor changes verification.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

from patch_systemui_face import DexReader, patch_apk
from patch_systemui_opaque import method_codes, patch_opacity_dex, TARGET

CAPTURE_SHA256 = '03a8c0794415b7ee2dca7a3bf12ca0db46c3e925bb6f7bc2b158ab1b1f9384a2'
STOCK_SHA256 = '2eb066de109acdf53c0d542a571abddadb274bd86392ae497b1d6e493f857021'


def restore_stock_accessor(capture_apk, stock_apk):
    if hashlib.sha256(capture_apk).hexdigest() != CAPTURE_SHA256:
        raise ValueError('Expected exact capture-v4 APK; wrong or already restored input')
    if hashlib.sha256(stock_apk).hexdigest() != STOCK_SHA256:
        raise ValueError('Expected exact validated face-nullguard stock accessor reference')
    with zipfile.ZipFile(io.BytesIO(stock_apk)) as stock:
        original = stock.read('classes4.dex')
    DexReader(original)
    opaque, _ = patch_opacity_dex(original)
    with zipfile.ZipFile(io.BytesIO(capture_apk)) as capture:
        if capture.read('classes4.dex') != opaque:
            raise ValueError('Capture-v4 opacity DEX differs from verified single-method patch')

    def restore(dex):
        if not method_codes(DexReader(dex)):
            return dex, None
        if dex != opaque:
            raise ValueError('Unexpected opacity DEX')
        return original, {'method': TARGET, 'code_item': method_codes(DexReader(original))[0],
                          'behavior': 'Exact original stock accessibility-setting accessor'}

    output, receipt = patch_apk(capture_apk, dex_patcher=restore)
    receipt.update(state='HOST_ONLY_REQUIRES_SEPARATE_RUNTIME_REVIEW',
                   stock_accessor_apk_sha256=STOCK_SHA256,
                   stock_accessor_dex_sha256=hashlib.sha256(original).hexdigest(),
                   signature='INVALID ordinary APK signature; enforcement unchanged',
                   scope='Only stock transparency accessor; also affects other SystemUI blur surfaces')
    return output, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('stock', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error('Refusing to overwrite output')
    output, receipt = restore_stock_accessor(args.capture.read_bytes(), args.stock.read_bytes())
    with args.output.open('xb') as stream:
        stream.write(output)
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__': main()
