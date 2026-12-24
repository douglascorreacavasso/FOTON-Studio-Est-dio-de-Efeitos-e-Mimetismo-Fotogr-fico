"""Bancada de cor, mimetismo, comparação e automação."""
import json
import queue
import threading
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from PIL import ImageTk
from .effects import abrir
from . import fotografia as f

TIPOS=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff")]

def abrir_mesa(root,base,rede):
    w=tk.Toplevel(root);w.title("FOTON — Laboratório fotográfico");w.geometry("1200x780");w.minsize(960,690)
    w.transient(root)
    state={"base":base.copy() if base is not None else None,"ref":None,"out":None,"mask":None,"lut":None,"r":None,"fotos":[],"busy":False}
    status=tk.StringVar(value="Abra uma imagem. Receitas LUT são independentes da rede de ajustes clássicos.")
    barra=ttk.Frame(w);barra.pack(fill="x",padx=12,pady=8)
    corpo=ttk.Frame(w);corpo.pack(fill="both",expand=True,padx=12)
    gal=ttk.Frame(corpo);gal.pack(side="left",fill="both",expand=True)
    gal.rowconfigure(1,weight=1);gal.rowconfigure(3,weight=1)
    views=[]
    for i,title in enumerate(("ORIGINAL","REFERÊNCIA","REPRODUÇÃO","DIFERENÇA / MÁSCARA")):
        row,col=2*(i//2),i%2
        gal.columnconfigure(col,weight=1,uniform="foto")
        ttk.Label(gal,text=title,style="Section.TLabel").grid(row=row,column=col,pady=4)
        v=tk.Label(gal,bg="#2B2B2B",fg="#E8EEF5",text="Sem imagem")
        v.grid(row=row+1,column=col,sticky="nsew",padx=4,pady=4);views.append(v)
    painel=ttk.Frame(corpo,width=300);painel.pack(side="right",fill="y",padx=(8,0))
    hist=tk.Canvas(painel,width=276,height=110,bg="#171F2B",highlightthickness=0);hist.pack(pady=5)
    ttk.Label(painel,text="Histograma RGB / resultado").pack()
    pontos=[tk.IntVar(value=n) for n in (64,128,192)]
    for titulo,var in zip(("Sombras (64)","Meios-tons (128)","Altas luzes (192)"),pontos):
        row=ttk.Frame(painel);row.pack(fill="x",pady=2)
        ttk.Label(row,text=titulo).pack(side="left")
        ttk.Spinbox(row,from_=0,to=255,textvariable=var,width=6).pack(side="right")
    intensidade=tk.IntVar(value=100);suave=tk.IntVar(value=0)
    ttk.Label(painel,text="Intensidade global / 0–100").pack(anchor="w")
    ttk.Spinbox(painel,from_=0,to=100,textvariable=intensidade).pack(fill="x")
    ttk.Label(painel,text="Suavização da máscara / px").pack(anchor="w")
    ttk.Spinbox(painel,from_=0,to=100,textvariable=suave).pack(fill="x")
    aligned=tk.BooleanVar(value=False)
    ttk.Checkbutton(painel,text="Confirmo par alinhado",variable=aligned).pack(anchor="w")
    def seguro(fn):
        try:
            if state["busy"]:raise ValueError("Aguarde o lote ou cancele.")
            fn()
        except Exception as exc:messagebox.showerror("FOTON",str(exc),parent=w)
    def precisa():
        if state["base"] is None:raise ValueError("Abra o original.")
    def render(extra=None):
        fotos=[]
        for v,im in zip(views,(state["base"],state["ref"],state["out"],extra)):
            if im is None:v.configure(image="",text="Sem imagem");continue
            a=im.copy();a.thumbnail((390,230));pic=ImageTk.PhotoImage(a)
            v.configure(image=pic,text="");fotos.append(pic)
        state["fotos"]=fotos
        hist.delete("all")
        if state["out"] is not None:
            try:hs=f.histograma(state["out"])
            except ValueError:return
            peak=max(max(c) for c in hs)
            for c,color in zip(hs,("#FF7272","#43E6D5","#6698FF")):
                coords=[]
                for i,x in enumerate(c):coords.extend((10+i,105-95*x/peak))
                hist.create_line(*coords,fill=color)
    def recalcular():
        precisa();r=f.receita(state["lut"] or f.curva([64,128,192]),intensidade.get())
        out=f.aplicar_lut(state["base"],r,state["mask"])
        state.update(r=r,out=out)
        s="Receita LUT congelada; alpha preservado."
        if state["ref"] is not None:
            s+=f" | CDF original {f.distancia_cdf(state['base'],state['ref']):.5f} → resultado {f.distancia_cdf(out,state['ref']):.5f} (cor marginal, não fidelidade geral)."
        status.set(s);render(state["mask"])
    def abrir_img(chave):
        path=filedialog.askopenfilename(parent=w,filetypes=TIPOS)
        if not path:return
        im=abrir(path);f.histograma(im)
        state[chave]=im;aligned.set(False)
        if chave=="base":state.update(mask=None,lut=None,r=None,out=im.copy())
        render(state["mask"]);status.set("Imagem carregada. Recalcule o efeito desejado.")
    def tonal():
        precisa();state["lut"]=f.curva([v.get() for v in pontos]);recalcular()
    def mimetizar():
        precisa()
        if state["ref"] is None:raise ValueError("Abra a referência.")
        state["lut"]=f.quantis(state["base"],state["ref"]);recalcular()
    def mascara(tipo):
        precisa()
        if tipo=="importar":
            path=filedialog.askopenfilename(parent=w,filetypes=TIPOS)
            if not path:return
            m=abrir(path).convert("L")
            if m.size!=state["base"].size:raise ValueError("Máscara deve ter a dimensão do original.")
        elif tipo=="elipse":m=f.mascara_elipse(state["base"].size,suave.get())
        elif tipo=="inversa":
            if state["mask"] is None:raise ValueError("Crie uma máscara primeiro.")
            from PIL import ImageChops
            m=ImageChops.invert(state["mask"])
        else:m=None
        state["mask"]=m;recalcular()
    def comparar():
        if not aligned.get() or state["ref"] is None or state["out"] is None:raise ValueError("Confirme um par alinhado e carregue as imagens.")
        m,diff=f.comparar_alinhadas(state["out"],state["ref"])
        psnr="∞" if m["psnr_db"] is None else f"{m['psnr_db']:.2f} dB"
        status.set(f"Erro RGB visível {m['mae_rgb']:.6f} | PSNR {psnr} | mapa ampliado 4×; alinhamento informado pelo usuário.")
        render(diff)
    def salvar_r():
        if state["r"] is None:raise ValueError("Calcule a receita primeiro.")
        if state["mask"] is not None and not messagebox.askyesno("Receita global","A máscara não faz parte da LUT exportada. Continuar?",parent=w):return
        p=filedialog.asksaveasfilename(parent=w,defaultextension=".json",filetypes=[("Receita LUT","*.json")])
        if p:f.salvar_receita(p,state["r"]);status.set("Receita LUT salva.")
    def carregar_r():
        precisa();p=filedialog.askopenfilename(parent=w,filetypes=[("Receita LUT","*.json")])
        if p:
            r=f.carregar_receita(p);state["lut"]=r["lut"];intensidade.set(r["intensidade"]);recalcular()
    def exportar():
        if state["out"] is None:raise ValueError("Sem resultado.")
        p=filedialog.asksaveasfilename(parent=w,defaultextension=".png",filetypes=[("PNG","*.png")])
        if p:f.exportar_png(p,state["out"]);status.set("PNG exportado, original preservado.")
    def camadas():
        if state["out"] is None:raise ValueError("Sem resultado.")
        from .mesa_camadas import abrir_mesa as abrir_camadas
        abrir_camadas(w,state["out"],rede)
    stop=threading.Event()
    def lote():
        if state["r"] is None:raise ValueError("Calcule ou importe uma receita.")
        if state["mask"] is not None:raise ValueError("Retire a máscara: lote aplica LUT global.")
        paths=filedialog.askopenfilenames(parent=w,filetypes=TIPOS)
        if not paths:return
        pasta=filedialog.askdirectory(parent=w)
        if not pasta:return
        if not messagebox.askyesno("Lote",f"Processar {len(paths)} imagens em {pasta}? Não sobrescreve arquivos.",parent=w):return
        r=f.validar_receita(state["r"]);q=queue.Queue();stop.clear();state["busy"]=True
        def job():
            try:q.put(("fim",f.lote(paths,pasta,r,lambda i,n:q.put(("prog",(i,n))),stop.is_set)))
            except Exception as exc:q.put(("erro",str(exc)))
        def poll():
            try:
                while True:
                    tipo,val=q.get_nowait()
                    if tipo=="prog":status.set(f"Lote: {val[0]}/{val[1]}")
                    else:
                        state["busy"]=False
                        if tipo=="erro":messagebox.showerror("Lote",val,parent=w);return
                        ok=sum(x["estado"]=="exportado" for x in val["itens"])
                        status.set(f"Lote: {ok} exportadas, {len(val['itens'])-ok} falhas; cancelado: {val['cancelado']}.")
                        p=filedialog.asksaveasfilename(parent=w,defaultextension=".json",filetypes=[("Manifesto","*.json")])
                        if p:
                            try:f._exclusivo(p,json.dumps(val,ensure_ascii=False,indent=2).encode("utf-8"))
                            except Exception as exc:messagebox.showerror("Manifesto",str(exc),parent=w)
                        return
            except queue.Empty:w.after(100,poll)
        threading.Thread(target=job,daemon=True).start();w.after(100,poll)
    def fechar():
        if state["busy"]:
            stop.set();status.set("Cancelamento solicitado; aguarde a imagem atual.");return
        w.destroy()
    w.protocol("WM_DELETE_WINDOW",fechar)
    for text,fn in (("Abrir original",lambda:abrir_img("base")),("Abrir referência",lambda:abrir_img("ref")),("Importar LUT",carregar_r),("Salvar LUT",salvar_r),("Exportar PNG",exportar),("Enviar às camadas",camadas)):
        ttk.Button(barra,text=text,command=lambda fn=fn:seguro(fn)).pack(side="left",padx=3)
    for text,fn in (("Aplicar curva tonal",tonal),("Mimetizar por quantis RGB",mimetizar),("Recalcular intensidade",recalcular),("Máscara elíptica",lambda:mascara("elipse")),("Importar máscara",lambda:mascara("importar")),("Inverter máscara",lambda:mascara("inversa")),("Limpar máscara",lambda:mascara("limpar")),("Comparar / mapa de diferenças",comparar)):
        ttk.Button(painel,text=text,command=lambda fn=fn:seguro(fn)).pack(fill="x",pady=1)
    rod=ttk.Frame(w);rod.pack(fill="x",padx=12,pady=6)
    ttk.Button(rod,text="Processar lote",command=lambda:seguro(lote)).pack(side="left")
    ttk.Button(rod,text="Cancelar lote",command=stop.set).pack(side="left",padx=4)
    ttk.Button(rod,text="Fechar",command=fechar).pack(side="right")
    ttk.Label(w,textvariable=status,wraplength=1050).pack(fill="x",padx=12,pady=7)
    if state["base"] is not None:state["out"]=state["base"].copy()
    render()
