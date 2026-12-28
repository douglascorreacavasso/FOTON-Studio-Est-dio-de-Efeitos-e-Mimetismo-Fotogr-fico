import unittest,tempfile,pathlib,copy,json
from PIL import Image,ImageDraw
from app import creative,effects
from app.graph import hash_image
def img(phase=0):
 im=Image.new('RGBA',(128,96))
 im.putdata([(min(245,20+(x*2+y+phase)%210),min(250,35+(2*y+x+phase)%190),min(250,45+(x+y*2+phase)%180),0 if x<6 else 255) for y in range(96) for x in range(128)])
 ImageDraw.Draw(im).rectangle((20,20,70,55),fill=(40,145,210,255));return im
class TestCreative(unittest.TestCase):
 def test_actual_variants_and_budget(self):
  a=img();h=hash_image(a);r=creative.propose(a);self.assertEqual(r['status'],'proposals');self.assertGreaterEqual(len(r['proposals']),2);self.assertEqual(r['baseline']['evaluation_count'],r['creative_evaluation_count']);self.assertEqual(hash_image(a),h);self.assertTrue(r['gate_proof']['receipt_retained'])
  bs={x['preview_sha'] for x in r['baseline']['recipes']}
  for p in r['proposals']:
   self.assertNotIn(p['preview_sha'],bs);self.assertEqual(len(p['recipe']),3);self.assertTrue(p['gate']['pass']);self.assertEqual(hash_image(effects.aplicar(a,p['recipe'])),p['output_sha']);self.assertEqual(effects.aplicar(a,p['recipe']).getchannel('A').tobytes(),a.getchannel('A').tobytes())
 def test_target_and_abstention(self):
  a=img();t=effects.aplicar(a,[{'op':'contraste','valor':1.18},{'op':'brilho','valor':1.10},{'op':'saturacao','valor':1.18}]);r=creative.propose(a,t);self.assertEqual(r['baseline']['evaluation_count'],r['creative_evaluation_count']);self.assertTrue(r['proposals'],r['status'])
  for p in r['proposals']:self.assertLess(p['full_target_error'],r['full_baseline_identity_error'])
  self.assertEqual(creative.propose(Image.new('RGBA',(32,32),(70,80,90,255)))['status'],'abstain_insufficient_visual_variance')
  with self.assertRaises(ValueError):creative.propose(a,Image.new('RGBA',(16,16)))
 def test_feedback_isolation(self):
  with tempfile.TemporaryDirectory() as tmp:
   m=creative.Memory(pathlib.Path(tmp)/'cain.sqlite');a=img();r=creative.propose(a,memory=m);self.assertFalse(m.path.exists());v=r['proposals'][0];self.assertTrue(m.record(a,None,r,v['candidate'],True));r2=creative.propose(a,memory=m);self.assertEqual(r2['gate_proof']['feedback_samples'],1);self.assertEqual(r2['proposals'][0]['features'],v['features']);self.assertEqual(r2['proposals'][0]['gate']['preference'],'explicit_same_project_feedback')
   b=img(7);rb=creative.propose(b,memory=m);self.assertEqual(rb['gate_proof']['feedback_samples'],0)
   with self.assertRaises(ValueError):m.record(b,None,r,v['candidate'],True)
   self.assertTrue(m.record(a,None,r2,r2['proposals'][0]['candidate'],False));r3=creative.propose(a,memory=m);self.assertEqual(r3['gate_proof']['preference_state'],'contradiction')
if __name__=='__main__':unittest.main()
