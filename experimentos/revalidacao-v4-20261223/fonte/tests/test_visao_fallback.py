import unittest
import numpy as np
from PIL import Image, ImageDraw
from app import visao
from app.visao_fallback import ssim_rgb8,rgb2lab_d65,delta_e_2000

class TestFallbackOptics(unittest.TestCase):
    def test_sharma(self):
        # Sharma, Wu and Dalal (2005), selected published validation pairs.
        x=np.array([[50,2.6772,-79.7751,50,0,-82.7485,2.0425],[50,0,0,50,-1,2,2.3669],[50,2.49,-.001,50,-2.49,.0009,7.1792],[50,2.49,-.001,50,-2.49,.001,7.1792],[50,2.49,-.001,50,-2.49,.0011,7.2195],[50,-.001,2.49,50,.001,-2.49,4.8045],[50,-.001,2.49,50,.0011,-2.49,4.7461]])
        np.testing.assert_allclose(delta_e_2000(x[:,:3],x[:,3:6]),x[:,6],atol=5.1e-5,rtol=0)
        np.testing.assert_allclose(delta_e_2000(x[:,3:6],x[:,:3]),x[:,6],atol=5.1e-5,rtol=0)
    def test_ssim_constant(self):
        a=np.full((7,7,3),40,np.uint8);b=np.full_like(a,100);c=(.01*255)**2
        self.assertAlmostEqual(ssim_rgb8(a,b),(2*40*100+c)/(40**2+100**2+c),places=12)
        self.assertEqual(ssim_rgb8(a,a),1)
    def test_ssim_against_brute_force(self):
        r=np.random.default_rng(17);a=r.integers(0,256,(15,19,3),dtype=np.uint8);b=r.integers(0,256,a.shape,dtype=np.uint8)
        vals=[];c1=6.5025;c2=58.5225
        for i in range(3,a.shape[0]-3):
            for j in range(3,a.shape[1]-3):
                for k in range(3):
                    x=a[i-3:i+4,j-3:j+4,k].flatten().astype(float);y=b[i-3:i+4,j-3:j+4,k].flatten().astype(float)
                    ux,uy=x.mean(),y.mean();vx,vy=x.var(ddof=1),y.var(ddof=1);vxy=np.cov(x,y,ddof=1)[0,1]
                    vals.append((2*ux*uy+c1)*(2*vxy+c2)/((ux*ux+uy*uy+c1)*(vx+vy+c2)))
        self.assertAlmostEqual(ssim_rgb8(a,b),float(np.mean(vals)),places=12)
    def test_lab_reference_white_black(self):
        out=rgb2lab_d65(np.array([[0,0,0],[255,255,255]],np.uint8))
        np.testing.assert_allclose(out[0],[0,0,0],atol=1e-9)
        np.testing.assert_allclose(out[1],[100,0,0],atol=.006)
        self.assertEqual(float(delta_e_2000(out[0],out[0])),0)
    def test_edges_and_identity(self):
        a=Image.new("RGB",(64,64),(40,80,100));ImageDraw.Draw(a).rectangle((12,12,35,35),fill=(220,210,200))
        r=visao.comparar(a,a)
        self.assertAlmostEqual(r["ssim"],1);self.assertAlmostEqual(r["delta_e_2000_medio"],0);self.assertEqual(r["iou_bordas"],1)
        b=Image.new("RGB",a.size,(255,255,255));r=visao.comparar(a,b);self.assertLess(r["ssim"],1);self.assertGreater(r["delta_e_2000_medio"],0);self.assertEqual(r["iou_bordas"],0)
    def test_empty_edges(self):
        a=Image.new("RGB",(7,7),(20,20,20))
        self.assertIsNone(visao.comparar(a,a)["iou_bordas"])
    def test_filters_and_canny(self):
        a=Image.new("RGB",(64,64),(40,80,100));ImageDraw.Draw(a).rectangle((12,12,35,35),fill=(220,210,200))
        m,edges=visao.analisar(a);self.assertGreater(m["fracao_bordas"],0);self.assertEqual(edges.size,a.size)
        for f in (visao.realce_local,visao.reduzir_ruido):
            b=f(a);self.assertEqual(b.size,a.size);self.assertEqual(b.getchannel("A").getextrema(),(255,255))
    def test_invalid(self):
        with self.assertRaises(ValueError):ssim_rgb8(np.zeros((6,6,3),np.uint8),np.zeros((6,6,3),np.uint8))
        with self.assertRaises(ValueError):visao.comparar(Image.new("RGB",(6,6)),Image.new("RGB",(6,6)))
        with self.assertRaises(ValueError):visao.comparar(Image.new("RGB",(10,10)),Image.new("RGB",(11,11)))
        with self.assertRaises(ValueError):visao.realce_local(Image.new("RGBA",(20,20)))
        with self.assertRaises(ValueError):visao.reduzir_ruido(Image.new("RGB",(20,20)),0)
        with self.assertRaises(ValueError):delta_e_2000([1,2,np.nan],[1,2,3])
