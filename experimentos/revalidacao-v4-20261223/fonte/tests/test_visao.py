import os
import unittest
from PIL import Image,ImageDraw
from app import visao

class TestDependenciasVisao(unittest.TestCase):
    def test_disponibilidade(self):
        d=visao.disponibilidade()
        self.assertEqual(set(d),{"numpy","cv2","skimage"})
        if os.environ.get("FOTON_EXIGIR_VISAO")=="1":
            self.assertTrue(all(x["disponivel"] for x in d.values()),d)

@unittest.skipUnless(all(x["disponivel"] for x in visao.disponibilidade().values()),"motores opcionais ausentes")
class TestVisao(unittest.TestCase):
    def setUp(self):
        self.a=Image.new("RGB",(64,64),(40,80,100))
        ImageDraw.Draw(self.a).rectangle((12,12,35,35),fill=(220,210,200))
    def test_identidade(self):
        r=visao.comparar(self.a,self.a)
        self.assertAlmostEqual(r["ssim"],1)
        self.assertAlmostEqual(r["delta_e_2000_medio"],0)
        self.assertAlmostEqual(r["iou_bordas"],1)
    def test_mudanca(self):
        b=Image.new("RGB",self.a.size,(255,255,255))
        r=visao.comparar(self.a,b)
        self.assertLess(r["ssim"],1);self.assertGreater(r["delta_e_2000_medio"],0)
        self.assertEqual(r["iou_bordas"],0)
    def test_analisar(self):
        m,mapa=visao.analisar(self.a)
        self.assertGreater(m["variancia_laplaciano"],0)
        self.assertGreater(m["fracao_bordas"],0);self.assertEqual(mapa.size,self.a.size)
    def test_filtros(self):
        for fn in (visao.realce_local,visao.reduzir_ruido):
            b=fn(self.a);self.assertEqual(b.size,self.a.size);self.assertEqual(b.getchannel("A").getextrema(),(255,255))
    def test_rejeicoes(self):
        with self.assertRaises(ValueError):visao.comparar(self.a,Image.new("RGB",(12,12)))
        with self.assertRaises(ValueError):visao.realce_local(Image.new("RGBA",(20,20)))
        with self.assertRaises(ValueError):visao.reduzir_ruido(self.a,0)
