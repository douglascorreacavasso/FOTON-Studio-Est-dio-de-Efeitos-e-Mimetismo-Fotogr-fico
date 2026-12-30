"""Regression for the optional detail operator."""
import unittest
import cv2
import numpy as np
from PIL import Image
from app.effects import aplicar
class RealceDetalhes(unittest.TestCase):
    def test_detail_exact_alpha_and_protected(self):
        y,x=np.mgrid[:200,:400]
        g=(60+80*(x>110)+50*np.exp(-((y-.15*x-55)/3)**2)).astype(np.uint8)
        true=np.repeat(g[...,None],3,2);b=cv2.GaussianBlur(true,(0,0),1.5)
        alpha=np.full(g.shape,255,np.uint8);alpha[:,:20]=0;alpha[:,20:30]=100
        a=np.dstack([b,alpha]);im=Image.fromarray(a)
        c=np.asarray(aplicar(im,[{"op":"detalhe","valor":1.}]))
        self.assertTrue(np.array_equal(c[...,3],alpha))
        self.assertTrue(np.array_equal(c[:,:34],a[:,:34]))
        self.assertGreater(cv2.PSNR(true[:,40:],c[:,40:,:3]),cv2.PSNR(true[:,40:],b[:,40:]))
        self.assertTrue(np.array_equal(np.asarray(aplicar(im,[{"op":"detalhe","valor":0}])),a))
        for invalid in (True,2,-1,float("nan")):
            with self.assertRaises(ValueError):aplicar(im,[{"op":"detalhe","valor":invalid}])
if __name__=="__main__":unittest.main()
