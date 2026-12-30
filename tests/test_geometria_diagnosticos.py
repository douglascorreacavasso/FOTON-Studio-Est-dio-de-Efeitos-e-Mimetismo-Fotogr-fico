"""Structural diagnostics are read-only; evidence-gated geometry protects real curves."""
import unittest
import cv2,numpy as np
from PIL import Image
from app.effects import aplicar
from app.diagnostico_4k import diagnosticar
from app.diagnostico_estrutural import diagnosticar as estrutural
def fixture():
    a=np.full((512,704,3),25,np.uint8);cv2.rectangle(a,(65,50),(290,195),(160,190,220),-1)
    cv2.rectangle(a,(390,45),(635,185),(230,170,50),6,cv2.LINE_AA)
    cv2.line(a,(55,310),(305,420),(80,210,240),4,cv2.LINE_AA)
    cv2.circle(a,(525,370),71,(200,190,90),6,cv2.LINE_AA);cv2.circle(a,(525,370),31,(130,200,240),-1,cv2.LINE_AA);cv2.line(a,(55,270),(305,270),(230,220,150),3,cv2.LINE_AA)
    y,x=np.mgrid[:512,:704].astype(np.float32);mx=x.copy();mx[:,40:310]+=np.sin(y[:,40:310]/12)*1.3;my=y.copy();my[42:204,45:310]+=np.sin(x[42:204,45:310]/17)
    blur=cv2.GaussianBlur(cv2.remap(a,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101),(0,0),2.2)
    _,enc=cv2.imencode(".jpg",cv2.cvtColor(blur,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,72]);b=cv2.cvtColor(cv2.imdecode(enc,1),cv2.COLOR_BGR2RGB)
    return a,b
class Geometry(unittest.TestCase):
    def test_warp_and_curve(self):
        a,b=fixture();im=Image.fromarray(b).convert("RGBA");o=np.asarray(aplicar(im,[{"op":"geometria","valor":1}]))
        self.assertGreater(cv2.PSNR(a,o[...,:3]),cv2.PSNR(a,b)+.3)
        self.assertTrue(np.array_equal(o[275:465,430:620,:3],b[275:465,430:620]))
        self.assertTrue(np.array_equal(np.asarray(aplicar(im,[{"op":"geometria","valor":0}])),np.asarray(im)))
        rgba=np.asarray(im).copy();rgba[:,60:80,3]=100
        out=np.asarray(aplicar(Image.fromarray(rgba),[{"op":"geometria","valor":1}]))
        self.assertTrue(np.array_equal(out[:,56:84],rgba[:,56:84]))
    def test_diagnosis_read_only(self):
        _,b=fixture();before=b.copy();q=diagnosticar(b);r=estrutural(b)
        self.assertEqual(q["dimensoes"],[704,512]);self.assertGreater(len(r["regioes"]),0)
        self.assertTrue(np.array_equal(b,before))
if __name__=="__main__":unittest.main()
