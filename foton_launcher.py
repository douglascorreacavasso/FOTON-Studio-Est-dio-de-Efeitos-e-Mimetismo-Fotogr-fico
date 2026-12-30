"""Entrada absoluta para PyInstaller; autoteste do binário via arquivo."""
import json
import sys
from pathlib import Path
from app.__main__ import main

def smoke(destino):
    from PIL import Image
    from app import fotografia, visao
    a=Image.new("RGBA",(16,16),(80,110,120,255))
    r=fotografia.receita(fotografia.curva([64,128,192]))
    if fotografia.aplicar_lut(a,r).tobytes()!=a.tobytes():
        raise RuntimeError("Falha de LUT identidade")
    deps=visao.disponibilidade()
    if not all(d["disponivel"] for d in deps.values()):
        raise RuntimeError("Dependências ópticas ausentes")
    m=visao.comparar(a,a)
    if abs(m["ssim"]-1)>1e-9 or m["delta_e_2000_medio"]>1e-9:
        raise RuntimeError("Falha nas métricas ópticas")
    with Path(destino).open("x",encoding="utf-8") as f:
        json.dump({"ok":True,"versao":"0.12.1","motores":deps,"metricas":m},f,ensure_ascii=False)
def qa_runtime(destino):
    from PIL import Image,ImageDraw
    from app import visao,creative,effects
    from app.graph import hash_image
    a=Image.new("RGB",(64,64),(40,80,100));ImageDraw.Draw(a).rectangle((12,12,35,35),fill=(220,210,200))
    id=visao.comparar(a,a);assert abs(id["ssim"]-1)<1e-9 and id["delta_e_2000_medio"]<1e-9 and id["iou_bordas"]==1
    change=visao.comparar(a,Image.new("RGB",a.size,(255,255,255)));assert change["ssim"]<1 and change["delta_e_2000_medio"]>0 and change["iou_bordas"]==0
    metrics,mapa=visao.analisar(a);assert metrics["variancia_laplaciano"]>0 and metrics["fracao_bordas"]>0 and mapa.size==a.size
    for fn in (visao.realce_local,visao.reduzir_ruido):
        b=fn(a);assert b.size==a.size and b.getchannel("A").getextrema()==(255,255)
    rejected=0
    for fn in (lambda:visao.comparar(a,Image.new("RGB",(12,12))),lambda:visao.realce_local(Image.new("RGBA",(20,20))),lambda:visao.reduzir_ruido(a,0)):
        try:fn()
        except ValueError:rejected+=1
    assert rejected==3
    z=Image.new("RGBA",(128,96));z.putdata([(40+(x+y)%130,50+(x*2+y)%125,70+(x+2*y)%110,255) for y in range(96) for x in range(128)])
    ImageDraw.Draw(z).ellipse((20,20,100,80),fill=(95,148,188,255));before=hash_image(z)
    q=creative.propose(z);assert q["planning_engine"]=="CAIN R24" and q["status"]=="proposals" and len(q["proposals"])>=2 and q["baseline"]["evaluation_count"]==q["creative_evaluation_count"]==12 and hash_image(z)==before
    for r in q["proposals"]:assert hash_image(effects.aplicar(z,r["recipe"]))==r["output_sha"] and r["gate"]["pass"]
    from app.visual_palette import analyze
    pal=Image.new("RGBA",(40,20),(0,255,255,255));ImageDraw.Draw(pal).rectangle((20,0,39,19),fill=(255,0,0,255))
    pal_sha=hash_image(pal);visual=analyze(pal,"neon_futuro")
    assert visual["amostra_opaca"]==800 and {p["cor"]:p["peso"] for p in visual["paleta"]}=={"#00FFFF":.5,"#FF0000":.5}
    assert hash_image(pal)==pal_sha and all(x["contraste"] is None for x in visual["direcao"]["ranking"])
    out={"ok":True,"versao":"0.12.1","five_optical_tests":{"identidade":True,"mudanca":True,"analisar":True,"filtros":True,"rejeicoes":True},"optical_identity":id,"optical_negative":change,"rejected_inputs":rejected,"planning_engine":q["planning_engine"],"planning_receipts":q["planning_receipts"],"cain_proposals":len(q["proposals"]),"cain_families":q["selected_structural_families"],"cain_gate_receipt":q["gate_proof"]["gateReceipt"],"same_budget":12,"original_unchanged":True,"no_training":True,"motriz_visual_palette":True,"palette_opaque_pixels":800}
    with Path(destino).open("x",encoding="utf8") as f:json.dump(out,f,ensure_ascii=False,indent=2)

def qa_optics(destino):
    import cv2,numpy as np
    from PIL import Image
    from app.effects import aplicar
    y,x=np.mgrid[:200,:400]
    g=(60+80*(x>110)+50*np.exp(-((y-.15*x-55)/3)**2)).astype(np.uint8)
    true=np.repeat(g[...,None],3,2);blur=cv2.GaussianBlur(true,(0,0),1.5)
    alpha=np.full(g.shape,255,np.uint8);alpha[:,:20]=0;alpha[:,20:30]=100
    orig=np.dstack([blur,alpha]);im=Image.fromarray(orig)
    detalhe=np.asarray(aplicar(im,[{"op":"detalhe","valor":1}]))
    assert np.array_equal(detalhe[...,3],alpha) and np.array_equal(detalhe[:,:34],orig[:,:34])
    psnr_before=float(cv2.PSNR(true[:,40:],blur[:,40:]))
    psnr_after=float(cv2.PSNR(true[:,40:],detalhe[:,40:,:3]))
    assert psnr_after>psnr_before
    bright=orig.copy();bright[70:100,100:300,:3]=[250,200,90];light=Image.fromarray(bright)
    cine=np.asarray(aplicar(light,[{"op":"cinema","valor":1}]))
    assert np.array_equal(cine[...,3],alpha) and np.array_equal(cine[:,:34],bright[:,:34]) and not np.array_equal(cine,bright)
    strong=np.asarray(aplicar(light,[{"op":"cinema_neon","valor":1}]))
    assert np.array_equal(strong[...,3],alpha) and np.array_equal(strong[:,:34],bright[:,:34])
    assert float(np.mean(cv2.absdiff(strong,bright)))>float(np.mean(cv2.absdiff(cine,bright)))
    assert np.array_equal(np.asarray(aplicar(light,[{"op":"cinema_neon","valor":0}])),bright)
    assert np.array_equal(np.asarray(aplicar(light,[{"op":"cinema","valor":0}])),bright)
    assert np.array_equal(np.asarray(aplicar(im,[{"op":"detalhe","valor":0}])),orig)
    with Path(destino).open("x",encoding="utf8") as f:json.dump({"ok":True,"versao":"0.12.1","realce_detalhes":True,"cinema_float32":True,"neon_preset":True,"alpha_unchanged":True,"zero_identity":True,"original_dimensions":True,"psnr_before":psnr_before,"psnr_after":psnr_after,"cinema_pixels_changed":int(np.any(cine!=bright,axis=2).sum()),"optical_reconstruction":False},f,ensure_ascii=False,indent=2)

def qa_structural(destino):
    import cv2,numpy as np
    from PIL import Image
    from app.effects import aplicar
    from app.diagnostico_4k import diagnosticar
    from app.diagnostico_estrutural import diagnosticar as estrutural
    from app.ensaios_motriz import ensaiar
    a=np.full((512,704,3),25,np.uint8);cv2.rectangle(a,(65,50),(290,195),(160,190,220),-1)
    cv2.rectangle(a,(390,45),(635,185),(230,170,50),6,cv2.LINE_AA);cv2.line(a,(55,310),(305,420),(80,210,240),4,cv2.LINE_AA)
    cv2.circle(a,(525,370),71,(200,190,90),6,cv2.LINE_AA);cv2.circle(a,(525,370),31,(130,200,240),-1,cv2.LINE_AA);cv2.line(a,(55,270),(305,270),(230,220,150),3,cv2.LINE_AA)
    y,x=np.mgrid[:512,:704].astype(np.float32);mx=x.copy();mx[:,40:310]+=np.sin(y[:,40:310]/12)*1.3;my=y.copy();my[42:204,45:310]+=np.sin(x[42:204,45:310]/17)
    blur=cv2.GaussianBlur(cv2.remap(a,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101),(0,0),2.2)
    _,enc=cv2.imencode(".jpg",cv2.cvtColor(blur,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,72]);b=cv2.cvtColor(cv2.imdecode(enc,1),cv2.COLOR_BGR2RGB)
    im=Image.fromarray(b).convert("RGBA");out=np.asarray(aplicar(im,[{"op":"geometria","valor":1}]))
    psnr_before=float(cv2.PSNR(a,b));psnr_after=float(cv2.PSNR(a,out[...,:3]))
    assert psnr_after>psnr_before+.3 and np.array_equal(out[275:465,430:620,:3],b[275:465,430:620])
    assert np.array_equal(np.asarray(aplicar(im,[{"op":"geometria","valor":0}])),np.asarray(im))
    before=b.copy();q=diagnosticar(b);s=estrutural(b);assert q["dimensoes"]==[704,512] and len(s["regioes"])>0 and np.array_equal(before,b)
    try:ensaiar(b,"hatl",Path(destino).with_name("config-nao-existe.json"))
    except FileNotFoundError:pass
    else:raise RuntimeError("motor externo aceitou configuração ausente")
    with Path(destino).open("x",encoding="utf8") as f:json.dump({"ok":True,"versao":"0.12.1","geometria_evidenciada":True,"curva_intacta":True,"zero_identidade":True,"diagnostico_4k":True,"diagnostico_estrutural":True,"sem_escrita":True,"externo_config_guard":True,"psnr_before":psnr_before,"psnr_after":psnr_after},f,ensure_ascii=False,indent=2)

def qa_modelos_locais(destino,config,entrada):
    import hashlib,numpy as np
    from PIL import Image
    from app.ensaios_motriz import ensaiar
    p=Path(entrada);before=hashlib.sha256(p.read_bytes()).hexdigest()
    with Image.open(p) as im:a=np.asarray(im.convert("RGB")).copy()
    src,hat,hmeta=ensaiar(a,"hatl",config)
    ref,dep,dmeta=ensaiar(a,"depth",config)
    assert src.shape==hat.shape and ref.shape==dep.shape and hmeta["nao_recuperacao_optica"] and dmeta["metrica"] is False
    assert hashlib.sha256(p.read_bytes()).hexdigest()==before
    with Path(destino).open("x",encoding="utf8") as f:json.dump({"ok":True,"hatl":hmeta,"depth":dmeta,"source_unchanged":True,"cpu":True},f,ensure_ascii=False,indent=2)

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--smoke-file":
        try:smoke(sys.argv[2])
        except Exception:sys.exit(1)
    elif len(sys.argv)==3 and sys.argv[1]=="--qa-runtime-file":
        try:qa_runtime(sys.argv[2])
        except Exception:sys.exit(1)
    elif len(sys.argv)==3 and sys.argv[1]=="--qa-optics-file":
        try:qa_optics(sys.argv[2])
        except Exception:sys.exit(1)
    elif len(sys.argv)==3 and sys.argv[1]=="--qa-structural-file":
        try:qa_structural(sys.argv[2])
        except Exception:sys.exit(1)
    elif len(sys.argv)==3 and sys.argv[1]=="--qa-semantica-wiener-file":
        try:
            from app.qa_semantica_wiener import executar
            executar(sys.argv[2])
        except Exception:sys.exit(1)
    elif len(sys.argv)==5 and sys.argv[1]=="--qa-modelos-locais-file":
        try:qa_modelos_locais(sys.argv[2],sys.argv[3],sys.argv[4])
        except Exception:sys.exit(1)
    else:main()
