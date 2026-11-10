"""Host-only source proposal for the pinned donor's custom panel alpha.

Changes one invokeSuspend method; emits smali, not an APK. Existing stock
accessibility, theme resources/RGB, shouldBeGone, bouncer/secure capture/filter
code and all other methods are retained. The common panel alpha change may
affect other SystemUI panel appearances and requires independent scope review.
"""
import argparse
import hashlib
import json
from pathlib import Path


CUSTOM = 'SecBlurCustomColorInteractor$hasCustomColorApplied$1.smali'
ALPHA = 'SecPanelBackgroundCommonInteractor$maxAlpha$1.smali'
PINS = {
    CUSTOM: '94093aeb319d9fc8a1e0616e03d37c24b450e576a1678819b65ca5839e1c566c',
    ALPHA: 'b6794f937ae32303d82ab756c24f0d618c6957b5d55728f863d23aa44b4906c9',
}
ALPHA_ANCHOR = '''    div-float v2, p0, p1

    goto :goto_0'''
ALPHA_REPLACEMENT = '''    div-float v2, p0, p1

    # Adapt only fully opaque custom panel alpha. Keep partial alpha and the
    # original reduced/tablet/non-custom branches; theme color is never written.
    const/high16 p0, 0x3f800000    # 1.0f

    cmpl-float p0, v2, p0

    if-nez p0, :pam_custom_alpha_done

    const v2, 0x3f733333    # existing donor 0.95f

    :pam_custom_alpha_done
    goto :goto_0'''


def patch_sources(sources):
    if set(sources) != set(PINS):
        raise ValueError('Expected exactly the two pinned donor source files')
    for name, expected in PINS.items():
        if hashlib.sha256(sources[name].encode()).hexdigest() != expected:
            raise ValueError('Unknown, changed or already-patched donor source: ' + name)
    result = dict(sources)
    for name, anchor, replacement in [(ALPHA, ALPHA_ANCHOR, ALPHA_REPLACEMENT)]:
        if result[name].count(anchor) != 1:
            raise ValueError('Missing or ambiguous pinned source anchor: ' + name)
        result[name] = result[name].replace(anchor, replacement, 1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('donor', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error('Output must be new; frozen evidence cannot be overwritten')
    source = {name: (args.donor / name).read_text() for name in PINS}
    changed = patch_sources(source)
    args.output.mkdir(parents=True)
    for name, text in changed.items():
        with (args.output / name).open('x') as stream: stream.write(text)
    receipt = {
        'state': 'HOST_ONLY_SOURCE_PROPOSAL_NO_APK_NO_LIVE_RELEASE',
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_pins': PINS,
        'output_pins': {name: hashlib.sha256(text.encode()).hexdigest() for name, text in changed.items()},
        'methods': ['SecPanelBackgroundCommonInteractor$maxAlpha$1.invokeSuspend'],
        'unchanged_classifier': CUSTOM,
        'behavior': 'Preserve exact stock custom classification; only opaque custom alpha1 becomes existing donor0.95. Theme RGB/resources and partial alpha retained.',
        'limits': 'Common panel alpha affects other SystemUI panel appearances; bouncer visibility/authentication/secure exclusions/filter code unchanged, but appearance/runtime need independent review. No assembled APK or capture/translucency/legibility/smoothness/persistence acceptance.',
    }
    with (args.output / 'receipt.json').open('x') as stream:
        stream.write(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__': main()
