import tempfile,unittest
from pathlib import Path
from PIL import Image
from app.graph import Grafo
from app.effects import aplicar

class TestValidacao(unittest.TestCase):
    def test_separacao_e_negativo(self):
        with tempfile.TemporaryDirectory() as d:
            g=Grafo(Path(d)/"rede.sqlite")
            r=[{"op":"brilho","valor":1.5}]
            a=Image.new("RGBA",(10,10),(60,80,100,255));g.registrar(a,aplicar(a,r),r)
            with self.assertRaises(ValueError):g.validar(a,aplicar(a,r),r)
            b=Image.new("RGBA",(10,10),(50,70,90,255));c=Image.new("RGBA",(10,10),(40,60,80,255))
            self.assertEqual(g.validar(b,aplicar(b,r),r)["amostras_separadas"],1)
            self.assertFalse(g.validar(b,aplicar(b,r),r)["nova"])
            self.assertEqual(g.validar(c,aplicar(c,r),r)["estado"],"aprovada_no_conjunto_local")
            self.assertEqual(g.receitas()[0]["estado"],"aprovada_no_conjunto_local")
            self.assertEqual(g.receitas()[0]["amostras_separadas"],2)
            with self.assertRaises(ValueError):g.registrar(b,aplicar(b,r),r)
            x=Image.new("RGBA",(10,10),(20,30,40,255))
            self.assertEqual(g.validar(x,x,r)["estado"],"validacao_insuficiente_ou_negativa")
            self.assertEqual(g.receitas()[0]["estado"],"validacao_insuficiente_ou_negativa")
            p=Grafo(g.path).pacote()
            self.assertEqual(len([e for e in p["experiences"] if e["service"]=="validar_efeito"]),3)
            self.assertTrue(all(e["outcome"]=="observed" for e in p["experiences"]))
