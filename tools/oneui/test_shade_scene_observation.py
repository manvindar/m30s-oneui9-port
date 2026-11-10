"""Catch coordinator-state mixing, ambiguous dumps and reused helper PASS."""
from pathlib import Path
import unittest


FIXTURES = Path(__file__).with_name('fixtures') / 'shade-panel'
START = '    com.android.systemui.shade.NotificationPanelViewController:\n'
END = '    CRITICAL dump took 0ms -- com.android.systemui.shade.NotificationPanelViewController'
PASS = ('11-09 22:31:34.123 23942 23942 I M30sSceneCapture: capture PASS '
        'uid=10168 domain=u:r:platform_app:s0:c512,c768 display=0 '
        'size=216x468 excluded=NotificationShade; secure=false elapsed_ns=100')


class ObservationTests(unittest.TestCase):
    def setUp(self):
        try:
            import shade_scene_observation as module
        except ModuleNotFoundError:
            self.fail('Requested bounded host observer is not implemented')
        self.module = module
        self.expanded = (FIXTURES / 'v4c-expanded.txt').read_text()
        self.collapsed = (FIXTURES / 'historical-collapsed.txt').read_text()

    def test_actual_v4c_panel_admitted_despite_foreign_coordinator_false(self):
        dump = self.expanded + '\n    foreign.coordinator:\n      panelExpanded: false\n'
        self.assertEqual(self.module.parse_panel(dump).phase, 'expanded')

    def test_actual_collapsed_panel_admitted_despite_foreign_coordinator_true(self):
        dump = self.collapsed + '\n    foreign.coordinator:\n      panelExpanded: true\n'
        self.assertEqual(self.module.parse_panel(dump).phase, 'collapsed')

    def test_actual_fraction_one_during_fling_is_transitioning(self):
        raw = (FIXTURES / 'historical-transition.txt').read_text()
        self.assertEqual(self.module.parse_panel(raw).phase, 'transitioning')

    def test_fraction_between_zero_and_one_never_ready(self):
        raw = self.expanded.replace('mExpandedFraction=1.0', 'mExpandedFraction=0.5')
        self.assertEqual(self.module.parse_panel(raw).phase, 'transitioning')

    def test_each_own_animation_or_tracking_flag_blocks_ready(self):
        for key in ['isClosing()', 'isTracking()', 'mExpanding',
                    'mIsExpandingOrCollapsing', 'mIsFlinging', 'mIsSpringBackAnimation']:
            with self.subTest(key=key):
                raw = self.expanded.replace(key + '=false', key + '=true')
                self.assertEqual(self.module.parse_panel(raw).phase, 'transitioning')

    def test_duplicate_sections_are_rejected(self):
        with self.assertRaises(self.module.SceneStateError):
            self.module.parse_panel(self.expanded + self.expanded)

    def test_duplicate_own_field_even_identical_is_rejected(self):
        raw = self.expanded.replace('mExpandedFraction=1.0', 'mExpandedFraction=1.0\n      mExpandedFraction=1.0')
        with self.assertRaises(self.module.SceneStateError): self.module.parse_panel(raw)

    def test_missing_field_cannot_be_borrowed_from_foreign_section(self):
        raw = self.expanded.replace('      mExpandedFraction=1.0\n', '')
        raw += '\n    foreign.panel:\n      mExpandedFraction=1.0\n'
        with self.assertRaises(self.module.SceneStateError): self.module.parse_panel(raw)

    def test_foreign_only_and_missing_or_wrong_footer_are_rejected(self):
        for raw in [self.expanded.replace(START, '    foreign.Controller:\n'),
                    self.expanded.replace(END, ''),
                    self.expanded.replace(END, END.replace('NotificationPanelViewController', 'ForeignController'))]:
            with self.subTest(raw=raw[-80:]):
                with self.assertRaises(self.module.SceneStateError): self.module.parse_panel(raw)

    def test_foreign_section_cannot_be_swallowed_into_own_block(self):
        raw = self.expanded.replace('    NotificationPanelView:\n', '    foreign.panel:\n    NotificationPanelView:\n')
        with self.assertRaises(self.module.SceneStateError): self.module.parse_panel(raw)

    def test_inconsistent_expanded_boolean_or_height_is_rejected(self):
        for raw in [self.expanded.replace('isPanelExpanded()=true', 'isPanelExpanded()=false'),
                    self.expanded.replace('mExpandedHeight=727.0', 'mExpandedHeight=0.0'),
                    self.collapsed.replace('mExpandedHeight=0.0', 'mExpandedHeight=1.0')]:
            with self.subTest(raw=raw[:60]):
                with self.assertRaises(self.module.SceneStateError): self.module.parse_panel(raw)

    def test_nonfinite_out_of_range_and_malformed_values_are_rejected(self):
        for value in ['nan', 'inf', '-1', '1.1', '1.0 trailing']:
            with self.subTest(value=value):
                raw = self.expanded.replace('mExpandedFraction=1.0', 'mExpandedFraction=' + value)
                with self.assertRaises(self.module.SceneStateError): self.module.parse_panel(raw)

    def test_startup_pass_cannot_become_interval_pass(self):
        result = self.module.capture_interval(PASS, '23942', PASS)
        self.assertEqual(len(result['startup_pass_lines']), 1)
        self.assertEqual(result['interval_pass_lines'], [])
        self.assertEqual(result['cache_reuse'], 'unproven')

    def test_new_exact_process_pass_belongs_to_interval(self):
        newer = PASS.replace('34.123', '35.456')
        result = self.module.capture_interval(PASS + '\n' + newer, '23942', PASS)
        self.assertEqual(result['interval_pass_lines'], [newer])

    def test_foreign_pid_pass_does_not_satisfy_entry_or_interval(self):
        raw = PASS.replace('23942 23942', '99999 23942')
        result = self.module.capture_interval(raw, '23942', '')
        self.assertFalse(result['startup_pass_lines'])
        self.assertFalse(result['interval_pass_lines'])

    def test_warning_after_earlier_pass_is_retained_as_failure(self):
        warning = '11-09 22:31:35.456 23942 23942 W M30sSceneCapture: capture rejected timeout'
        result = self.module.capture_interval(PASS + '\n' + warning, '23942', PASS)
        self.assertEqual(result['interval_failure_lines'], [warning])
        self.assertEqual(result['failure_lines'], [warning])

    def test_invalid_identity_size_exclusion_or_secure_flag_is_failure(self):
        for old, new in [('uid=10168', 'uid=0'), ('platform_app:', 'su:'),
                         ('display=0', 'display=1'), ('216x468', '216x467'),
                         ('NotificationShade', 'ForeignShade'), ('secure=false', 'secure=true')]:
            with self.subTest(new=new):
                line = PASS.replace(old, new)
                result = self.module.capture_interval(line, '23942', '')
                self.assertFalse(result['startup_pass_lines'])
                self.assertEqual(result['failure_lines'], [line])

    def test_interval_ring_loss_never_creates_a_new_pass(self):
        # A later ring snapshot retains only the previously seen helper line.
        result = self.module.capture_interval(PASS, '23942', 'unrelated\n' + PASS)
        self.assertFalse(result['interval_pass_lines'])

    def test_home_readiness_uses_own_collapsed_state_and_unlocked_launcher(self):
        window = 'mFocusedApp=com.sec.android.app.launcher/.activities.LauncherActivity'
        activity = ('topResumedActivity=com.sec.android.app.launcher/.activities.LauncherActivity\n'
                    'mKeyguardShowing=false')
        dump = self.collapsed + '\n    foreign.coordinator:\n      panelExpanded: true\n'
        self.assertTrue(self.module.home_scene_ready(window, activity, dump))
        self.assertFalse(self.module.home_scene_ready(window, activity, self.expanded))
        self.assertFalse(self.module.home_scene_ready(window, activity.replace('false', 'true'), dump))
        self.assertFalse(self.module.home_scene_ready(window + '\n' + window, activity, dump))

    def test_duplicate_pass_fields_and_warning_level_never_pass(self):
        for line in [PASS + ' secure=true', PASS + ' uid=0',
                     PASS.replace(' I M30sSceneCapture:', ' W M30sSceneCapture:')]:
            with self.subTest(line=line):
                result = self.module.capture_interval(line, '23942', '')
                self.assertFalse(result['startup_pass_lines'])
                self.assertEqual(result['failure_lines'], [line])


if __name__ == '__main__': unittest.main()
