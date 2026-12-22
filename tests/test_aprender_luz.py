import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
from PIL import Image
from app.effects import aplicar, erro
from app.graph import Grafo
from app.aprender_luz import LaboratorioLuz, sugerir

class Luz(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name);self.g=Grafo(self.p/"experiencias.sqlite")
        self.m=LaboratorioLuz(self.g)
    def par(self,j):
        a=Image.new("RGBA",(20,20),(79+j,84+j,95+j,255))
        return a,aplicar(a,[{"op":"brilho","valor":1.5}])
    def test_grafo_preserva_e_idempotencia(self):
        a,b=self.par(0)
        self.g.registrar(a,b,[{"op":"brilho","valor":1.5}])
        x=self.m.registrar(a,b,"cena 0");y=self.m.registrar(a,b,"cena 0")
        self.assertTrue(x['novo']); self.assertFalse(y['novo']); self.assertEqual(x['id'],y['id'])
        with self.assertRaises(ValueError):self.m.registrar(a,b,"cena errada")
        with closing(self.g.conectar()) as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM experiencias").fetchone()[0],1)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM foton_luz_observacoes").fetchone()[0],1)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM arestas WHERE tipo='exemplo_de_luz'").fetchone()[0],1)
    def test_malha_de_cenas_e_modelo_congelado(self):
        a,b=self.par(0);c,d=self.par(1);q,t=self.par(2)
        self.assertEqual(sugerir(q,self.m.modelo())['estado'],'abstencao')
        self.m.registrar(a,b,"mesmo");self.m.registrar(c,d,"mesmo")
        self.assertEqual(sugerir(q,self.m.modelo())['estado'],'abstencao')
        e,f=self.par(3);self.m.registrar(e,f,"outro")
        snapshot=self.m.modelo()
        prior=sugerir(q,snapshot)
        self.assertEqual(prior['estado'],'sugestao')
        self.assertLess(erro(aplicar(q,prior['receita']),t),erro(q,t))
        z,w=self.par(4);self.m.registrar(z,w,"terceiro")
        fresh=LaboratorioLuz(Grafo(self.p/"experiencias.sqlite")).modelo()
        self.assertEqual(len(snapshot['observacoes']),3)
        self.assertEqual(len(fresh['observacoes']),4)
        self.assertEqual(sugerir(q,snapshot),prior)
    def test_transparencia_e_inversao(self):
        a,b=self.par(0)
        self.m.registrar(a,b,"g")
        with self.assertRaises(ValueError):self.m.registrar(b,a,"g")
        a.putalpha(0)
        with self.assertRaises(ValueError):self.m.registrar(a,b,"h")
        self.assertEqual(sugerir(a,self.m.modelo())['estado'],'abstencao')
    def test_cli_sem_mudar_original(self):
        env=dict(os.environ,FOTON_DADOS=str(self.p))
        def run(*a):
            v=subprocess.run([sys.executable,'-m','app',*map(str,a)],env=env,text=True,capture_output=True,check=True)
            return json.loads(v.stdout)
        for j in range(2):
            a,b=self.par(j); src=self.p/f"a{j}.png";alvo=self.p/f"b{j}.png"
            a.save(src);b.save(alvo)
            self.assertTrue(run("--luz-aprender",src,alvo,f"cena {j}")['novo'])
        a,_=self.par(3);q=self.p/"teste.png";a.save(q);antes=q.read_bytes()
        self.assertEqual(run("--luz-sugerir",q)['estado'],'sugestao')
        self.assertEqual(antes,q.read_bytes())
