"""Independent synthetic reserve for the pinned FOTON candidate; no photos or GPU."""
import argparse
from pathlib import Path
import json
import math
import random
from statistics import median, mean
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, __version__ as pillow_version
from app.aprender_luz import LaboratorioLuz, RECEITAS, caracteristicas, receita, recorte, sugerir
from app.effects import aplicar, erro
from app.graph import Grafo, hash_image
from ferramentas.prova_aprender_luz import GRUPO as PUBLISHED_GROUPS, pares as base_train

SCENES=("laje_de_livros","janela_listrada","louca_colorida","mosaico_ondulado","papel_frio","arcos_de_ceramica")
SUPPORT=(("subexposicao",.76,.94),("suave",.91,.74),("sobreexposicao",1.24,1.10),("neutra",1.,1.))
STRESS=("gama_clara","facho_local","canal_comprimido","alto_contraste_perdido")

def chan(x):return max(0,min(255,round(x)))

def scene(group,variation):
    j=SCENES.index(group)
    w,h=80+2*j,58+3*j
    rnd=random.Random(568210+73*j+variation)
    palette=((79,108,167),(163,111,74),(124,137,93),(86,121,143),(92,151,163),(148,103,128))[j]
    phi=rnd.uniform(-1,1)
    a=Image.new("RGB",(w,h))
    a.putdata([tuple(chan(c+22*math.sin(x/(4.5+j)+phi)+29*math.cos(y/(7+j))+15*x/w-23*y/h+(i-1)*11*math.sin((x+y)/(5+j))) for i,c in enumerate(palette))
               for y in range(h) for x in range(w)])
    dr=ImageDraw.Draw(a)
    for k in range(14):
        x=rnd.randint(1,w-14); y=rnd.randint(1,h-12)
        fill=tuple(chan(c+rnd.randint(-51,49)) for c in palette)
        if j in (0,2):dr.rounded_rectangle((x,y,x+4+k%11,y+6+k%5),radius=2,fill=fill)
        elif j in (1,3):dr.line([(x,y),(min(w-1,x+9+k%5),y+4)],fill=fill,width=2)
        else:dr.arc((x,y,x+8+k%5,y+8+k%6),30,310,fill=fill,width=2)
    return a.convert("RGBA")

def perturb(im, mode,b=1.,c=1.):
    """Measure generator independently of FOTON/Pillow enhancement operators."""
    src=im.convert("RGB")
    w,h=src.size
    vals=list(src.getdata())
    pivot=mean((.2126*r+.7152*g+.0722*z) for r,g,z in vals)*b
    result=[]
    for i,(r,g,z) in enumerate(vals):
        x,y=i%w,i//w
        if mode=="gama_clara":
            rgb=[255*(t/255)**.59 for t in (r,g,z)]
        elif mode=="facho_local":
            factor=.39+.91*math.exp(-((x/w-.74)**2+(y/h-.31)**2)/.085)
            rgb=[factor*t for t in (r,g,z)]
        elif mode=="canal_comprimido":
            rgb=[.52*r+.26*g+14,.92*g,1.42*z]
        elif mode=="alto_contraste_perdido":
            rgb=[min(169,max(52,1.12*t-7)) for t in (r,g,z)]
        else:
            rgb=[pivot+c*(b*t-pivot) for t in (r,g,z)]
        result.append(tuple(map(chan,rgb)))
    out=Image.new("RGB",src.size);out.putdata(result)
    return out.convert("RGBA")

def evaluate(out):
    methods=("identidade","melhor_global_treino","percentis_calibrados","memoria")
    rows=[]
    with TemporaryDirectory(prefix="foton-holdout-") as td:
        lab=LaboratorioLuz(Grafo(Path(td)/"foton.sqlite"))
        feats=[]; refs=set()
        for group,_,a,b in base_train(PUBLISHED_GROUPS["treino"]):
            for t in (a,b): refs.add(hash_image(t))
            lab.registrar(a,b,group)
            f=caracteristicas(b)
            feats.append((f[1],f[2]-f[0]))
        model=lab.modelo()
        assert len(model["observacoes"])==64
        winner=max(range(len(RECEITAS)),key=lambda j:mean(row["ganhos"][j] for row in model["observacoes"]))
        m50=median(q[0] for q in feats)
        amp=median(q[1] for q in feats)
        assert not (set(SCENES)&set(PUBLISHED_GROUPS["treino"]+PUBLISHED_GROUPS["teste"]))
        for j,g in enumerate(SCENES):
            for split, cases in (("suporte",SUPPORT),("estresse",tuple((label,1,1) for label in STRESS))):
                for i,(tag,b,c) in enumerate(cases):
                    y=scene(g,i+100*int(split=="estresse"))
                    x=perturb(y,tag,b,c)
                    assert hash_image(x) not in refs and hash_image(y) not in refs
                    h=sugerir(x,model)
                    assert h==sugerir(x,model)
                    f=caracteristicas(x)
                    clamp=lambda v:max(.5,min(1.8,v))
                    hb=clamp(m50/max(.03,f[1])); hc=clamp(amp/max(.03,(f[2]-f[0])*hb))
                    recs=[[],receita(RECEITAS[winner]),receita((hb,hc)),h["receita"]]
                    results=[aplicar(x,r) for r in recs]
                    ae=[erro(z,y) for z in results]
                    clip=[max(0.,recorte(z)-max(recorte(x),recorte(y))) for z in results]
                    rows.append(dict(cena=g,split=split,caso=tag,absteve=h["estado"]=="abstencao",
                        mae={m:round(v,9) for m,v in zip(methods,ae)},
                        piora={m:v>ae[0]+.002 for m,v in zip(methods,ae)},
                        corte={m:round(v,9) for m,v in zip(methods,clip)}))
        a=scene(SCENES[0],88);a.putalpha(128)
        guards={tag:sugerir(im,model)["estado"] for tag,im in (("transparencia",a),("imagem_7px",Image.new("RGB",(7,8))))}
        assert set(guards.values())=={"abstencao"}
        assert len(lab.modelo()["observacoes"])==64, "a reserva não deve contaminar a memória"
    def metrics(which):
        case=[r for r in rows if r["split"]==which]
        return {"n":len(case),"abstencoes":sum(r["absteve"] for r in case),
                "metodos":{m:{"mae_medio":round(mean(r["mae"][m] for r in case),8),
                              "pioras_gt_0_002":sum(r["piora"][m] for r in case),
                              "clipping_excedente_medio":round(mean(r["corte"][m] for r in case),8)} for m in methods}}
    result={"pillow":pillow_version,"treino":{"grupos":8,"pares":64},"reserva":{"grupos":SCENES,"casos":len(rows)},
            "balanco":{c:metrics(c) for c in ("suporte","estresse")},"guardas":guards,"casos":rows,
            "limite":"Sintético; não autoaplicar, não representa fotografia física ou homologação GUI/Windows."}
    assert all(x["n"]==24 for x in result["balanco"].values())
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in result.items() if k!="casos"},indent=2,ensure_ascii=False))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("saida",type=Path)
    evaluate(p.parse_args().saida)
