"""Actual donor control-flow regressions for the host-only alpha proposal."""
import os
from pathlib import Path
import unittest

from test_smali_alpha_vm import invoke_suspend

BG = 0x7e0607d2
OVERLAY = 0x7e060927
CUSTOM = 'SecBlurCustomColorInteractor$hasCustomColorApplied$1.smali'
ALPHA = 'SecPanelBackgroundCommonInteractor$maxAlpha$1.smali'


class DonorAlphaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        location = os.environ.get('ONEUI_ALPHA_DONOR')
        if not location: raise RuntimeError('ONEUI_ALPHA_DONOR must select the pinned real donor interactor directory')
        cls.root = Path(location)
        cls.sources = {name: (cls.root / name).read_text() for name in [CUSTOM, ALPHA]}
        cls.gone = (cls.root.parents[1] / 'ui/viewmodel/SecCapturedBlurContainerViewModel$shouldBeGone$1.smali').read_text()

    def setUp(self):
        try:
            import patch_systemui_custom_alpha as patch
        except ModuleNotFoundError:
            self.fail('Scoped host-only donor correction is not implemented')
        self.patch = patch
        self.changed = patch.patch_sources(self.sources)

    def custom(self, source, bg=0xff0f0f0f, overlay=0x66252525, ui_mode=17,
               designer=False, minimal=False):
        fields = {'L$0': (ui_mode, 1, 5), 'Z$0': minimal,
                  'this$0': {'context': {'kind': 'context'}, 'updateBackgroundColor': {'kind': 'flow'}}}
        return invoke_suspend(source, fields, {BG: bg, OVERLAY: overlay}, designer=designer)[0]

    def alpha(self, source, color=0xffe9dfcd, custom=True, reduced=False,
              massive=False, tablet=False):
        return invoke_suspend(source, {'Z$0': reduced, 'Z$1': custom},
                              {BG: color, OVERLAY: color}, massive=massive, tablet=tablet)

    def test_exact_default_pair_already_noncustom_and_classifier_is_retained(self):
        self.assertFalse(self.custom(self.sources[CUSTOM]))
        self.assertFalse(self.custom(self.changed[CUSTOM]))
        self.assertEqual(self.sources[CUSTOM], self.changed[CUSTOM])

    def test_actual_shell_themed_color_remains_custom(self):
        self.assertTrue(self.custom(self.changed[CUSTOM], bg=0xffe9dfcd, overlay=0xffe9dfcd))

    def test_overlay_only_color_follows_stock_classifier_without_reinterpretation(self):
        self.assertFalse(self.custom(self.changed[CUSTOM], bg=0xff0f0f0f, overlay=0xffe9dfcd))
        self.assertTrue(self.custom(self.changed[CUSTOM], bg=0xff0f0f0f, overlay=0xff0f0f0f))

    def test_opaque_themed_alpha_uses_existing_point95_without_color_mutation(self):
        original, _ = self.alpha(self.sources[ALPHA])
        result, reads = self.alpha(self.changed[ALPHA])
        self.assertEqual(original, 1.0)
        self.assertAlmostEqual(result, .95, places=6)
        self.assertEqual(reads, [BG])

    def test_every_partial_alpha_is_preserved(self):
        for alpha in range(255):
            color = (alpha << 24) | 0xe9dfcd
            old, _ = self.alpha(self.sources[ALPHA], color=color)
            new, _ = self.alpha(self.changed[ALPHA], color=color)
            self.assertEqual(old, new, hex(color))

    def test_reduced_and_massive_tablet_branches_are_exact(self):
        for reduced, massive, tablet in [(True, False, False), (False, True, True), (True, True, True)]:
            old, _ = self.alpha(self.sources[ALPHA], reduced=reduced, massive=massive, tablet=tablet)
            new, _ = self.alpha(self.changed[ALPHA], reduced=reduced, massive=massive, tablet=tablet)
            self.assertEqual(old, new)

    def test_minimal_battery_and_night_ignore_guards_are_preserved(self):
        for ui_mode in [17, 33]:
            for designer in [False, True]:
                for minimal in [False, True]:
                    for bg, overlay in [(0xffe9dfcd, 0xffe9dfcd), (0xff0f0f0f, 0xff0f0f0f)]:
                        args = dict(bg=bg, overlay=overlay, ui_mode=ui_mode, designer=designer, minimal=minimal)
                        self.assertEqual(self.custom(self.sources[CUSTOM], **args),
                                         self.custom(self.changed[CUSTOM], **args))

    def test_stock_noncustom_fallback_and_gone_accessibility_guard_remain(self):
        value, _ = self.alpha(self.changed[ALPHA], custom=False)
        self.assertAlmostEqual(value, .3, places=6)
        for bouncer in [False, True]:
            for full_screen in [False, True]:
                result, _ = invoke_suspend(self.gone,
                    {'Z$0': bouncer, 'Z$1': full_screen, 'F$0': .95, 'Z$2': True}, {})
                self.assertTrue(result)
        result, _ = invoke_suspend(self.gone,
            {'Z$0': False, 'Z$1': False, 'F$0': .95, 'Z$2': False}, {})
        self.assertFalse(result)

    def test_bouncer_and_fullscreen_visibility_branches_follow_unchanged_donor(self):
        old_alpha, _ = self.alpha(self.sources[ALPHA])
        new_alpha, _ = self.alpha(self.changed[ALPHA])
        for bouncer, full_screen in [(True, False), (False, True), (True, True)]:
            fields = {'Z$0': bouncer, 'Z$1': full_screen, 'Z$2': False}
            old, _ = invoke_suspend(self.gone, {**fields, 'F$0': old_alpha}, {})
            new, _ = invoke_suspend(self.gone, {**fields, 'F$0': new_alpha}, {})
            self.assertEqual(old, new)
            self.assertFalse(new)
        old, _ = invoke_suspend(self.gone,
            {'Z$0': False, 'Z$1': False, 'F$0': old_alpha, 'Z$2': False}, {})
        self.assertTrue(old)  # The intended opaque panel entry barrier.

    def test_only_pinned_methods_change_and_wrong_or_repatched_sources_reject(self):
        for name in [CUSTOM, ALPHA]:
            anchor = '.method public final invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;'
            old, new = self.sources[name], self.changed[name]
            self.assertEqual(old.split(anchor)[0], new.split(anchor)[0])
            self.assertEqual(old.split('.end method')[-1], new.split('.end method')[-1])
        with self.assertRaises(ValueError): self.patch.patch_sources(self.changed)
        wrong = dict(self.sources); wrong[ALPHA] += '\n'
        with self.assertRaises(ValueError): self.patch.patch_sources(wrong)


if __name__ == '__main__': unittest.main()
