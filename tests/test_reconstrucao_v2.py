import unittest,tempfile
from pathlib import Path
from PIL import Image
from app.efeitos_v2 import aplicar,lote
class TestV2(unittest.TestCase):
 def test_mask(self):
  a=Image.new("RGBA",(2,1),(20,40,80,127));m=Image.new("L",(2,1));m.putpixel((1,0),255)
  r=aplicar(a,[{"op":"negativo"}],m)
  self.assertEqual(r.getpixel((0,0)),a.getpixel((0,0)));self.assertEqual(r.getpixel((1,0)),(235,215,175,127))
 def test_batch(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t); f=p/"orig.png";Image.new("RGB",(4,4),"blue").save(f); old=f.read_bytes()
   self.assertEqual(len(lote([f],[{"op":"cinza"}],p/"out")),1);self.assertEqual(old,f.read_bytes())
   with self.assertRaises(FileExistsError): lote([f],[{"op":"cinza"}],p/"out")
