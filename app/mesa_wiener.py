"""FOTON: ensaio Wiener local opcional. Não entra na receita global nem modifica estado da imagem aberta."""
from pathlib import Path
from PIL import Image
import numpy as np
import cv2
from .diagnostico_estrutural import diagnosticar, diagnosticar_regiao
from .wiener_calibrado import wiener_calibrado, _lin, _srgb

def _rgba(im):
    if not isinstance(im,Image.Image) or min(im.size)<24 or im.width*im.height>20_000_000:raise ValueError("Imagem de 24x24 a 20 megapixels necessária.")
    return np.asarray(im.convert("RGBA"))

def _roi(roi,W,H):
    if not isinstance(roi,(tuple,list)) or len(roi)!=4 or any(type(z)!=int for z in roi):raise ValueError("ROI inválida.")
    x,y,w,h=roi
    if x<0 or y<0 or min(w,h)<24 or max(w,h)>640 or x+w>W or y+h>H:raise ValueError("ROI deve estar na imagem, entre 24 e 640 pixels por eixo.")
    return x,y,w,h

def analisar_regioes(im,tile=384):
    a=_rgba(im);diag=diagnosticar(cv2.cvtColor(a[...,:3],cv2.COLOR_RGB2BGR),tile=tile);out=[]
    for r in diag["regioes"]:
        x,y,w,h=r["roi_px"];opaque=bool(np.all(a[y:y+h,x:x+w,3]==255));d=r["decisao"]
        eligible=opaque and d["classe"] in ("estrutura_desfocada_candidata","desfoque_indeterminado") and "deblur_candidato_A_B" in d["especialistas"]
        out.append({"roi_px":r["roi_px"],"classe":d["classe"] if opaque else "preservar_transparencia", "elegivel_diagnostico":eligible,"confianca_heuristica":d["confianca_heuristica"] if opaque else None, "largura_borda_px":r["metricas"]["largura_borda_px"] if opaque else None})
    return {"regioes":out, "cobertura_rel":diag["cobertura_rel"],"alerta":"Área elegível ainda exige PSF medido, ruído aceitável e comparação A/B. Não identifica desfoque original."}

def gerar_candidato(im,roi,sigma,K,sigma_medido,erro_psf,ruido,fonte,intensidade=.8):
    a=_rgba(im);H,W=a.shape[:2];x,y,w,h=_roi(roi,W,H);crop=a[y:y+h,x:x+w];bgr=cv2.cvtColor(crop[...,:3],cv2.COLOR_RGB2BGR)
    if not isinstance(fonte,str) or not fonte.strip():raise ValueError("Informe a fonte da medição real do PSF; não use estimativa visual.")
    if not np.all(crop[...,3]==255):return im.copy(),{"status":"abstido","motivo":"ROI com transparência: diagnóstico estrutural não confiável","roi_px":[x,y,w,h],"pixels_alterados":0,"recuperacao_optica_comprovada":False}
    diag=diagnosticar_regiao(bgr,max(H,W));e={"tipo":"psf_medido","sigma_px":sigma_medido,"incerteza_sigma_px":erro_psf,"ruido_sigma_8bit":ruido,"fonte":fonte.strip()}
    # Mantém borda exata e suaviza somente a transição da ROI para evitar emendas.
    yy,xx=np.indices((h,w));dist=np.minimum(np.minimum(xx,w-1-xx),np.minimum(yy,h-1-yy));edge=min(10,max(2,min(w,h)//14));prot=dist<edge
    v,info=wiener_calibrado(bgr,sigma,K,e,intensidade,proteger=prot,alpha=crop[...,3],diagnostico=diag);info["roi_px"]=[x,y,w,h];info["diagnostico_classe"]=diag["decisao"]["classe"]
    if info["status"]!="candidato":return im.copy(),info
    fade=np.clip((dist.astype(np.float32)-edge)/max(3,min(14,min(w,h)//10)),0,1)[...,None]
    lin0=_lin(bgr.astype(np.float32)/255);lin1=_lin(v.astype(np.float32)/255);blend=np.rint(np.clip(_srgb(lin0+(lin1-lin0)*fade),0,1)*255).astype(np.uint8);blend[prot]=bgr[prot]
    out=im.convert("RGBA");rgba=crop.copy();rgba[...,:3]=cv2.cvtColor(blend,cv2.COLOR_BGR2RGB);out.paste(Image.fromarray(rgba),(x,y));out.info.update(im.info)
    delta=int(np.any(blend!=bgr,axis=2).sum());info["pixels_alterados_apos_margem"]=delta
    if delta==0:info.update(status="abstido",motivo="sem alteração após preservar a margem");return im.copy(),info
    return out,info

def exportar_candidato(im,meta,destino,origem):
    if meta.get("status")!="candidato":raise ValueError("Nenhum candidato aprovado pelo gate para exportar.")
    if not origem:raise ValueError("Origem não identificada.")
    p=Path(destino).resolve()
    if p==Path(origem).resolve() or p.exists():raise ValueError("Escolha um novo PNG; originais e arquivos existentes são preservados.")
    if p.suffix.lower()!=".png":raise ValueError("Escolha PNG.")
    import io
    buf=io.BytesIO();kw={k:im.info[k] for k in ("icc_profile","dpi") if im.info.get(k)};im.save(buf,format="PNG",**kw)
    with p.open("xb") as f:f.write(buf.getvalue())
    return str(p)

def abrir_mesa(root,imagem,origem):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    from PIL import ImageTk
    import queue,threading
    if imagem is None:return messagebox.showinfo("Wiener calibrado","Abra uma imagem antes.")
    im=imagem.convert("RGBA").copy();im.info.update(imagem.info);w=tk.Toplevel(root);w.title("Wiener calibrado · prévia local");w.geometry("1040x730");w.minsize(860,620);w.transient(root);w.grab_set()
    ttk.Label(w,text="Wiener calibrado · somente PSF medido",font=("Segoe UI",13,"bold")).pack(pady=(9,3))
    ttk.Label(w,text="Ensaio local na imagem aberta, independente dos ajustes globais. O motor não estima PSF nem recupera detalhe óptico comprovado.",wraplength=970).pack(padx=12,pady=(0,8))
    top=ttk.Frame(w);top.pack(fill="x",padx=12);campos={};entries=[]
    for j,(key,label,default) in enumerate((("sigma","Sigma a aplicar (px)",""),("K","K (regularização)","0.04"),("medido","Sigma PSF medido (px)",""),("erro","Incerteza PSF (px)",""),("ruido","Ruído medido (8-bit)",""))):
        var=tk.StringVar(value=default);campos[key]=var;ttk.Label(top,text=label).grid(row=0,column=j,padx=4,sticky="w");ent=ttk.Entry(top,textvariable=var,width=18,name="campo_"+key);ent.grid(row=1,column=j,padx=4,pady=(0,5),sticky="ew");entries.append(ent);top.columnconfigure(j,weight=1)
    ttk.Label(top,text="Fonte da medição PSF (obrigatória)").grid(row=2,column=0,padx=4,sticky="w");fonte=tk.StringVar();ent=ttk.Entry(top,textvariable=fonte,name="campo_fonte");ent.grid(row=3,column=0,columnspan=5,padx=4,pady=(0,6),sticky="ew");entries.append(ent)
    faixa=ttk.Frame(w);faixa.pack(fill="x",padx=12,pady=3);regvar=tk.StringVar();combo=ttk.Combobox(faixa,textvariable=regvar,values=(),state="disabled",name="regiao_wiener");combo.pack(side="left",fill="x",expand=True);nota=tk.StringVar(value="Analise as regiões antes de gerar uma prévia. Nenhuma alteração foi feita.")
    ttk.Label(w,textvariable=nota,wraplength=970).pack(fill="x",padx=12,pady=7)
    painel=ttk.Frame(w);painel.pack(fill="both",expand=True,padx=12);painel.columnconfigure((0,1),weight=1);painel.rowconfigure(1,weight=1)
    ttk.Label(painel,text="ANTES · ROI original").grid(row=0,column=0);ttk.Label(painel,text="DEPOIS · candidato").grid(row=0,column=1);views=[ttk.Label(painel,anchor="center") for _ in range(2)]
    for j,l in enumerate(views):l.grid(row=1,column=j,sticky="nsew",padx=6,pady=6)
    fotos=[];state={"regioes":[],"candidate":None,"meta":None,"busy":False,"epoch":0};q=queue.Queue();buttons=ttk.Frame(w);buttons.pack(fill="x",padx=12,pady=8)
    def invalidate(*_):
        state["epoch"]+=1;state["candidate"]=None;state["meta"]=None;exportar.configure(state="disabled")
        if state["regioes"] and not state["busy"]:nota.set("Parâmetros ou região alterados. Gere novamente a prévia.")
    def mostrar(roi,candidato):
        x,y,ww,hh=roi;box=(x,y,x+ww,y+hh);fotos.clear()
        for j,src in enumerate((im,candidato)):
            pic=src.crop(box);pic.thumbnail((460,390));ph=ImageTk.PhotoImage(pic);views[j].configure(image=ph);fotos.append(ph)
    def busy(flag):
        state["busy"]=flag;analisar.configure(state="disabled" if flag else "normal");gerar.configure(state="disabled" if flag or not state["regioes"] else "normal")
        combo.configure(state="disabled" if flag or not state["regioes"] else "readonly")
        for en in entries:en.configure(state="disabled" if flag else "normal")
    def receive():
        if not w.winfo_exists():return
        try:kind,payload,epoch=q.get_nowait()
        except queue.Empty:w.after(60,receive);return
        busy(False)
        if epoch!=state["epoch"]:nota.set("Parâmetros alterados durante cálculo; resultado descartado.");return
        if kind=="erro":nota.set(str(payload));return
        if kind=="diag":
            state["regioes"]=payload["regioes"];choices=[f"{j+1}: {r['roi_px']} · {r['classe']}"+(" · candidata" if r['elegivel_diagnostico'] else " · preservar/abster") for j,r in enumerate(state["regioes"])];combo.configure(values=choices,state="readonly")
            if choices:
                first=next((j for j,r in enumerate(state["regioes"]) if r['elegivel_diagnostico']),0);combo.current(first);mostrar(state["regioes"][first]["roi_px"],im)
            gerar.configure(state="normal" if choices else "disabled");nota.set(f"Diagnóstico: {len(choices)} regiões, {sum(r['elegivel_diagnostico'] for r in state['regioes'])} candidatas; cobertura {payload['cobertura_rel']*100:.1f}%. O PSF medido continua obrigatório.");return
        out,meta=payload;mostrar(meta["roi_px"],out)
        if meta["status"]!="candidato":nota.set("ABSTENÇÃO: "+meta["motivo"]+". Original e prévia global intactos.");return
        state["candidate"]=out;state["meta"]=meta;exportar.configure(state="normal");nota.set(f"CANDIDATO: {meta['pixels_alterados_apos_margem']} pixels na ROI. Compare; sem recuperação óptica comprovada. Só exporta por clique.")
    def start(kind,fn):
        if state["busy"]:return
        invalidate();epoch=state["epoch"];busy(True);nota.set("Processando localmente em CPU…")
        def worker():
            try:q.put((kind,fn(),epoch))
            except Exception as e:q.put(("erro",str(e),epoch))
        threading.Thread(target=worker,daemon=True).start();w.after(60,receive)
    def analyze():start("diag",lambda:analisar_regioes(im))
    def preview():
        try:
            j=combo.current()
            if j<0:raise ValueError("Selecione uma região do diagnóstico.")
            vals={k:float(v.get().replace(",",".")) for k,v in campos.items()};src=fonte.get().strip()
            if not src:raise ValueError("Informe a fonte da medição PSF.")
            roi=state["regioes"][j]["roi_px"]
        except Exception as e:invalidate();nota.set("Preencha todos os campos numéricos, ROI e fonte da medição: "+str(e));return
        start("preview",lambda:gerar_candidato(im,roi,vals["sigma"],vals["K"],vals["medido"],vals["erro"],vals["ruido"],src))
    def save():
        if state["candidate"] is None:return
        path=filedialog.asksaveasfilename(parent=w,defaultextension=".png",filetypes=[("PNG","*.png")])
        if not path:return
        try:exportar_candidato(state["candidate"],state["meta"],path,origem);nota.set("PNG candidato exportado; imagem original e prévia global preservadas.")
        except Exception as e:nota.set(str(e))
    analisar=ttk.Button(faixa,text="Analisar regiões",command=analyze);analisar.pack(side="left",padx=(8,0));gerar=ttk.Button(buttons,text="Gerar prévia Wiener",command=preview,state="disabled");gerar.pack(side="left",padx=4);exportar=ttk.Button(buttons,text="Exportar candidato PNG",command=save,state="disabled");exportar.pack(side="left",padx=4)
    ttk.Button(buttons,text="Fechar sem aplicar",command=w.destroy).pack(side="right",padx=4)
    for z in (*campos.values(),fonte,regvar):z.trace_add("write",invalidate)
    return w
