import tempfile
import unittest
from pathlib import Path
from PIL import Image
from app.camadas import Projeto
from app.projeto_arquivo import salvar_projeto, abrir_projeto

class TestProjetoArquivo(unittest.TestCase):
    def test_roundtrip(self):
        p=Projeto(Image.new("RGBA",(20,15),(10,20,30,255)))
        i=p.adicionar("Luz",Image.new("RGBA",(8,9),(240,80,40,160)))
        p.editar(i,x=-2,y=4,opacidade=70,mascara=Image.new("L",(8,9),127))
        p.editar(0,visivel=False)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"a.foton"
            salvar_projeto(p,f)
            q=abrir_projeto(f)
            self.assertEqual(q.tamanho,p.tamanho)
            self.assertEqual(q.renderizar().tobytes(),p.renderizar().tobytes())
            self.assertEqual(q.camadas[1].mascara.tobytes(),p.camadas[1].mascara.tobytes())
            self.assertEqual(q.camadas[1].nome,"Luz")
            self.assertFalse(q.camadas[0].visivel)
            with self.assertRaises(FileExistsError): salvar_projeto(p,f)
            self.assertEqual(abrir_projeto(f).renderizar().tobytes(),q.renderizar().tobytes())
    def test_arquivo_invalido(self):
        import zipfile,json
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"a.foton"
            with zipfile.ZipFile(f,"w") as z:
                z.writestr("manifest.json",json.dumps({"formato":"foton-raster","versao":99}))
            with self.assertRaises(ValueError): abrir_projeto(f)
    def test_canvas_independente(self):
        p=Projeto(Image.new("RGBA",(20,15)))
        p.adicionar("Pequena",Image.new("RGBA",(5,5)))
        p.remover(0)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"a.foton";salvar_projeto(p,f)
            self.assertEqual(abrir_projeto(f).renderizar().size,(20,15))
