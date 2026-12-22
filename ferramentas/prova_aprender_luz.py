"""Prova sintética do FOTON. Sem pessoas, fotos externas ou treino com o conjunto de teste."""
import argparse
import json
from pathlib import Path
from statistics import mean, median
from contextlib import closing
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, ImageEnhance
from app.effects import aplicar, erro, calibrar
from app.graph import Grafo
from app.aprender_luz import LaboratorioLuz, RECEITAS, receita, caracteristicas, sugerir, recorte

GRUPO={'treino':('dunas','prateleira','vidro','facetas','ondas','torres','mosaico','viga'),
       'teste':('engrenagem','folha','mesa','placas')}
PERTURBACAO=((.69,.88),(.79,1.),(.9,.65),(.89,1.25),(1.15,.65),(1.26,.88),(1.30,1.),(1.,1.))
def cena(nome,n):
    nomes=GRUPO['treino']+GRUPO['teste']; j=nomes.index(nome); im=Image.new("RGB",(72,72))
    # Distintas texturas e layouts por grupo; iluminação estável com faixas de brilho
    # controladas para que uma referência canônica seja plausível.
    phase=(n*7+j*3)%18
    def textura(x,y):
        if j%6==0:return (x*y//7+x*2)%48
        if j%6==1:return ((y//8+x//14)%4)*12
        if j%6==2:return (abs(x-y)*4+(x//10)*7)%52
        if j%6==3:return ((x^y)*3)%50
        if j%6==4:return (y*4+(x*x//41))%53
        return ((x//11)**2+(y//9)**2)*7%55
    im.putdata([(24+int(x*.7)+int(y*.65)+textura(x,y)+phase,
                 29+int(x*.9)+int(y*.58)+textura(y,x)+phase,
                 42+int(x*.68)+int(y*.67)+textura(x,y)+phase)
                 for y in range(72) for x in range(72)])
    dr=ImageDraw.Draw(im)
    q=8+(n*3+j*5)%31
    if j%4==0:dr.ellipse((q,10,q+25,42),fill=(169,129+n,108+j))
    elif j%4==1:dr.polygon([(q,10),(q+20,17),(q+19,52),(q-3,39)],fill=(149,159+n,160+j))
    elif j%4==2:dr.rectangle((q,12,q+29,41),outline=(176,122+n,130+j),width=3)
    else:dr.line([(q,7),(q+18,18),(q-1,50)], fill=(156,147+n,135+j),width=6)
    return im.convert("RGBA")
def pares(grupos):
    for g in grupos:
        for i,par in enumerate(PERTURBACAO):
            alvo=cena(g,i);yield g,i,aplicar(alvo,receita(par)),alvo
def fora_do_dominio():
    for j,nome in enumerate(GRUPO["teste"]):
        for modo in ("gamma_claro","gamma_escuro","sombra_local","saturacao_perdida"):
            alvo=cena(nome,20+j)
            if modo.startswith("gamma"):
                exp=.58 if modo=="gamma_claro" else 1.65
                a=alvo.convert("RGB").point([round(255*(i/255)**exp) for i in range(256)]*3).convert("RGBA")
            elif modo=="sombra_local":
                a=alvo.copy(); tile=a.crop((0,0,36,72))
                a.paste(aplicar(tile,receita((.58,1.))),(0,0))
            else:
                a=ImageEnhance.Color(alvo.convert("RGB")).enhance(.3).convert("RGBA")
            yield nome,modo,a,alvo

def principal(out):
    with TemporaryDirectory() as tmp:
        g=Grafo(Path(tmp)/"experiencias.sqlite"); m=LaboratorioLuz(g); medidas=[]
        for nome,_,a,b in pares(GRUPO['treino']):
            f=caracteristicas(b); medidas.append((f[1],f[2]-f[0]));m.registrar(a,b,nome)
        modelo=m.modelo(); prior=max(range(len(RECEITAS)),key=lambda j:mean(z['ganhos'][j] for z in modelo['observacoes']))
        m50=median(x[0] for x in medidas); amp=median(x[1] for x in medidas)
        def heu(a):
            f=caracteristicas(a); clamp=lambda v:max(.5,min(1.8,v))
            b=clamp(m50/max(.03,f[1]));c=clamp(amp/max(.03,(f[2]-f[0])*b))
            return receita((b,c))
        r=[]; stress=[]
        for nome,i,a,b in (*pares(GRUPO['teste']),*fora_do_dominio()):
            h=sugerir(a,modelo)
            recs={'sem_alterar':[],'melhor_global_treino':receita(RECEITAS[prior]),'heuristica_forte_percentis':heu(a),'foton_memoria_luz':h['receita'],'calibracao_com_alvo_oraculo':calibrar(a,b)['receita']}
            caso={'grupo':nome,'perturbacao':i,'estado_candidato':h['estado'],'metodos':{}}
            base=erro(a,b)
            for tag,rec in recs.items():
                im=aplicar(a,rec); ef=erro(im,b);caso['metodos'][tag]={'mae_rgb':ef,'ganho':base-ef,'piora':ef>base+.002,'clip_exc':max(0.,recorte(im)-max(recorte(a),recorte(b)))}
            (r if isinstance(i,int) else stress).append(caso)
        with closing(g.conectar()) as c:
            n=c.execute("SELECT COUNT(*) FROM foton_luz_observacoes").fetchone()[0]
            edges=c.execute("SELECT COUNT(*) FROM arestas WHERE tipo IN ('exemplo_de_luz','melhor_no_par_de_treino')").fetchone()[0]
        assert n==64 and edges==128 and len(r)==32 and not(set(GRUPO['treino'])&set(GRUPO['teste']))
    met={}
    for tag in r[0]['metodos']:
        xs=[z['metodos'][tag] for z in r]
        met[tag]={'mae_rgb_medio':mean(x['mae_rgb'] for x in xs),'ganho_medio':mean(x['ganho'] for x in xs),
                  'pioras':sum(x['piora'] for x in xs),'clip_excedente_medio':mean(x['clip_exc'] for x in xs)}
    resultado=dict(protocolo="sintético; degradação de referência por operadores nativos FOTON; sem fotos externas",grupos=GRUPO,
                   contagens={'treino':n,'teste':len(r),'arestas':edges,'abstencoes':sum(x['estado_candidato']=='abstencao' for x in r)},
                   comparacao=met,casos=r, fora_do_dominio={'casos':stress,'quantidade':len(stress),'abstencoes':sum(x['estado_candidato']=='abstencao' for x in stress),'pioras':sum(x['metodos']['foton_memoria_luz']['piora'] for x in stress),'mae_candidato':mean(x['metodos']['foton_memoria_luz']['mae_rgb'] for x in stress),'mae_heuristica':mean(x['metodos']['heuristica_forte_percentis']['mae_rgb'] for x in stress),'mae_sem_alterar':mean(x['metodos']['sem_alterar']['mae_rgb'] for x in stress)}, aviso="A calibração com alvo é um oráculo, não concorrente de método sem referência. Nenhum desses testes autoriza aplicar automaticamente.")
    out.mkdir(parents=True,exist_ok=True)
    (out/"resultado.json").write_text(json.dumps(resultado,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (out/"modelo-sintetico.json").write_text(json.dumps(modelo,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({k:resultado[k] for k in ('contagens','comparacao')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument("saida",type=Path);principal(p.parse_args().saida)
