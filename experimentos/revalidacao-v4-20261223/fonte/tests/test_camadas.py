import unittest,tempfile
from pathlib import Path
from PIL import Image
from app.camadas import Projeto
from app.graph import Grafo
class TestCamadas(unittest.TestCase):
    def test_composicao(self):
        base=Image.new("RGBA",(3,3),(0,0,255,255));top=Image.new("RGBA",(2,2),(255,0,0,255))
        p=Projeto(base);i=p.adicionar("Topo",top);p.editar(i,x=1,y=1,opacidade=50)
        im=p.renderizar();self.assertEqual(im.getpixel((0,0)),(0,0,255,255));self.assertEqual(im.getpixel((1,1)),(128,0,127,255))
        p.editar(i,mascara=Image.new("L",(2,2),0));self.assertEqual(p.renderizar().tobytes(),base.tobytes())
        p.editar(i,mascara=None,opacidade=100,x=-1,y=-1);self.assertEqual(p.renderizar().getpixel((0,0)),(255,0,0,255))
        p.mover(i,-1);self.assertEqual(p.renderizar().tobytes(),base.tobytes())
        self.assertEqual(top.getpixel((0,0)),(255,0,0,255))
        with self.assertRaises(ValueError):p.editar(0,opacidade=101)
        with self.assertRaises(ValueError):p.editar(0,mascara=Image.new("L",(1,1)))
    def test_rede(self):
        with tempfile.TemporaryDirectory() as d:
            p=Projeto(Image.new("RGBA",(2,2)));g=Grafo(Path(d)/"rede.sqlite")
            eid=g.registrar_composicao(p.renderizar(),p.resumo())
            e=next(x for x in Grafo(g.path).pacote()["experiences"] if x["event_id"]==eid)
            self.assertEqual(e["service"],"compor_camadas");self.assertEqual(e["outcome"],"observed")
            self.assertEqual(e["metrics"]["camadas"],1)
