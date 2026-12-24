"""Mesa científica independente, sem aprendizado automático de resultados."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import ImageTk
from .effects import abrir
from .fotografia import exportar_png
from . import visao

def abrir_mesa(root,base,rede):
    w=tk.Toplevel(root);w.title("FOTON — Engenharia óptica e validação");w.geometry("1120x750");w.minsize(950,650)
    dados={"a":base.copy() if base is not None else None,"b":None,"out":None,"mapa":None,"fotos":[]}
    bar=ttk.Frame(w);bar.pack(fill="x",padx=10,pady=10)
    status=tk.StringVar(value="Use imagens opacas. Alinhamento precisa ser confirmado pelo operador.")
    deps=visao.disponibilidade()
    ttk.Label(w,text=" | ".join(k+": "+(v["versao"] if v["disponivel"] else "não instalado") for k,v in deps.items()),wraplength=1000).pack(fill="x",padx=10)
    corpo=ttk.Frame(w);corpo.pack(fill="both",expand=True,padx=10)
    for i in range(2):corpo.columnconfigure(i,weight=1,uniform="foto");corpo.rowconfigure(2*i+1,weight=1)
    labels=[]
    for i,t in enumerate(("ORIGINAL","REFERÊNCIA","RESULTADO","MAPA DE BORDAS")):
        r,c=2*(i//2),i%2
        ttk.Label(corpo,text=t,style="Section.TLabel").grid(row=r,column=c,pady=3)
        label=tk.Label(corpo,text="Sem imagem",bg="#2B2B2B",fg="#E8EEF5")
        label.grid(row=r+1,column=c,padx=4,pady=4,sticky="nsew");labels.append(label)
    aligned=tk.BooleanVar(value=False)
    rod=ttk.Frame(w);rod.pack(fill="x",padx=10,pady=6)
    ttk.Checkbutton(rod,text="Confirmo par alinhado",variable=aligned).pack(side="left")
    def seguro(fn):
        try:fn()
        except Exception as exc:messagebox.showerror("Engenharia óptica",str(exc),parent=w)
    def mostrar():
        fotos=[]
        for label,key in zip(labels,("a","b","out","mapa")):
            im=dados[key]
            if im is None:label.configure(image="",text="Sem imagem");continue
            a=im.copy();a.thumbnail((460,220));pic=ImageTk.PhotoImage(a)
            label.configure(image=pic,text="");fotos.append(pic)
        dados["fotos"]=fotos
    def escolher(key):
        p=filedialog.askopenfilename(parent=w,filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff")])
        if p:
            dados[key]=abrir(p);aligned.set(False)
            if key=="a":dados.update(out=None,mapa=None)
            mostrar()
    def original():
        if dados["a"] is None:raise ValueError("Abra o original.")
        return dados["a"]
    def analise():
        im=dados["out"] if dados["out"] is not None else original()
        m,mapa=visao.analisar(im);dados["mapa"]=mapa;mostrar()
        status.set(f"Amostra {m['amostra']} | variância Laplaciano {m['variancia_laplaciano']:.2f} | fração bordas {m['fracao_bordas']:.4f}. Descritores, não nota de qualidade.")
    def filtro(fn):
        dados["out"]=fn(original());dados["mapa"]=None;mostrar()
        status.set("Resultado calculado a partir do original; sem sobrescrita.")
    def comparar():
        if not aligned.get() or dados["b"] is None:raise ValueError("Abra a referência e confirme alinhamento.")
        im=dados["out"] if dados["out"] is not None else original()
        m=visao.comparar(im,dados["b"])
        iou="n/d" if m["iou_bordas"] is None else f"{m['iou_bordas']:.4f}"
        status.set(f"SSIM {m['ssim']:.5f} | ΔE00 médio {m['delta_e_2000_medio']:.3f} | P95 {m['delta_e_2000_p95']:.3f} | IoU bordas {iou} | {m['amostra']} | sRGB presumido.")
    def exportar():
        if dados["out"] is None:raise ValueError("Calcule um resultado.")
        p=filedialog.asksaveasfilename(parent=w,defaultextension=".png",filetypes=[("PNG","*.png")])
        if p:exportar_png(p,dados["out"]);status.set("PNG exportado.")
    def camadas():
        if dados["out"] is None:raise ValueError("Calcule um resultado.")
        from .mesa_camadas import abrir_mesa as abrir_camadas
        abrir_camadas(w,dados["out"],rede)
    for t,fn in (("Original",lambda:escolher("a")),("Referência",lambda:escolher("b")),("CLAHE",lambda:filtro(visao.realce_local)),("Ruído bilateral",lambda:filtro(visao.reduzir_ruido)),("Analisar bordas",analise),("Exportar PNG",exportar),("Camadas",camadas)):
        ttk.Button(bar,text=t,command=lambda fn=fn:seguro(fn)).pack(side="left",padx=3)
    ttk.Button(rod,text="Comparar SSIM / ΔE00",command=lambda:seguro(comparar)).pack(side="left",padx=8)
    ttk.Button(rod,text="Fechar",command=w.destroy).pack(side="right")
    ttk.Label(w,textvariable=status,wraplength=1000).pack(fill="x",padx=10,pady=8)
    mostrar()
