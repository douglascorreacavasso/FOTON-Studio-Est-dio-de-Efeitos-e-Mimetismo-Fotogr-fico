import json,tempfile,unittest
from pathlib import Path
from PIL import Image
from app.effects import aplicar
from app.graph import Grafo

class TesteExportacao(unittest.TestCase):
    def test_uso_nao_promove_receita(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Grafo(Path(tmp)/"rede.sqlite")
            a=Image.new("RGBA",(10,10),(60,80,100,255))
            receita=[{"op":"brilho","valor":1.5}]
            b=aplicar(a,receita)
            eid=r.registrar_uso(a,b,receita)
            self.assertEqual(r.receitas(),[])
            r.registrar(a,b,receita)
            p=Grafo(r.path).pacote()
            self.assertEqual(len(p["experiences"]),2)
            uso=next(x for x in p["experiences"] if x["event_id"]==eid)
            self.assertEqual(uso["metrics"],{})
            self.assertEqual(uso["outcome"],"observed")
            self.assertTrue(all(x["outcome"]=="observed" for x in p["experiences"]))
            dest=Path(tmp)/"pack.json";r.exportar(dest)
            self.assertEqual(json.loads(dest.read_text(encoding="utf-8"))["namespace"],"foton-studio")
            with self.assertRaises(FileExistsError):r.exportar(dest)
            with self.assertRaises(ValueError):r.registrar_uso(a,a,receita)
