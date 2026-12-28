import unittest
from unittest.mock import patch
from test_creative_cain import img
from app import creative,effects,planning_r24
from app.graph import hash_image
class R24(unittest.TestCase):
 def test_r24_real_paths(self):
  a=img();q=creative.propose(a)
  self.assertEqual(q['planning_engine'],'CAIN R24')
  self.assertEqual(sum(x['verified'] for x in q['planning_receipts']),12)
  self.assertEqual(q['creative_evaluation_count'],12)
  self.assertEqual(len(q['proposals']),3)
  self.assertTrue(any(p['recipe'][-1]['valor'] not in (1.055,1.11) for p in q['proposals']))
  for p in q['proposals']:self.assertEqual(hash_image(effects.aplicar(a,p['recipe'])),p['output_sha'])
 def test_known_first_and_gain_gate(self):
  a=img();q=creative.calibrar_com_cain(a,a)
  self.assertEqual(q['cain']['status'],'not_needed');self.assertEqual(q['erro_final'],0)
  t=effects.aplicar(a,[{'op':'contraste','valor':1.18},{'op':'brilho','valor':1.10},{'op':'saturacao','valor':1.18}])
  known=effects.calibrar(a,t);r=creative.calibrar_com_cain(a,t)
  self.assertLessEqual(r['erro_final'],known['erro_final'])
  # Controlled exhaustion: actual R24 and pixels, only native search result replaced with identity.
  with patch('app.effects.calibrar',return_value={'receita':[],'erro_base':effects.erro(a,t),'erro_final':effects.erro(a,t),'candidatos':1,'melhorou':False}):
   r=creative.calibrar_com_cain(a,t)
   self.assertEqual(r['cain']['status'],'verified_gain');self.assertEqual(r['origem'],'CAIN R24')
   self.assertEqual(hash_image(effects.aplicar(a,r['receita'])),r['cain']['output_sha'])
 def test_fallback_truth(self):
  with patch('app.planning_r24.proposals',side_effect=ValueError('offline')):
   r=creative.propose(img());self.assertEqual(r['planning_engine'],'R19 known fallback');self.assertEqual(r['planning_receipts'],[])
