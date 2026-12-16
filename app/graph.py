"""Grafo adaptativo interno V0.1, inspirado no Arch-Neural do autor.
Nós: operadores, receitas, contextos e eventos. Arestas pesadas por evidência.
Não é o cérebro Arch-Neural original, nem rede neural profunda treinada.
"""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone
from .effects import aplicar, erro

def serial(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"))

def hash_image(im):
    h=hashlib.sha256(str(im.size).encode());h.update(im.convert("RGBA").tobytes());return h.hexdigest()

class Grafo:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(self.conectar()) as c,c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS nos(id TEXT PRIMARY KEY,tipo TEXT NOT NULL,dados TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS arestas(origem TEXT REFERENCES nos(id),destino TEXT REFERENCES nos(id),tipo TEXT,
              peso REAL NOT NULL DEFAULT 0,observacoes INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(origem,destino,tipo));
            CREATE TABLE IF NOT EXISTS experiencias(id TEXT PRIMARY KEY,receita TEXT REFERENCES nos(id),
              origem_hash TEXT,alvo_hash TEXT,ganho REAL,estado TEXT,criado_em TEXT,detalhe TEXT);
            """)
    def conectar(self):
        c=sqlite3.connect(self.path,timeout=15);c.execute("PRAGMA foreign_keys=ON");return c
    def registrar(self,original,alvo,receita,contexto="efeito_fotografico"):
        # A avaliação é recalculada aqui; não aceita pontuação arbitrária.
        base=erro(original,alvo);final=erro(aplicar(original,receita),alvo)
        ganho=base-final
        if original.convert("RGBA").getchannel("A").tobytes()!=alvo.convert("RGBA").getchannel("A").tobytes():
            raise ValueError("Transparência incompatível.")
        texto=serial(receita);rid="receita:"+hashlib.sha256(texto.encode()).hexdigest()
        ah,bh=hash_image(original),hash_image(alvo)
        eid=hashlib.sha256(serial([rid,ah,bh,contexto]).encode()).hexdigest()
        with closing(self.conectar()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            def no(id,tipo,dados):
                c.execute("INSERT OR IGNORE INTO nos VALUES(?,?,?)",(id,tipo,serial(dados)))
            def aresta(a,b,t,peso):
                c.execute("""INSERT INTO arestas VALUES(?,?,?,?,1) ON CONFLICT(origem,destino,tipo)
                DO UPDATE SET peso=(peso*observacoes+excluded.peso)/(observacoes+1),observacoes=observacoes+1""",(a,b,t,peso))
            no(rid,"receita",receita);cid="contexto:"+contexto;no(cid,"contexto",{"nome":contexto})
            estado="favoravel" if ganho>0.002 else "desfavoravel"
            cur=c.execute("INSERT OR IGNORE INTO experiencias VALUES(?,?,?,?,?,?,?,?)",
                          (eid,rid,ah,bh,ganho,estado,datetime.now(timezone.utc).isoformat(),serial({"erro_base":base,"erro_final":final})))
            if cur.rowcount:
                no("evento:"+eid,"evento",{"estado":estado})
                aresta(cid,rid,"resultado_medio",ganho)
                aresta(rid,"evento:"+eid,"observacao",ganho)
                for op in sorted({e["op"] for e in receita}):
                    oid="operador:"+op;no(oid,"operador",{"nome":op});aresta(rid,oid,"composicao",1)
            pares=c.execute("SELECT COUNT(DISTINCT origem_hash),MIN(ganho),AVG(ganho) FROM experiencias WHERE receita=? AND estado IN ('favoravel','desfavoravel')",(rid,)).fetchone()
        return {"receita_id":rid,"experiencia_nova":bool(cur.rowcount),"ganho":ganho,
                "pares_distintos":pares[0],"estado":"candidata_reutilizavel" if pares[0]>=2 and pares[1]>0.002 else "experimental",
                "limite":"Evidência local; avaliação independente ainda necessária."}
    def receitas(self):
        with closing(self.conectar()) as c:
            rows=c.execute("""SELECT n.id,n.dados,COUNT(DISTINCT e.origem_hash),MIN(e.ganho),AVG(e.ganho)
              FROM nos n JOIN experiencias e ON n.id=e.receita WHERE n.tipo='receita'
              GROUP BY n.id,n.dados ORDER BY AVG(e.ganho) DESC""").fetchall()
        return [{"id":r[0],"receita":json.loads(r[1]),"pares":r[2],"ganho_medio":r[4],
                 "estado":"candidata_reutilizavel" if r[2]>=2 and r[3]>0.002 else "experimental"} for r in rows]
