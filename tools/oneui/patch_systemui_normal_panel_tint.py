"""Emit a pinned normal-panel tint source proposal. No compilation, APK or phone call.

Reads exact donor sources, changes four source files only, and copies Java helper.
Output must be new. Old alpha/capture/operator/outcome evidence is never written.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W = ROOT / 'fw-oneui9/work/oneui-shade-20261110'
BASE = 'capture-v4-verified-classes2/smali/'
PINS = {'capture-v4-verified-classes2/smali/com/android/systemui/blur/ui/viewmodel/SecPanelBackgroundViewModel.smali': 'e6b5d47df30196aa2ea916de793542171a334c3ce0562c6621d38e4a4c8c3773', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/ui/viewmodel/SecPanelBackgroundViewModel$Factory.smali': '2bef321a1c8000dd913200bf446d304c25ffdcaf192a4db66fe533c9f48ae677', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/ui/viewbinder/SecPanelBackgroundBinder.smali': '3676d50c483a47cba08483f7fc42fcb92e11c4c7e6b400ebb713803815d21649', 'capture-v4-verified-classes2/smali/com/android/systemui/dagger/DaggerReferenceGlobalRootComponent$ReferenceSysUIComponentImpl$SwitchingProvider$35.smali': '263d27bd50c6cf0db87768621ab7408f94181fb6935c16884f22f08c934a2bf7', 'capture-v4-verified-classes2/smali/com/android/systemui/dagger/DaggerReferenceGlobalRootComponent$ReferenceSysUIComponentImpl.smali': '13cafb40e3a84c02b4bbc099a9333641c5b62dd203d5f8147916582a601252b8', 'capture-v4-verified-classes2/smali/com/android/systemui/dagger/DaggerReferenceGlobalRootComponent$ReferenceSysUIComponentImpl$SwitchingProvider.smali': 'd9d59b9cc77df7f0470f5063f943dd9ae76f9d48f5e3c9cd98f6e7ebb888885b', 'capture-v4-verified-classes2/smali/com/android/systemui/dagger/DaggerReferenceGlobalRootComponent$ReferenceGlobalRootComponentImpl.smali': 'd3c1f8b75ff03a1eedf000313166e7c38facd93abfbdef5126d8dac08827d1a9', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/domain/interactor/SecBlurSettingsInteractor.smali': '27fd7c685584b1adfd4b80c17a3a5dfe6c0e9c6de860e162f318ae974444d601', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/domain/interactor/SecBlurCustomColorInteractor.smali': '48a4c498a305362f4ef956196cc8e063bae832f9fa398cc39c05eb277ba6a195', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/domain/interactor/SecBlurCustomColorInteractor$special$$inlined$map$1$2.smali': '72de5e35c90a7bf6365255396b2cc331880acad1cb30ff21ebe41839612aa17f', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/domain/interactor/SecCapturedBlurInteractor.smali': '4be26bdd5955e27d3b065dc38e9c02ebad4848de92e49513afab80c3b7f05606', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/domain/interactor/SecPanelBackgroundCommonInteractor.smali': 'e3b6e4396fcde39e4a096ffad7fd5d95f485993f47eae9b18d4c97815635819c', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/domain/interactor/SecPanelBackgroundCommonInteractor$maxAlpha$1.smali': 'b6794f937ae32303d82ab756c24f0d618c6957b5d55728f863d23aa44b4906c9', 'capture-v4-verified-classes2/smali/com/android/systemui/blur/domain/interactor/SecBlurCustomColorInteractor$hasCustomColorApplied$1.smali': '94093aeb319d9fc8a1e0616e03d37c24b450e576a1678819b65ca5839e1c566c', 'capture-v4-verified-classes2/smali/com/android/systemui/bouncer/domain/interactor/PrimaryBouncerInteractor.smali': 'd4b680367a45add882c01e8e49aae10ad21e7fb2a0bd40e959d01cb8d3c7b361', 'capture-v4-verified-classes2/smali/com/android/systemui/keyguard/domain/interactor/KeyguardInteractor.smali': '7dab228da2b1ecb8cb0954d6226528cbaa1e75736ec08b1e29ae802f0e692553', 'capture-v4-verified-classes2/smali/com/android/systemui/keyguard/domain/interactor/KeyguardTransitionInteractor.smali': 'ec6d57c2852ed8958d331b4fc6ed8dd11dc66e3466ea0a1be81c0face9a9a79f', 'capture-v4-verified-classes2/smali/com/android/systemui/power/domain/interactor/PowerInteractor.smali': '3c0399eba3aff340cc5da3b8cb114e9db1fe4ab2e43f7c3d0456ee2b599541d8', 'capture-v4-verified-classes2/smali/com/android/systemui/deviceentry/domain/interactor/DeviceUnlockedInteractor.smali': '98638d11509341191bc5f6026ad7633995fc078fd29b6c946e5a4de3aa7043f1', 'capture-v4-verified-classes2/smali/com/android/systemui/power/shared/model/WakefulnessModel.smali': 'b161a66e15318e482c8c9a388f25e2a377391d3bff2c982d92bc382323f4398c', 'capture-v4-verified-classes2/smali/com/android/systemui/power/shared/model/WakefulnessState.smali': 'c30eede0d894481d909e5f476ebc2be03c846f1a136903baa8ed4dd4c85af924', 'capture-v4-verified-classes2/smali/com/android/systemui/deviceentry/shared/model/DeviceUnlockStatus.smali': '3940a783e72f7086eca7b7ccf7125d4a2b8ee43ed2148971f83c8ba9161dd744', 'capture-v4-verified-classes2/smali/com/android/systemui/keyguard/shared/model/KeyguardState.smali': 'a572757f2e310b26d1e48464115a78beb9f9cac1c302256e25ec6beaaef3f496', 'capture-v4-verified-classes2/smali/com/android/systemui/keyguard/shared/model/TransitionStep.smali': '8d20e8acb4267e3f4b1fea61247a9bcaf16fdc58b698fa780420fe6cf892dec4', 'capture-v4-verified-classes2/smali/com/android/systemui/keyguard/shared/model/TransitionState.smali': '85abc104141f87a7030b7946c03ba98ab15af80ced36ca32d209dcc49cce3e91', 'SystemUI.decoded/smali_classes4/com/android/systemui/util/SecQsUiDisplayModeInteractor.smali': '01d4365444a86331bd3453d8f8b83bbf8aa236736e32f4fa0f7eb193c2e5e943', 'SystemUI.decoded/smali_classes4/com/android/systemui/util/SecQsUiDisplayModeInteractor$UiDisplayMode.smali': 'afb342f401d27b538e5214367461bddc67ee5b21c3d2023c90b39914d24bc4ad', 'SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/FlowKt.smali': '95d6f9082afc344165cc3ff90e3be5780c13d435b5c5ad55f02c506ec5725dcf', 'SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/SharingStarted$Companion.smali': 'e93c87627e971a905d9b807f0effb992c80e55c7f8feed46ab122eeadbb0b2f0', 'SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/StateFlow.smali': '0b116e75eab36f72ab400aeb6f7dfce2c9721666b7c98c8fee92f8dfb77efaec', 'SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/ReadonlyStateFlow.smali': 'a580e9c553c866a4d9878465b72cb563fe9ee62e4a20e792c9dc653a7f3f7a9e', 'SystemUI.decoded/smali_classes5/kotlin/Triple.smali': '75c4f5e5ac897331afa3320e45bf8a613f5de3351457e650955203b1ad5b5f00', 'SystemUI.decoded/smali_classes5/kotlin/jvm/functions/Function5.smali': '42425a6b0a9af5b55a368699287fed4dddac34a281726947ba2de4d927b99f30', 'SystemUI.decoded/smali_classes5/kotlin/jvm/functions/Function6.smali': 'a4128e09c2ddf08c0d21cbc7745f3d06492f967d6cc1bd36e9be120a1aafe3c7', 'SystemUI.decoded/smali_classes5/kotlinx/coroutines/CoroutineScope.smali': '8a63f1b42ab97c44386be589f54cdb3ee7687fc699f54e500bd6287967f63b40', 'SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/SharingStarted.smali': '874e541084f3160ef63253f508e9aa256c4098611a7a6b26f37a54173ff2208f', 'SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/StartedEagerly.smali': '672358e842c14f4a7cdd3ce7f16112346a35a236638fd40067a901c675675596'}

MODEL = 'com/android/systemui/blur/ui/viewmodel/SecPanelBackgroundViewModel'
FACTORY = 'com/android/systemui/blur/ui/viewmodel/SecPanelBackgroundViewModel$Factory'
BINDER = 'com/android/systemui/blur/ui/viewbinder/SecPanelBackgroundBinder'
COMPONENT = 'com/android/systemui/dagger/DaggerReferenceGlobalRootComponent$ReferenceSysUIComponentImpl'
GLOBAL = 'com/android/systemui/dagger/DaggerReferenceGlobalRootComponent$ReferenceGlobalRootComponentImpl'
SWITCH = COMPONENT + '$SwitchingProvider'
PROVIDER = SWITCH + '$35'
COM = 'com/android/systemui/blur/domain/interactor/'
# index, trigger name, owning class, field (None means exact getter), acquisition
BINDINGS = [
 (0, 'commonAlpha', COM+'SecPanelBackgroundCommonInteractor', 'maxAlpha', 'common'),
 (1, 'blurReduced', COM+'SecBlurSettingsInteractor', 'blurReduced', 'settings'),
 (2, 'minimalBattery', COM+'SecBlurSettingsInteractor', 'minimalBatteryUse', 'settings'),
 (3, 'custom', COM+'SecBlurCustomColorInteractor', 'hasCustomColorApplied', 'secBlurCustomColorInteractorProvider'),
 (4, 'configuration', COM+'SecBlurCustomColorInteractor', 'configurationChanged', 'secBlurCustomColorInteractorProvider'),
 (5, 'bouncer', 'com/android/systemui/bouncer/domain/interactor/PrimaryBouncerInteractor', 'isShowing', 'primaryBouncerInteractorProvider'),
 (6, 'fullScreen', COM+'SecCapturedBlurInteractor', 'fullScreenBlurShowing', 'secCapturedBlurInteractorProvider'),
 (7, 'mirror', COM+'SecCapturedBlurInteractor', 'mirrorShowing', 'secCapturedBlurInteractorProvider'),
 (8, 'keyguardShowing', 'com/android/systemui/keyguard/domain/interactor/KeyguardInteractor', 'isKeyguardShowing', 'keyguardInteractorProvider'),
 (9, 'keyguardOccluded', 'com/android/systemui/keyguard/domain/interactor/KeyguardInteractor', 'isKeyguardOccluded', 'keyguardInteractorProvider'),
 (10, 'wakefulness', 'com/android/systemui/power/domain/interactor/PowerInteractor', 'detailedWakefulness', 'powerInteractorProvider'),
 (11, 'interactive', 'com/android/systemui/power/domain/interactor/PowerInteractor', 'isInteractive', 'powerInteractorProvider'),
 (12, 'deviceUnlock', 'com/android/systemui/deviceentry/domain/interactor/DeviceUnlockedInteractor', 'deviceUnlockStatus', 'deviceUnlockedInteractorProvider'),
 (13, 'currentKeyguard', 'com/android/systemui/keyguard/domain/interactor/KeyguardTransitionInteractor', 'currentKeyguardState', 'transition'),
 (14, 'finishedKeyguard', 'com/android/systemui/keyguard/domain/interactor/KeyguardTransitionInteractor', 'finishedKeyguardState', 'transition'),
 (15, 'alternateBouncer', 'com/android/systemui/keyguard/domain/interactor/KeyguardInteractor', 'alternateBouncerShowing', 'keyguardInteractorProvider'),
 (16, 'secureCamera', 'com/android/systemui/keyguard/domain/interactor/KeyguardInteractor', 'isSecureCameraActive', 'keyguardInteractorProvider'),
 (17, 'dozing', 'com/android/systemui/keyguard/domain/interactor/KeyguardInteractor', 'isDozing', 'keyguardInteractorProvider'),
 (18, 'displayMode', 'com/android/systemui/util/SecQsUiDisplayModeInteractor', None, 'secQsUiDisplayModeInteractorProvider'),
 (19, 'transition', 'com/android/systemui/keyguard/domain/interactor/KeyguardTransitionInteractor', 'transitionState', 'transition'),
]


def load_donor(work=W):
    sources = {}
    for name, pin in PINS.items():
        data = (work / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != pin:
            raise ValueError('Unknown or modified donor: ' + name)
        sources[name] = data.decode()
    return sources


def find_owner(sources, owner):
    matches = [text for path, text in sources.items() if path.endswith('/'+owner+'.smali')]
    if len(matches) != 1: raise ValueError('Missing/ambiguous owner: ' + owner)
    return matches[0]


def field_type(sources, owner, field):
    match = re.findall(r'^\.field public(?: final)? '+re.escape(field)+r':(\S+)$', find_owner(sources, owner), re.M)
    if len(match) != 1: raise ValueError('Missing/ambiguous public field: '+owner+'->'+field)
    return match[0]


def replace_once(text, old, new):
    if text.count(old) != 1: raise ValueError('Missing/ambiguous source anchor: ' + old)
    return text.replace(old, new, 1)


def acquisition(owner, provider):
    if provider == 'common': return ['    move-object v7, v5']
    if provider == 'settings':
        return [f'    invoke-virtual {{v1}}, L{COMPONENT};->secBlurSettingsInteractor()L{owner};', '    move-result-object v7']
    if provider == 'transition':
        keyguard = 'com/android/systemui/keyguard/domain/interactor/KeyguardInteractor'
        lines = acquisition(keyguard, 'keyguardInteractorProvider')
        lines.append(f'    iget-object v7, v7, L{keyguard};->keyguardTransitionInteractor:L{owner};')
        return lines
    return [f'    iget-object v7, v1, L{COMPONENT};->{provider}:Ldagger/internal/Provider;',
            '    invoke-interface {v7}, Ljavax/inject/Provider;->get()Ljava/lang/Object;',
            '    move-result-object v7', f'    check-cast v7, L{owner};']


def factory_method(sources):
    # All call arguments use low locals; p0/p1 are copied with /from16.
    code = [f'.method public final create(Landroid/content/Context;)L{MODEL};',
        '    .locals 16', '    move-object/from16 v0, p0', '    move-object/from16 v12, p1',
        f'    iget-object v0, v0, L{PROVIDER};->this$0:L{SWITCH};',
        f'    iget-object v1, v0, L{SWITCH};->referenceSysUIComponentImpl:L{COMPONENT};',
        f'    iget-object v2, v0, L{SWITCH};->referenceGlobalRootComponentImpl:L{GLOBAL};',
        f'    invoke-virtual {{v1}}, L{COMPONENT};->secPanelBackgroundDisplayInteractor()L{COM}SecPanelBackgroundDisplayInteractor;',
        '    move-result-object v4',
        f'    iget-object v5, v1, L{COMPONENT};->secPanelBackgroundCommonInteractorProvider:Ldagger/internal/Provider;',
        '    invoke-interface {v5}, Ljavax/inject/Provider;->get()Ljava/lang/Object;',
        '    move-result-object v5', f'    check-cast v5, L{COM}SecPanelBackgroundCommonInteractor;',
        f'    iget-object v10, v2, L{GLOBAL};->applicationScopeProvider:Ldagger/internal/Provider;',
        '    invoke-interface {v10}, Ljavax/inject/Provider;->get()Ljava/lang/Object;',
        '    move-result-object v10', '    check-cast v10, Lkotlinx/coroutines/CoroutineScope;',
        '    const/16 v9, 0x14', '    new-array v6, v9, [Lkotlinx/coroutines/flow/Flow;']
    metadata = []
    for index, name, owner, field, provider in BINDINGS:
        code += ['', '    # '+str(index)+': '+name] + acquisition(owner, provider)
        if field:
            descriptor = field_type(sources, owner, field)
            code.append(f'    iget-object v8, v7, L{owner};->{field}:{descriptor}')
        else:
            descriptor = 'Lkotlinx/coroutines/flow/StateFlow;'
            code += [f'    invoke-virtual {{v7}}, L{owner};->getUiDisplayMode(){descriptor}', '    move-result-object v8']
        if index == 3:
            code.append(f'    iget-object v11, v7, L{owner};->context:Landroid/content/Context;')
        code += [f'    const/16 v9, {hex(index)}', '    aput-object v8, v6, v9']
        metadata.append({'index':index, 'name':name, 'owner':owner, 'field':field,
                         'descriptor':descriptor, 'acquisition':provider})
    code += ['', '    move-object v9, v6',
        '    invoke-static/range {v9 .. v12}, Lm30s/NormalPanelTint;->create([Lkotlinx/coroutines/flow/Flow;Lkotlinx/coroutines/CoroutineScope;Landroid/content/Context;Landroid/content/Context;)Lkotlinx/coroutines/flow/ReadonlyStateFlow;',
        '    move-result-object v13', f'    new-instance v3, L{MODEL};',
        f'    invoke-direct {{v3, v4, v5, v13}}, L{MODEL};-><init>(L{COM}SecPanelBackgroundDisplayInteractor;L{COM}SecPanelBackgroundCommonInteractor;Lkotlinx/coroutines/flow/ReadonlyStateFlow;)V',
        '    return-object v3', '.end method']
    return '\n'.join(code), metadata


def patch_sources(sources):
    # Reject changed and already-patched input, never merely search/replace it.
    if set(sources) != set(PINS): raise ValueError('Exact pinned donor set required')
    for path, text in sources.items():
        if hashlib.sha256(text.encode()).hexdigest() != PINS[path]: raise ValueError('Wrong donor '+path)
    changed = {}
    model_path = BASE + MODEL + '.smali'
    text = replace_once(sources[model_path], f'L{COM}SecPanelBackgroundCommonInteractor;)V',
                        f'L{COM}SecPanelBackgroundCommonInteractor;Lkotlinx/coroutines/flow/ReadonlyStateFlow;)V')
    text = replace_once(text, f'    iget-object v0, p2, L{COM}SecPanelBackgroundCommonInteractor;->maxAlpha:Lkotlinx/coroutines/flow/ReadonlyStateFlow;',
                        '    move-object v0, p3')
    changed[model_path] = text
    factory_path = BASE + FACTORY + '.smali'
    changed[factory_path] = replace_once(sources[factory_path], 'create()L'+MODEL+';', 'create(Landroid/content/Context;)L'+MODEL+';')
    binder_path = BASE + BINDER + '.smali'
    old = f'    invoke-interface {{p3}}, L{FACTORY};->create()L{MODEL};'
    new = '    invoke-virtual {p2}, Landroid/view/View;->getContext()Landroid/content/Context;\n\n    move-result-object v0\n\n'+f'    invoke-interface {{p3, v0}}, L{FACTORY};->create(Landroid/content/Context;)L{MODEL};'
    changed[binder_path] = replace_once(sources[binder_path], old, new)
    provider_path = BASE + PROVIDER + '.smali'
    replacement, metadata = factory_method(sources)
    matches = re.findall(r'\.method public final create\(\)L'+re.escape(MODEL)+r';.*?\.end method', sources[provider_path], re.S)
    if len(matches) != 1: raise ValueError('Wrong model factory method')
    changed[provider_path] = replace_once(sources[provider_path], matches[0], replacement)
    return changed, metadata


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--donor',type=Path,default=W)
    args=parser.parse_args()
    if args.output.exists() or args.output.is_symlink(): parser.error('Output must be new')
    sources=load_donor(args.donor)
    changed, bindings=patch_sources(sources)
    helper=ROOT/'tools/oneui/normal_panel_tint/NormalPanelTint.java'
    args.output.mkdir(parents=True)
    output_pins={}
    for path,text in changed.items():
        name=Path(path).name
        with (args.output/name).open('x') as stream: stream.write(text)
        output_pins[name]=hashlib.sha256(text.encode()).hexdigest()
    with (args.output/helper.name).open('x') as stream:stream.write(helper.read_text())
    output_pins[helper.name]=hashlib.sha256(helper.read_bytes()).hexdigest()
    receipt={'state':'HOST_ONLY_SOURCE_PROPOSAL_NO_DONOR_DEX_NO_APK_NOT_RELEASED',
       'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
       'donor_pins':PINS,'output_pins':output_pins,'bindings':bindings,
       'changed_methods':[MODEL+'.<init>',FACTORY+'.create signature',BINDER+'.<init>',PROVIDER+'.create'],
       'unchanged':'Common0.95/shouldBeGone/classifier/RGB/resources/accessibility/stock filter/capture/cache/auth',
       'configuration_tuple':'uiMode,themeSeq,assetsSeq (not orientation)',
       'limits':'Java helper source requires exact donor ABI compilation/D8 and actual APK class/member/signature review later. JVM boundary models cannot prove Android coroutine scheduling/flow activation/dependency initialization/same-frame bouncer fallback or appearance. No APK assembly or phone action.'}
    with (args.output/'receipt.json').open('x') as stream:stream.write(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
