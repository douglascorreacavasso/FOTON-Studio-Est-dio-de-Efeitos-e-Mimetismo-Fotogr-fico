"""Cinema float32 is optional, preserves alpha/dimensions and keeps zero identity."""
import unittest
import numpy as np
from PIL import Image
from app.effects import aplicar
from app.cinematografico import linearizar,codificar
class Cinema(unittest.TestCase):
    def test_recipe(self):
        a=np.zeros((200,400,4),np.uint8);a[...,:3]=[10,8,12];a[...,3]=255
        a[80:100,100:310,:3]=[250,180,90];a[:,:20,3]=0;a[:,20:30,3]=100
        im=Image.fromarray(a);b=np.asarray(aplicar(im,[{"op":"cinema","valor":1}]))
        self.assertEqual(a.shape,b.shape)
        self.assertTrue(np.array_equal(a[...,3],b[...,3]))
        self.assertTrue(np.array_equal(a[:,:34],b[:,:34]))
        self.assertFalse(np.array_equal(a,b))
        self.assertTrue(np.array_equal(np.asarray(aplicar(im,[{"op":"cinema","valor":0}])),a))
        with self.assertRaises(ValueError):aplicar(im,[{"op":"cinema","valor":1.1}])
    def test_neon_preset(self):
        a=np.zeros((200,400,4),np.uint8);a[...,:3]=[10,8,12];a[...,3]=255
        a[80:100,100:310,:3]=[250,180,90];a[:,:20,3]=0
        im=Image.fromarray(a);s=np.asarray(aplicar(im,[{"op":"cinema","valor":.8}]))
        n=np.asarray(aplicar(im,[{"op":"cinema_neon","valor":.8}]))
        self.assertTrue(np.array_equal(n[...,3],a[...,3]))
        self.assertTrue(np.array_equal(n[:,:24],a[:,:24]))
        self.assertGreater(float(np.mean(np.abs(n.astype(float)-a))),float(np.mean(np.abs(s.astype(float)-a))))
        self.assertTrue(np.array_equal(np.asarray(aplicar(im,[{"op":"cinema_neon","valor":0}])),a))
    def test_srgb_exact(self):
        a=np.arange(256,dtype=np.float32)/255
        self.assertLess(float(np.max(np.abs(a-codificar(linearizar(a))))),1e-6)
if __name__=="__main__":unittest.main()
