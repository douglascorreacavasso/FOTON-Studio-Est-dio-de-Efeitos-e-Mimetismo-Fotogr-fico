import unittest,tempfile
from pathlib import Path
from PIL import Image
from app.effects import aplicar,calibrar,erro
from app.graph import Grafo
from ferramentas.gerar_identidade import garantir

class TestFoton(unittest.TestCase):
    def test_calibrar(self):
        a=Image.new("RGBA",(20,20),(80,100,120,180))
        b=aplicar(a,[{"op":"brilho","valor":1.5}])
        r=calibrar(a,b);self.assertTrue(r["melhorou"]);self.assertEqual(r["erro_final"],0)
        self.assertEqual(aplicar(a,r["receita"]).getchannel("A").getextrema(),(180,180))
    def test_invalido(self):
        a=Image.new("RGBA",(5,5))
        for r in [[{"op":"exec","valor":1}],[{"op":"brilho","valor":float("nan")}],[{"op":"brilho","valor":100}]]:
            with self.assertRaises(ValueError):aplicar(a,r)
        with self.assertRaises(ValueError):calibrar(a,Image.new("RGBA",(6,5)))
    def test_grafo_persistencia(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"rede.sqlite";g=Grafo(path)
            r=[{"op":"brilho","valor":1.5}]
            a=Image.new("RGBA",(10,10),(70,90,110,255));b=aplicar(a,r)
            self.assertTrue(g.registrar(a,b,r)["experiencia_nova"])
            self.assertFalse(Grafo(path).registrar(a,b,r)["experiencia_nova"])
            c=Image.new("RGBA",(10,10),(60,90,100,255))
            self.assertEqual(g.registrar(c,aplicar(c,r),r)["estado"],"candidata_reutilizavel")
            self.assertEqual(Grafo(path).receitas()[0]["pares"],2)
            d=Image.new("RGBA",(10,10),(20,20,20,255))
            self.assertEqual(g.registrar(d,d,r)["estado"],"experimental")
    def test_icone(self):
        with tempfile.TemporaryDirectory() as tmp:
            png,ico=garantir(tmp)
            with Image.open(png) as im:self.assertEqual(im.size,(256,256))
            with Image.open(ico) as im:self.assertEqual(im.ico.sizes(),{(n,n) for n in (16,24,32,48,64,128,256)})
