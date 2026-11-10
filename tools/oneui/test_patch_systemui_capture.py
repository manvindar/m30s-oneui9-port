import hashlib,os,unittest
from pathlib import Path
import patch_systemui_capture as patch

class ProviderTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  fixture=os.environ.get('ONEUI_CAPTURE_PROVIDER')
  if not fixture:raise RuntimeError('ONEUI_CAPTURE_PROVIDER must select the actual pinned decoded donor class')
  cls.original=Path(fixture).read_text()
 def test_large_scene_avoids_bitmap_reply(self):
  candidate=patch.patch_provider(self.original)
  self.assertNotIn('Lcom/samsung/android/view/SemWindowManager;->screenshot',candidate)
  self.assertIn('Lm30s/SceneCapture;->capture(Landroid/content/Context;)Landroid/graphics/Bitmap;',candidate)
 def test_constructor_and_everything_outside_capture_are_retained(self):
  anchor='.method public final getScreenShot()Landroid/graphics/Bitmap;'
  at=self.original.index(anchor)
  self.assertEqual(self.original[:at],patch.patch_provider(self.original)[:at])
 def test_wrong_and_repatched_source_rejected(self):
  with self.assertRaises(ValueError):patch.patch_provider(self.original+'\n')
  with self.assertRaises(ValueError):patch.patch_provider(patch.patch_provider(self.original))


class ZipPreservationTests(unittest.TestCase):
 def test_replacement_keeps_other_members_offsets_and_required_version(self):
  import io,struct,zipfile
  from test_patch_camera_lens import synthetic_apk
  from patch_camera_lens import verify_splice
  raw=synthetic_apk();dex=b'candidate-dex'*100
  candidate=patch.splice_capture(raw,dex);verify_splice(raw,candidate,{'classes2.dex':dex})
  with zipfile.ZipFile(io.BytesIO(candidate)) as z:
   info=z.getinfo('classes2.dex')
   self.assertEqual(struct.unpack_from('<H',candidate,info.header_offset+4)[0],info.extract_version)
   self.assertEqual(z.read('classes2.dex'),dex)

if __name__=='__main__':unittest.main()
