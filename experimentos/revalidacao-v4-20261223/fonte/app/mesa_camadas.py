import io
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import ImageTk
from .effects import abrir
from .camadas import Projeto
from .projeto_arquivo import salvar_projeto, abrir_projeto

def abrir_mesa(root,base,rede):
    p=Projeto(base);w=tk.Toplevel(root);w.title("FOTON — camadas");w.geometry("1080x740");w.minsize(850,620);w.transient(root);w.grab_set()
    ttk.Label(w,text="Camadas raster — modo normal, originais preservados").pack(pady=10)
    corpo=ttk.Frame(w);corpo.pack(fill="both",expand=True,padx=12)
    vista=ttk.Label(corpo,anchor="center");vista.pack(side="left",fill="both",expand=True)
    painel=ttk.Frame(corpo);painel.pack(side="right",fill="y")
    lista=tk.Listbox(painel,width=36,height=8);lista.pack(fill="x")
    campos={k:tk.StringVar() for k in ("x","y","opacidade")}
    for k,v in campos.items():
        ttk.Label(painel,text=k.capitalize()).pack(anchor="w")
        ttk.Entry(painel,textvariable=v).pack(fill="x")
    vis=tk.BooleanVar();ttk.Checkbutton(painel,text="Visível",variable=vis).pack(anchor="w")
    foto=None
    def idx():
        if not lista.curselection():raise ValueError("Selecione uma camada.")
        return len(p.camadas)-1-lista.curselection()[0]
    def selecionar(_=None):
        try:c=p.camadas[idx()]
        except ValueError:return
        for k,v in campos.items():v.set(str(getattr(c,k)))
        vis.set(c.visivel)
    def mostrar(i=None):
        nonlocal foto
        lista.delete(0,"end")
        for c in reversed(p.camadas):lista.insert("end",f"{c.nome} | {c.opacidade}% | {'visível' if c.visivel else 'oculta'}"+(" | máscara" if c.mascara is not None else ""))
        if i is None:i=len(p.camadas)-1
        lista.selection_set(len(p.camadas)-1-i);selecionar()
        im=p.renderizar();im.thumbnail((650,530));foto=ImageTk.PhotoImage(im);vista.configure(image=foto)
    def seguro(fn):
        try:fn()
        except Exception as e:messagebox.showerror("Camadas",str(e),parent=w)
    def escolher():
        return filedialog.askopenfilename(parent=w,filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff")])
    def adicionar():
        f=escolher()
        if f:mostrar(p.adicionar(Path(f).stem,abrir(f)))
    def editar():
        i=idx();p.editar(i,**{k:int(v.get()) for k,v in campos.items()},visivel=vis.get());mostrar(i)
    def mascara():
        i=idx();f=escolher()
        if f:p.editar(i,mascara=abrir(f).convert("L"));mostrar(i)
    def limpar():
        i=idx();p.editar(i,mascara=None);mostrar(i)
    def remover():
        i=idx()
        if messagebox.askyesno("Remover","Remover da composição? O arquivo original será preservado.",parent=w):
            p.remover(i);mostrar(min(i,len(p.camadas)-1))
    def salvar_composicao():
        f=filedialog.asksaveasfilename(parent=w,defaultextension=".foton",filetypes=[("Projeto FOTON","*.foton")])
        if f:
            salvar_projeto(p,f)
            messagebox.showinfo("Projeto","Projeto salvo com camadas editáveis.",parent=w)
    def abrir_composicao():
        nonlocal p
        f=filedialog.askopenfilename(parent=w,filetypes=[("Projeto FOTON","*.foton")])
        if f and messagebox.askyesno("Abrir projeto","Substituir a composição atual? Salve antes se necessário.",parent=w):
            novo=abrir_projeto(f)
            p=novo;mostrar()
    def exportar():
        f=filedialog.asksaveasfilename(parent=w,defaultextension=".png",filetypes=[("PNG","*.png")])
        if not f:return
        if Path(f).suffix.lower()!=".png":raise ValueError("Escolha PNG.")
        im=p.renderizar();buf=io.BytesIO();im.save(buf,format="PNG")
        with Path(f).open("xb") as arq:arq.write(buf.getvalue())
        try:rede.registrar_composicao(im,p.resumo())
        except Exception:messagebox.showwarning("Memória","PNG salvo; memória indisponível.",parent=w);return
        messagebox.showinfo("Exportação","PNG salvo; uso registrado sem inferir qualidade.",parent=w)
    for label,fn in [("Aplicar propriedades",editar),("Adicionar camada",adicionar),("Subir",lambda:mostrar(p.mover(idx(),1))),("Descer",lambda:mostrar(p.mover(idx(),-1))),("Importar máscara",mascara),("Remover máscara",limpar),("Remover camada",remover)]:
        ttk.Button(painel,text=label,command=lambda f=fn:seguro(f)).pack(fill="x",pady=2)
    rodape=ttk.Frame(w);rodape.pack(fill="x",padx=12,pady=10)
    ttk.Button(rodape,text="Exportar composição PNG",command=lambda:seguro(exportar)).pack(side="left")
    ttk.Button(rodape,text="Salvar projeto",command=lambda:seguro(salvar_composicao)).pack(side="left",padx=5)
    ttk.Button(rodape,text="Abrir projeto",command=lambda:seguro(abrir_composicao)).pack(side="left",padx=5)
    ttk.Button(rodape,text="Fechar",command=w.destroy).pack(side="right")
    lista.bind("<<ListboxSelect>>",selecionar);mostrar()
