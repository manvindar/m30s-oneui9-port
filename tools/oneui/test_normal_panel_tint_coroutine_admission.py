"""Diagnostic real-coroutine admission counterexamples; never candidate inputs."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_normal_panel_tint_lifetime import LIBS,LIB_PINS,BOUNDARY
class CoroutineAdmissionTests(unittest.TestCase):
 def test_delayed_start_conflation_cancel_and_reattach_limits(self):
  for jar in LIBS:self.assertEqual(hashlib.sha256(jar.read_bytes()).hexdigest(),LIB_PINS[str(jar)])
  cp=':'.join(map(str,LIBS))
  with tempfile.TemporaryDirectory() as tmp:
   compiled=subprocess.run(['javac','--release','8','-cp',cp,'-d',tmp,str(BOUNDARY/'TestCoroutineAdmission.java')],capture_output=True,text=True)
   self.assertEqual(compiled.returncode,0,compiled.stderr)
   observed=subprocess.run(['java','-cp',tmp+':'+cp,'m30s.TestCoroutineAdmission'],capture_output=True,text=True,timeout=30)
   self.assertEqual(observed.returncode,0,observed.stdout+observed.stderr)
   self.assertIn('zero evaluations',observed.stdout)
   self.assertIn('real-coroutine admission-limit checks',observed.stdout)
   print(observed.stdout.strip())
if __name__=='__main__':unittest.main()
