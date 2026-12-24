import tempfile
import unittest
from pathlib import Path
from PIL import Image
from app import fotografia as f

class TestFotografia(unittest.TestCase):
    def setUp(self):
        self.a=Image.new("RGBA",(16,16))
        self.a.putdata([(i,i,i,177) for i in range(256)])
    def test_curva_identidade(self):
        r=f.receita(f.curva([64,128,192]))
        self.assertEqual(f.aplicar_lut(self.a,r).tobytes(),self.a.tobytes())
    def test_mascara(self):
        r=f.receita(f.curva([20,90,150]))
        m=Image.new("L",self.a.size);m.putpixel((5,5),255)
        b=f.aplicar_lut(self.a,r,m)
        self.assertEqual(b.getpixel((3,3)),self.a.getpixel((3,3)))
        self.assertNotEqual(b.getpixel((5,5)),self.a.getpixel((5,5)))
        self.assertEqual(b.getchannel("A").tobytes(),self.a.getchannel("A").tobytes())
        self.assertEqual(f.aplicar_lut(self.a,f.receita(r["lut"],0)).tobytes(),self.a.tobytes())
    def test_quantiles(self):
        ref=Image.new("RGB",(12,19),(200,130,70))
        r=f.receita(f.quantis(self.a,ref))
        b=f.aplicar_lut(self.a,r)
        self.assertEqual(b.getpixel((0,0)),(200,130,70,177))
        self.assertEqual(f.distancia_cdf(b,ref),0)
        self.assertGreater(f.distancia_cdf(self.a,ref),0)
    def test_histograma_alpha(self):
        a=Image.new("RGBA",(2,1));a.putdata([(255,0,0,0),(20,30,40,1)])
        h=f.histograma(a);self.assertEqual(sum(h[0]),1);self.assertEqual(h[0][20],1)
        with self.assertRaises(ValueError):f.histograma(Image.new("RGBA",(2,2)))
    def test_comparacao(self):
        m,d=f.comparar_alinhadas(self.a,self.a)
        self.assertIsNone(m["psnr_db"]);self.assertTrue(m["identicas_rgb_visivel"]);self.assertIsNone(d.getbbox())
        b=Image.new("RGBA",self.a.size,(10,10,10,177))
        m,d=f.comparar_alinhadas(self.a,b);self.assertGreater(m["mae_rgb"],0);self.assertIsNotNone(d.getbbox())
        with self.assertRaises(ValueError):f.comparar_alinhadas(self.a,Image.new("RGBA",self.a.size))
    def test_receita_lote(self):
        r=f.receita(f.curva([32,128,210]))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/"orig.png";self.a.save(src);out=p/"out";out.mkdir()
            path=p/"r.json";f.salvar_receita(path,r);self.assertEqual(f.carregar_receita(path),r)
            with self.assertRaises(FileExistsError):f.salvar_receita(path,r)
            report=f.lote([src,src,p/"inexistente.png"],out,r)
            self.assertEqual([x["estado"] for x in report["itens"]],["exportado","falha","falha"])
            self.assertTrue(f.lote([src],out,r,cancelado=lambda:True)["cancelado"])
            with Image.open(src) as a:self.assertEqual(a.tobytes(),self.a.tobytes())
            with Image.open(out/"orig_foton.png") as b:self.assertEqual(b.tobytes(),f.aplicar_lut(self.a,r).tobytes())
    def test_invalidos(self):
        with self.assertRaises(ValueError):f.curva([192,128,64])
        with self.assertRaises(ValueError):f.receita([[0]*256]*3,True)
        with self.assertRaises(ValueError):f.aplicar_lut(self.a,f.receita(f.curva([64,128,192])),Image.new("L",(1,1)))
        with self.assertRaises(ValueError):f.validar_receita({"versao":1})
    def test_elipse(self):
        a=f.mascara_elipse((40,40));b=f.mascara_elipse((40,40),inverter=True)
        self.assertEqual(a.getpixel((0,0)),0);self.assertEqual(a.getpixel((20,20)),255)
        self.assertEqual(b.getpixel((0,0)),255)
