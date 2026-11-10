"""Regressions for actual v4e sleep and exact-process startup completion."""
from pathlib import Path
import warnings
import unittest
F=Path(__file__).with_name('fixtures')/'shade-startup-v4e'

class StartupObservationTests(unittest.TestCase):
 def setUp(self):
  try:import shade_startup_observation as module
  except ModuleNotFoundError:self.fail('Host startup/power observer is not implemented')
  self.m=module;self.power=(F/'power-dozing.txt').read_text();self.log=(F/'startup-sleep.log').read_text()
 def awake(self):
  return self.power.replace('mWakefulness=Dozing','mWakefulness=Awake').replace('mWakefulnessChanging=true','mWakefulnessChanging=false').replace('mLastWakeTime=29419445','mLastWakeTime=29434000')
 def test_actual_failed_power_is_not_awake(self):
  p=self.m.parse_power(self.power);self.assertEqual(p.phase,'Dozing');self.assertTrue(p.changing);self.assertFalse(p.awake)
 def test_foreign_numeric_or_awake_field_cannot_supply_top_level_power(self):
  p=self.m.parse_power(self.power+'Other power service:\n  mWakefulness=Awake\nmWakefulness=3\n');self.assertFalse(p.awake)
 def test_missing_duplicate_or_ambiguous_power_fields_stop(self):
  for raw in [self.power.replace('  mWakefulness=Dozing\n',''),self.power.replace('  mWakefulness=Dozing','  mWakefulness=Dozing\n  mWakefulness=Awake'),self.power+self.power]:
   with self.subTest(raw=raw),self.assertRaises(self.m.StartupStateError):self.m.parse_power(raw)
 def test_changing_awake_cannot_admit_scene(self):
  p=self.m.parse_power(self.awake().replace('mWakefulnessChanging=false','mWakefulnessChanging=true'));self.assertFalse(p.awake)
 def test_malformed_power_enum_boolean_or_time_stop(self):
  for raw in [self.power.replace('Dozing','Awakey'),self.power.replace('Changing=true','Changing=1'),self.power.replace('29432566','-1')]:
   with self.subTest(raw=raw),self.assertRaises(self.m.StartupStateError):self.m.parse_power(raw)
 def test_actual_exact_pid_schedule_and_caller_yield_request_time(self):
  e=self.m.startup_restore(self.log,'930','5432');self.assertEqual(e.event_time,29432566);self.assertEqual(len(e.lines),5)
 def test_missing_start_return_or_callback_or_application_effect_stays_pending(self):
  lines=self.log.splitlines()
  for i in range(5):
   with self.subTest(i=i):self.assertIsNone(self.m.startup_restore('\n'.join(lines[:i]+lines[i+1:]),'930','5432'))
 def test_foreign_trial_or_system_server_markers_cannot_admit(self):
  self.assertIsNone(self.m.startup_restore(self.log,'999','5432'));self.assertIsNone(self.m.startup_restore(self.log,'930','999'))
 def test_duplicate_any_startup_marker_is_ambiguous(self):
  for line in self.log.splitlines():
   with self.subTest(line=line),self.assertRaises(self.m.StartupStateError):self.m.startup_restore(self.log+'\n'+line,'930','5432')
 def test_reordered_or_reversed_timestamp_markers_stop(self):
  lines=self.log.splitlines();lines[1],lines[2]=lines[2],lines[1]
  with self.assertRaises(self.m.StartupStateError):self.m.startup_restore('\n'.join(lines),'930','5432')
  bad=self.log.replace('23:09:18.333','23:09:19.333')
  with self.assertRaises(self.m.StartupStateError):self.m.startup_restore(bad,'930','5432')
 def test_actual_changing_sleep_is_not_terminal(self):
  e=self.m.startup_restore(self.log,'930','5432');self.assertFalse(self.m.restoration_settled(self.m.parse_power(self.power),e))
 def test_settled_application_sleep_must_match_exact_callback_request(self):
  e=self.m.startup_restore(self.log,'930','5432');stable=self.power.replace('mWakefulnessChanging=true','mWakefulnessChanging=false')
  self.assertTrue(self.m.restoration_settled(self.m.parse_power(stable),e))
  self.assertFalse(self.m.restoration_settled(self.m.parse_power(stable.replace('29432566','29432567')),e))
  self.assertFalse(self.m.restoration_settled(self.m.parse_power(stable.replace('Reason=application','Reason=timeout')),e))
 def test_before_after_awake_requires_same_sleep_wake_epoch(self):
  p=self.m.parse_power(self.awake());q=self.m.parse_power(self.awake().replace('29434000','29435000'));self.assertFalse(self.m.same_awake_epoch(p,q));self.assertTrue(self.m.same_awake_epoch(p,p))
 def test_actual_launcher_context_is_coherent_but_power_still_rejects_scene(self):
  window=(F/'window-home.txt').read_text();activity=(F/'activity-home.txt').read_text()
  self.assertTrue(self.m.foreground_launcher(window,activity));self.assertFalse(self.m.parse_power(self.power).awake)
 def test_duplicate_foreign_missing_or_keyguard_foreground_cannot_admit(self):
  w=(F/'window-home.txt').read_text();a=(F/'activity-home.txt').read_text()
  for ww,aa in [(w+w,a),(w,a+a),('',a),(w,a.replace('mKeyguardShowing=false','mKeyguardShowing=true')),(w.replace('com.sec.android.app.launcher','foreign.app'),a)]:
   with self.subTest(w=ww,a=aa):self.assertFalse(self.m.foreground_launcher(ww,aa))

 def window(self, raw):
  self.assertTrue(hasattr(self.m,'window_awake'),'Own window readiness is not implemented')
  return self.m.window_awake(raw)
 def test_calendar_parse_has_no_yearless_warning(self):
  with warnings.catch_warnings():
   warnings.simplefilter('error', DeprecationWarning)
   try:self.assertIsNotNone(self.m.startup_restore(self.log,'930','5432'))
   except DeprecationWarning:self.fail('Calendar parse must use an explicit comparison year')
 def test_actual_window_delegate_is_going_to_sleep(self):
  self.assertFalse(self.window((F/'window-home.txt').read_text()))
 def test_window_ready_requires_one_complete_own_delegate(self):
  raw=(F/'window-home.txt').read_text()
  for bad in [raw+raw,raw.replace('      screenState=SCREEN_STATE_ON\n',''),raw.replace('    KeyguardServiceDelegate','    ForeignDelegate')]:
   with self.subTest(raw=bad),self.assertRaises(self.m.StartupStateError):self.window(bad)
 def test_stable_window_requires_on_awake_and_unlocked(self):
  raw=(F/'window-home.txt').read_text().replace('INTERACTIVE_STATE_GOING_TO_SLEEP','INTERACTIVE_STATE_AWAKE')
  self.assertTrue(self.window(raw))
  for bad in [raw.replace('SCREEN_STATE_ON','SCREEN_STATE_OFF'),raw.replace('showing=false','showing=true'),raw.replace('inputRestricted=false','inputRestricted=true')]:
   with self.subTest(raw=bad):self.assertFalse(self.window(bad))

if __name__=='__main__':unittest.main()
