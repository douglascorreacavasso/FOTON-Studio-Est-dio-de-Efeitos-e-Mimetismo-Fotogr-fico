"""Grafo adaptativo interno V0.1, inspirado no Arch-Neural do autor.
Nós: operadores, receitas, contextos e eventos. Arestas pesadas por evidência.
Não é o cérebro Arch-Neural original, nem rede neural profunda treinada.
"""
import hashlib
import json
import sqlite3
import uuid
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
            CREATE TABLE IF NOT EXISTS usos(id TEXT PRIMARY KEY,receita TEXT REFERENCES nos(id),origem_hash TEXT,saida_hash TEXT,criado_em TEXT);
            CREATE TABLE IF NOT EXISTS composicoes(id TEXT PRIMARY KEY,saida_hash TEXT NOT NULL,metricas TEXT NOT NULL,criado_em TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS validacoes(id TEXT PRIMARY KEY,receita TEXT REFERENCES nos(id),
              origem_hash TEXT NOT NULL,alvo_hash TEXT NOT NULL,erro_base REAL NOT NULL,erro_final REAL NOT NULL,
              criado_em TEXT NOT NULL,UNIQUE(receita,origem_hash));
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
            if c.execute("SELECT 1 FROM validacoes WHERE receita=? AND origem_hash=?",(rid,ah)).fetchone():
                raise ValueError("Imagem reservada para validação desta receita; não pode ser usada para calibrá-la.")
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
            val={r[0]:r[1:] for r in c.execute("SELECT receita,COUNT(*),MIN(erro_base-erro_final),AVG(erro_base-erro_final) FROM validacoes GROUP BY receita")}
        resultado=[]
        for r in rows:
            n,minimo,media=val.get(r[0],(0,None,None))
            estado="candidata_reutilizavel" if r[2]>=2 and r[3]>0.002 else "experimental"
            if n:
                estado="aprovada_no_conjunto_local" if n>=2 and minimo>0.002 else "validacao_insuficiente_ou_negativa"
            resultado.append({"id":r[0],"receita":json.loads(r[1]),"pares":r[2],"ganho_medio":r[4],
                              "amostras_separadas":n,"ganho_validacao":media,"estado":estado})
        return resultado

    def registrar_uso(self,original,saida,receita):
        # Aplicação sem referência registra atividade, não ganho de qualidade.
        if original.size!=saida.size or hash_image(aplicar(original,receita))!=hash_image(saida):
            raise ValueError("Saída não corresponde à receita.")
        texto=serial(receita);rid="receita:"+hashlib.sha256(texto.encode()).hexdigest()
        eid=uuid.uuid4().hex
        with closing(self.conectar()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            c.execute("INSERT OR IGNORE INTO nos VALUES(?,?,?)",(rid,"receita",texto))
            c.execute("INSERT INTO usos VALUES(?,?,?,?,?)",(eid,rid,hash_image(original),hash_image(saida),datetime.now(timezone.utc).isoformat()))
            node="uso:"+eid
            c.execute("INSERT INTO nos VALUES(?,?,?)",(node,"evento",serial({"estado":"observed"})))
            c.execute("INSERT INTO arestas VALUES(?,?,?,?,?)",(rid,node,"uso_sem_referencia",0,1))
        return eid

    def validar(self,original,alvo,receita):
        """Aplica receita congelada a um original ainda não calibrado; nunca reajusta."""
        if original.size!=alvo.size or original.convert("RGBA").getchannel("A").tobytes()!=alvo.convert("RGBA").getchannel("A").tobytes():
            raise ValueError("Dimensões ou transparência incompatíveis.")
        texto=serial(receita);rid="receita:"+hashlib.sha256(texto.encode()).hexdigest()
        ah,bh=hash_image(original),hash_image(alvo)
        eb,ef=erro(original,alvo),erro(aplicar(original,receita),alvo)
        eid=hashlib.sha256(serial(["validacao",rid,ah,bh]).encode()).hexdigest()
        with closing(self.conectar()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            if not c.execute("SELECT 1 FROM experiencias WHERE receita=?",(rid,)).fetchone():
                raise ValueError("Calibre e registre a receita antes da validação.")
            if c.execute("SELECT 1 FROM experiencias WHERE receita=? AND (origem_hash=? OR alvo_hash=?)",(rid,ah,ah)).fetchone():
                raise ValueError("A imagem já apareceu na calibração da receita.")
            row=c.execute("SELECT alvo_hash FROM validacoes WHERE receita=? AND origem_hash=?",(rid,ah)).fetchone()
            if row and row[0]!=bh:raise ValueError("Original já avaliado com outra referência.")
            cur=c.execute("INSERT OR IGNORE INTO validacoes VALUES(?,?,?,?,?,?,?)",
                (eid,rid,ah,bh,eb,ef,datetime.now(timezone.utc).isoformat()))
            if cur.rowcount:
                node="validacao:"+eid
                c.execute("INSERT INTO nos VALUES(?,?,?)",(node,"evento",serial({"estado":"validacao_separada"})))
                c.execute("INSERT INTO arestas VALUES(?,?,?,?,?)",(rid,node,"validacao_separada",eb-ef,1))
            n,minimo,media=c.execute("SELECT COUNT(*),MIN(erro_base-erro_final),AVG(erro_base-erro_final) FROM validacoes WHERE receita=?",(rid,)).fetchone()
        return {"receita_id":rid,"evento_id":eid,"nova":bool(cur.rowcount),"erro_base":eb,"erro_final":ef,
                "amostras_separadas":n,"ganho_medio":media,
                "estado":"aprovada_no_conjunto_local" if n>=2 and minimo>0.002 else "validacao_insuficiente_ou_negativa",
                "limite":"Originais distintos por hash; independência semântica e representatividade dependem do operador."}

    def registrar_composicao(self,imagem,metricas):
        if set(metricas)!={"camadas","visiveis","mascaras"} or any(type(v) is not int or not 0<=v<=16 for v in metricas.values()):
            raise ValueError("Resumo inválido.")
        if not 1<=metricas["camadas"] or max(metricas["visiveis"],metricas["mascaras"])>metricas["camadas"]:raise ValueError("Resumo inconsistente.")
        eid=uuid.uuid4().hex;node="composicao:"+eid;servico="operador:compor_camadas"
        with closing(self.conectar()) as c,c:
            c.execute("INSERT INTO composicoes VALUES(?,?,?,?)",(eid,hash_image(imagem),serial(metricas),datetime.now(timezone.utc).isoformat()))
            c.execute("INSERT OR IGNORE INTO nos VALUES(?,?,?)",(servico,"operador",serial({"nome":"compor_camadas"})))
            c.execute("INSERT INTO nos VALUES(?,?,?)",(node,"evento",serial({"estado":"observed"})))
            c.execute("INSERT INTO arestas VALUES(?,?,?,?,?)",(servico,node,"uso_sem_referencia",0,1))
        return eid

    def pacote(self):
        with closing(self.conectar()) as c:
            calib=c.execute("SELECT id,receita,ganho,estado,detalhe FROM experiencias ORDER BY criado_em,id LIMIT 10001").fetchall()
            usos=c.execute("SELECT id,receita FROM usos ORDER BY criado_em,id LIMIT 10001").fetchall()
            valid=c.execute("SELECT id,receita,erro_base,erro_final FROM validacoes ORDER BY criado_em,id LIMIT 10001").fetchall()
            comp=c.execute("SELECT id,metricas FROM composicoes ORDER BY criado_em,id LIMIT 10001").fetchall()
        if len(calib)+len(usos)+len(valid)+len(comp)>10000:raise ValueError("Limite de 10000 eventos; paginação pendente.")
        def contexto(servico):
            return hashlib.sha256(serial(["foton-studio",servico]).encode()).hexdigest()
        eventos=[]
        for eid,rid,ganho,estado,detalhe in calib:
            metrics=json.loads(detalhe)
            metrics["ganho"]=ganho
            # Ajuste no mesmo par não constitui validação independente.
            eventos.append({"event_id":eid,"service":"calibrar_efeito","context_hash":contexto("calibrar_efeito"),
                "outcome":"observed","recipe_version":rid,"metrics":metrics})
        for eid,rid in usos:
            eventos.append({"event_id":eid,"service":"aplicar_efeito","context_hash":contexto("aplicar_efeito"),
                "outcome":"observed","recipe_version":rid,"metrics":{}})
        for eid,rid,eb,ef in valid:
            eventos.append({"event_id":eid,"service":"validar_efeito","context_hash":contexto("validar_efeito"),
                "outcome":"observed","recipe_version":rid,"metrics":{"erro_base":eb,"erro_final":ef,"ganho":eb-ef}})
        for eid,metricas in comp:
            eventos.append({"event_id":eid,"service":"compor_camadas","context_hash":contexto("compor_camadas"),
                "outcome":"observed","recipe_version":None,"metrics":json.loads(metricas)})
        return {"schema_version":"1.0","namespace":"foton-studio","pack_id":uuid.uuid4().hex,
                "created_at":datetime.now(timezone.utc).isoformat(),
                "capabilities":[{"service":s,"version":"0.5.0"} for s in ("calibrar_efeito","aplicar_efeito","validar_efeito","compor_camadas")],
                "experiences":eventos}

    def exportar(self,destino):
        pacote=self.pacote()
        with Path(destino).open("x",encoding="utf-8") as f:
            json.dump(pacote,f,ensure_ascii=False,indent=2)
