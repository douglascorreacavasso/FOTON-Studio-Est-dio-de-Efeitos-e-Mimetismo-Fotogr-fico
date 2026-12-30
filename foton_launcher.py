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
    else:main()
