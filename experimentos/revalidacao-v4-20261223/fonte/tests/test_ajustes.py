import tempfile,unittest
from pathlib import Path
from PIL import Image
from app import ajustes,cor_icc,imagens_grandes
class TestAjustes(unittest.TestCase):
    def test_historico(self):
        a=Image.new("RGBA",(40,40),(80,100,120,255));d=ajustes.Documento(a);h=d.hash()
        d.adicionar({"tipo":"ajuste","receita":[{"op":"brilho","valor":1.5}],"selecao":{"tipo":"laco","pontos":[[2,2],[20,2],[20,20]]}})
        h2=d.hash();self.assertNotEqual(h,h2);self.assertEqual(d.render().getpixel((39,39)),a.getpixel((39,39)))
        d.desfazer();self.assertEqual(d.hash(),h)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x.foton";d.salvar(p);e=ajustes.Documento.abrir(p);self.assertEqual(e.hash(),h);e.refazer();self.assertEqual(e.hash(),h2)
    def test_pincel_varinha(self):
        a=Image.new("RGBA",(20,20),(20,30,40,255));a.paste((200,200,200,255),(10,0,20,20))
        m=ajustes.varinha(a,2,2,0);self.assertEqual(m.getpixel((12,2)),0);self.assertEqual(m.getpixel((2,2)),255)
        b=ajustes.pincel(a,[[2,2],[6,6]],[255,0,0],3,1,.5,1,m)
        self.assertNotEqual(a.getpixel((2,2)),b.getpixel((2,2)));self.assertEqual(a.getpixel((12,2)),b.getpixel((12,2)))
    def test_icc_previa(self):
        a=Image.new("RGBA",(100,70),(20,30,40,170))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"a.png";cor_icc.exportar(a,p);b,msg=cor_icc.abrir_srgb(p);self.assertIn("embutido",msg)
            self.assertEqual(b.getchannel("A").getextrema(),(170,170))
            c,m=imagens_grandes.previa(p,64,"pillow");self.assertEqual(m,"pillow");self.assertEqual(c.width,64);self.assertTrue(c.info.get("icc_profile"))
