"""Opt-in evidence-gated luminous core, no optical recovery claim."""
import unittest
import cv2,numpy as np
from PIL import Image
from app.effects import aplicar
from app.nucleo_luminoso import process

def fixture():
    a=np.full((384,384,3),[35,20,16],np.uint8)
    cv2.line(a,(55,90),(220,90),(248,205,92),8,cv2.LINE_AA)
    cv2.line(a,(75,145),(75,325),(100,220,248),12,cv2.LINE_AA)
    cv2.circle(a,(270,255),45,(248,205,92),8,cv2.LINE_AA)
    cv2.ellipse(a,(280,100),(48,25),20,0,360,(100,220,248),7,cv2.LINE_AA)
    return a,cv2.GaussianBlur(a,(0,0),2.0)

class LuminousCore(unittest.TestCase):
    def test_core_profile_and_abstention(self):
        a,b=fixture();before=b.copy()
        q,mask,segments=process(b)
        self.assertEqual(len(segments),2)
        self.assertTrue(np.array_equal(before,b))
        self.assertGreater(cv2.PSNR(a,q),cv2.PSNR(a,b)+.5)
        self.assertFalse(np.any((np.any(q!=b,2))&~mask))
        self.assertFalse(np.any(((q==0)|(q==255))&~((b==0)|(b==255))))
        self.assertTrue(np.array_equal(q[180:340,210:340],b[180:340,210:340]))
        self.assertTrue(np.array_equal(q[30:160,220:350],b[30:160,220:350]))
        flat=np.full((80,80,3),64,np.uint8);out,mask,segments=process(flat)
        self.assertEqual(len(segments),0);self.assertTrue(np.array_equal(out,flat))
    def test_recipe_opt_in_and_alpha(self):
        _,b=fixture();rgba=np.array(Image.fromarray(b).convert("RGBA"))
        rgba[80:105,110:130,3]=0;im=Image.fromarray(rgba)
        self.assertTrue(np.array_equal(np.array(aplicar(im,[])),rgba))
        self.assertTrue(np.array_equal(np.array(aplicar(im,[{"op":"nucleo_luminoso","valor":0}])),rgba))
        out=np.array(aplicar(im,[{"op":"nucleo_luminoso","valor":1}]))
        self.assertTrue(np.array_equal(out[...,3],rgba[...,3]))
        self.assertTrue(np.array_equal(out[76:109,106:134],rgba[76:109,106:134]))
        self.assertTrue(np.any(out[140:330,65:90,:3]!=rgba[140:330,65:90,:3]))
if __name__=="__main__":unittest.main()
