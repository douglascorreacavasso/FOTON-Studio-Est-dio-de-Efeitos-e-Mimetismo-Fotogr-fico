"""FOTON: memória supervisionada local de receitas de luz, sem captura e sem rede."""
import hashlib
import json
import math
from contextlib import closing
from PIL import Image
from .effects import MAX_PIXELS, aplicar, erro
from .graph import hash_image, serial

VERSAO = "foton-luz-kv/1"
FATORES = (.6, .75, .85, 1., 1.15, 1.3, 1.5, 1.7)
RECEITAS = tuple((b,c) for b in FATORES for c in FATORES)

def receita(params):
    return [{"op": op, "valor": v} for op,v in zip(("brilho","contraste"),params) if v != 1.]

def _digest(x):
    return hashlib.sha256(serial(x).encode()).hexdigest()

def _imagem(im):
    if not isinstance(im, Image.Image) or im.width*im.height > MAX_PIXELS or min(im.size)<8:
        raise ValueError("Use imagem PIL de 8×8 ou maior, até 20 megapixels.")
    return im.convert("RGBA")

def caracteristicas(im):
    im=_imagem(im)
    # O operador fotográfico da bancada tem influência dos pixels ocultos; este
    # piloto abstém-se da transparência em vez de ajustar uma cena incorretamente.
    if im.getchannel("A").getextrema() != (255,255):
        raise ValueError("O piloto de luz só avalia fotos opacas.")
    im.thumbnail((128,128))
    g=im.convert("L")
    h=g.histogram()
    n=sum(h)
    def q(x):
        i=0
        for v,k in enumerate(h):
            i+=k
            if i>=x*n:return v/255
        return 1.
    dark, high = sum(h[:9])/n, sum(h[247:])/n
    return [q(.1),q(.5),q(.9),dark,high,sum(i*k for i,k in enumerate(h))/(n*255)]

def recorte(im):
    h=im.convert("L").histogram()
    return (sum(h[:3])+sum(h[-3:]))/sum(h)

def _resumo(a,b):
    eb=erro(a,b); origclip=recorte(a); targetclip=recorte(b)
    scores=[]
    for p in RECEITAS:
        out=aplicar(a,receita(p))
        # Penalizar excesso de quase branco/preto em relação ao alvo, sem
        # tratar áreas já clipadas na entrada como novo dano.
        excesso=max(0.,recorte(out)-max(origclip,targetclip))
        scores.append(eb-erro(out,b)-.2*excesso)
    return eb,scores

class LaboratorioLuz:
    """Módulo opt-in sobre o mesmo Grafo SQLite, sem reescrever suas tabelas."""
    def __init__(self,grafo):
        self.grafo=grafo
        with closing(grafo.conectar()) as c,c:
            c.execute("""CREATE TABLE IF NOT EXISTS foton_luz_observacoes (
             id TEXT PRIMARY KEY REFERENCES nos(id), versao TEXT NOT NULL, grupo TEXT NOT NULL,
             origem_hash TEXT NOT NULL, alvo_hash TEXT NOT NULL, features TEXT NOT NULL,
             ganhos TEXT NOT NULL, erro_base REAL NOT NULL, UNIQUE(versao,origem_hash))""")

    def registrar(self, original, alvo, grupo):
        if not isinstance(grupo,str) or not grupo.strip() or len(grupo)>96:
            raise ValueError("Identifique o grupo de cena, não um nome de arquivo.")
        a,b=_imagem(original),_imagem(alvo)
        if a.size!=b.size:raise ValueError("O par precisa estar alinhado com a mesma resolução.")
        f=caracteristicas(a);caracteristicas(b)
        ah,bh=hash_image(a),hash_image(b); gh=_digest(["grupo-luz",grupo.strip()])
        eid="luz:"+_digest([VERSAO,ah])
        # Treino em thumbnails; previsão e avaliação posterior na imagem inteira.
        a.thumbnail((128,128)); b.thumbnail((128,128)); eb,ganhos=_resumo(a,b)
        rid=ganhos.index(max(ganhos))
        with closing(self.grafo.conectar()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            velho=c.execute("SELECT alvo_hash,grupo FROM foton_luz_observacoes WHERE id=?",(eid,)).fetchone()
            if velho:
                if velho!=(bh,gh):raise ValueError("Original já registrado com outra cena ou referência.")
                return {"id":eid,"novo":False}
            if c.execute("SELECT 1 FROM foton_luz_observacoes WHERE versao=? AND (origem_hash=? OR alvo_hash=?)",(VERSAO,bh,ah)).fetchone():
                raise ValueError("Par reutiliza imagem registrada no papel oposto; revise o exemplo.")
            op="operador:aprender_luz_experimental"
            rec=receita(RECEITAS[rid]); no="receita:"+_digest(rec)
            for id,tipo,dados in ((op,"operador",{"nome":"aprender_luz_experimental"}),(no,"receita",rec),(eid,"evento",{"estado":"treino_luz","versao":VERSAO,"ganho_calibracao":ganhos[rid]})):
                c.execute("INSERT OR IGNORE INTO nos VALUES(?,?,?)",(id,tipo,serial(dados)))
            c.execute("INSERT INTO foton_luz_observacoes VALUES(?,?,?,?,?,?,?,?)",(eid,VERSAO,gh,ah,bh,serial(f),serial(ganhos),eb))
            for x,y,t,peso in ((op,eid,"exemplo_de_luz",1),(eid,no,"melhor_no_par_de_treino",ganhos[rid])):
                c.execute("INSERT INTO arestas VALUES(?,?,?,?,1)",(x,y,t,peso))
        return {"id":eid,"novo":True,"ganho_no_par":ganhos[rid],"melhor_receita_no_par":rec}

    def modelo(self, *, k=7, limite_distancia=.32, ganho_minimo=.003):
        if not (type(k) is int and 2<=k<=30 and 0<limite_distancia<=1 and 0<=ganho_minimo<=.1):
            raise ValueError("Configuração fora da faixa.")
        with closing(self.grafo.conectar()) as c,c:
            rows=c.execute("""SELECT id,grupo,features,ganhos FROM foton_luz_observacoes WHERE versao=?
                             ORDER BY id LIMIT 2049""",(VERSAO,)).fetchall()
        if len(rows)>2048: raise ValueError("Limite laboratorial de 2048 exemplos; defina uma base menor.")
        return {"versao":VERSAO,"k":k,"limite_distancia":limite_distancia,"ganho_minimo":ganho_minimo,
                "observacoes":[{"id":id,"grupo":g,"f":json.loads(f),"ganhos":json.loads(s)} for id,g,f,s in rows]}

def sugerir(im, modelo):
    """Rank por ganho observado nos grupos mais parecidos; nunca aplica automaticamente."""
    if modelo.get("versao")!=VERSAO:raise ValueError("Modelo de luz incompatível.")
    try:f=caracteristicas(im)
    except ValueError as e:return {"estado":"abstencao","motivo":str(e),"receita":[]}
    dist=lambda z:math.sqrt(sum((a-b)**2*w for a,b,w in zip(f,z,[2,3,2,.5,.5,2]))/10.)
    ordenadas=sorted((dist(r["f"]),r["id"],r) for r in modelo["observacoes"])
    vistos=set(); viz=[]
    for d,_,r in ordenadas:
        if d>modelo["limite_distancia"]:break
        if r["grupo"] in vistos:continue
        vistos.add(r["grupo"]);viz.append((1/(.025+d)**2,r))
        if len(viz)==modelo["k"]:break
    if len(viz)<2:return {"estado":"abstencao","motivo":"sem duas cenas semelhantes independentes","receita":[]}
    total=sum(w for w,_ in viz)
    est=[sum(w*r["ganhos"][j] for w,r in viz)/total for j in range(len(RECEITAS))]
    j=max(range(len(est)),key=lambda j:(est[j],-len(receita(RECEITAS[j])), -j))
    if est[j]<modelo["ganho_minimo"] or not receita(RECEITAS[j]):
        return {"estado":"abstencao","motivo":"ganho previsto insuficiente","receita":[]}
    return {"estado":"sugestao","receita":receita(RECEITAS[j]),"ganho_previsto":est[j],"grupos":len(viz),
            "modelo":_digest(modelo),"aviso":"Experiência laboratorial: confirme no original."}
