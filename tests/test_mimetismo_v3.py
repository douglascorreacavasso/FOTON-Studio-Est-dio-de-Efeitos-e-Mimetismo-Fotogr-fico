import unittest
from PIL import Image,ImageDraw
from app.mimetismo_v3 import calibrar,aplicar,avaliar
class TestMimetismoV3(unittest.TestCase):
 def test_color_and_mask(self):
  a=Image.new("RGBA",(32,32),(70,90,120,127));b=Image.new("RGBA",a.size,(110,120,140,127));r=calibrar(a,b)
  self.assertTrue(avaliar(a,b,r)["melhorou"])
  other=Image.new("RGBA",(32,32),(72,92,122,127));target=Image.new("RGBA",other.size,(112,122,142,127))
  self.assertTrue(avaliar(other,target,r)["melhorou"])
  m=Image.new("L",other.size);ImageDraw.Draw(m).rectangle((16,0,31,31),fill=255)
  out=aplicar(other,r,m);self.assertEqual(out.getpixel((0,0)),other.getpixel((0,0)));self.assertEqual(out.getpixel((31,31))[3],127);self.assertNotEqual(out.getpixel((31,31)),other.getpixel((31,31)))
  self.assertEqual(aplicar(other,r,forca=0).tobytes(),other.tobytes())
 def test_bad_size(self):
  with self.assertRaises(ValueError):calibrar(Image.new("RGB",(20,20)),Image.new("RGB",(10,10)))
