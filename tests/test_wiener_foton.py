import unittest,tempfile,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from app.mesa_wiener import analisar_regioes,gerar_candidato,exportar_candidato
from app.wiener_calibrado import wiener_calibrado

class WienerFoton(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cv2.setNumThreads(1)
        a=np.full((507,704,3),25,np.uint8)
        cv2.rectangle(a,(65,50),(291,196),(160,190,210),-1)
        cv2.rectangle(a,(390,45),(636,185),(240,170,65),7)
        cv2.line(a,(55,270),(305,270),(220,210,150),5)
        cv2.line(a,(55,310),(305,420),(80,210,240),5)
        cv2.circle(a,(525,370),70,(220,200,85),7)
        cv2.circle(a,(525,370),31,(120,190,220),-1)
        cls.truth=a;cls.im=Image.fromarray(cv2.GaussianBlur(a,(0,0),1.6)).convert("RGBA")
        cls.diag=analisar_regioes(cls.im);cls.roi=next(r["roi_px"] for r in cls.diag["regioes"] if r["elegivel_diagnostico"])
    def test_canonical_bytes_and_zero(self):
        from app import wiener_calibrado as m
        self.assertEqual(hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest(),"1add6a8da2c79b31a1f21b626ebff735b781511213770ecfa9312ba3999bb227")
        a=np.asarray(self.im.convert("RGB"))[:,:,::-1].copy();out,n=wiener_calibrado(a,1.6,.04,None,intensidade=0)
        self.assertEqual(n["status"],"abstido");self.assertTrue(np.array_equal(a,out))
    def test_roi_candidate_preserves_outside(self):
        out,info=gerar_candidato(self.im,self.roi,1.6,.04,1.6,.03,0.,"fixture sigma1.6")
        self.assertEqual(info["status"],"candidato");self.assertGreater(info["pixels_alterados_apos_margem"],0)
        a,b=np.asarray(self.im),np.asarray(out);x,y,w,h=self.roi;guard=np.ones(a.shape[:2],bool);guard[y:y+h,x:x+w]=False
        self.assertTrue(np.array_equal(a[guard],b[guard]));self.assertTrue(np.array_equal(a[...,3],b[...,3]));self.assertGreater(cv2.PSNR(self.truth,b[...,:3]),cv2.PSNR(self.truth,a[...,:3]))
    def test_gate_and_export(self):
        out,meta=gerar_candidato(self.im,self.roi,1.6,.04,.7,.03,0.,"fixture mismatch")
        self.assertEqual(meta["status"],"abstido");self.assertTrue(np.array_equal(np.asarray(out),np.asarray(self.im)))
        with self.assertRaises(ValueError):gerar_candidato(self.im,self.roi,1.6,.04,1.6,.03,0.,"")
        a=np.array(self.im);x,y,w,h=self.roi;a[y,x,3]=0;partial=Image.fromarray(a);o,m=gerar_candidato(partial,self.roi,1.6,.04,1.6,.03,0.,"fixture alpha");self.assertEqual(m["status"],"abstido");self.assertTrue(np.array_equal(np.asarray(o),a))
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"original.png";dst=Path(td)/"candidate.png";self.im.save(src);old=src.read_bytes();self.assertRaises(ValueError,exportar_candidato,out,meta,dst,src)
            candidate,ok=gerar_candidato(self.im,self.roi,1.6,.04,1.6,.03,0.,"fixture sigma1.6")
            self.assertRaises(ValueError,exportar_candidato,candidate,ok,src,src);exportar_candidato(candidate,ok,dst,src);self.assertEqual(src.read_bytes(),old);self.assertRaises(ValueError,exportar_candidato,candidate,ok,dst,src)
            with Image.open(dst) as z:self.assertTrue(np.array_equal(np.asarray(z),np.asarray(candidate)))

if __name__=="__main__":unittest.main()
