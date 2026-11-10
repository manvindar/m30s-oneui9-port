"""Real JVM coroutine Job ownership tests; no donor DEX/APK/device use."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
BOUNDARY=ROOT/'tools/oneui/normal_panel_tint'
LIBS=[Path('/Users/manvindar.singh/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/1.9.20/e58b4816ac517e9cc5df1db051120c63d4cde669/kotlin-stdlib-1.9.20.jar'),Path('/Users/manvindar.singh/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlinx/kotlinx-coroutines-core-jvm/1.6.4/2c997cd1c0ef33f3e751d3831929aeff1390cb30/kotlinx-coroutines-core-jvm-1.6.4.jar')]
LIB_PINS={'/Users/manvindar.singh/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/1.9.20/e58b4816ac517e9cc5df1db051120c63d4cde669/kotlin-stdlib-1.9.20.jar': '28a35bcdff46d864f80f346a617e486284b208d17378c41900dfb1de95a90e6c', '/Users/manvindar.singh/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlinx/kotlinx-coroutines-core-jvm/1.6.4/2c997cd1c0ef33f3e751d3831929aeff1390cb30/kotlinx-coroutines-core-jvm-1.6.4.jar': 'c24c8bb27bb320c4a93871501a7e5e0c61607638907b197aef675513d4c820be'}
class LifetimeTests(unittest.TestCase):
 def test_real_job_recreation_retirement_and_late_publications(self):
  source=BOUNDARY/'TintLifetime.java'
  self.assertTrue(source.exists(),'Missing bounded owner: application-scope collectors cannot retire')
  for jar in LIBS:
   self.assertTrue(jar.is_file(),str(jar))
   self.assertEqual(hashlib.sha256(jar.read_bytes()).hexdigest(),LIB_PINS[str(jar)])
  cp=':'.join(map(str,LIBS))
  with tempfile.TemporaryDirectory() as tmp:
   compiled=subprocess.run(['javac','--release','8','-cp',cp,'-d',tmp,str(source),str(BOUNDARY/'TestTintLifetime.java')],capture_output=True,text=True)
   self.assertEqual(compiled.returncode,0,compiled.stderr)
   run=subprocess.run(['java','-cp',tmp+':'+cp,'m30s.TestTintLifetime'],capture_output=True,text=True,timeout=30)
   self.assertEqual(run.returncode,0,run.stdout+run.stderr)
   self.assertIn('production lifetime assertions using real JVM coroutine Jobs',run.stdout)
   for name,mutated,failure in [
    ('retain-context',source.read_text().replace('current=null;lease.value=null;', 'current=null;'), 'retirement clears actual view context'),
    ('omit-cancel',source.read_text().replace('fallback.run();lease.job.cancel(null);','fallback.run();'), 'retirement cancels owned child'),
    ('propagate-fault',source.read_text().replace('cancel(null);return false;', 'return super.childCancelled(failure);'), 'tint collector failure must not cancel donor lifecycle')]:
    work=Path(tmp)/name;work.mkdir();mutant=work/'TintLifetime.java';mutant.write_text(mutated)
    result=subprocess.run(['javac','--release','8','-cp',cp,'-d',str(work),str(mutant),str(BOUNDARY/'TestTintLifetime.java')],capture_output=True,text=True)
    self.assertEqual(result.returncode,0,result.stderr)
    rejected=subprocess.run(['java','-cp',str(work)+':'+cp,'m30s.TestTintLifetime'],capture_output=True,text=True,timeout=30)
    self.assertNotEqual(rejected.returncode,0,name)
    self.assertIn(failure,rejected.stderr)
   print(run.stdout.strip()+'; 3 ownership mutations rejected')
if __name__=='__main__':unittest.main()
