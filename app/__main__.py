import argparse
import json
import os
from pathlib import Path
from PIL import Image, ImageTk
from .effects import abrir, aplicar, calibrar
from .graph import Grafo

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--autoteste",action="store_true")
    p.add_argument("--calibrar",nargs=2,metavar=("ORIGINAL","ALVO"))
    p.add_argument("--validar",nargs=3,metavar=("ORIGINAL","ALVO","RECEITA_JSON"))
    p.add_argument("--aplicar",nargs=3,metavar=("ORIGINAL","RECEITA_JSON","SAIDA_PNG"))
    p.add_argument("--exportar-experiencias",type=Path)
    args=p.parse_args()
    if args.autoteste:
        a=Image.new("RGBA",(24,24),(80,100,120,255));b=aplicar(a,[{"op":"brilho","valor":1.5}])
        r=calibrar(a,b);assert r["melhorou"];print(json.dumps(r));return
    pasta=Path(os.environ.get("FOTON_DADOS") or Path(os.environ.get("LOCALAPPDATA",str(Path.home()/".local/share")))/"FotonStudio")
    if args.calibrar or args.aplicar or args.exportar_experiencias or args.validar:
        if sum(bool(x) for x in (args.calibrar,args.aplicar,args.exportar_experiencias,args.validar))!=1:
            p.error("Escolha uma operação por chamada.")
        rede=Grafo(pasta/"experiencias.sqlite")
        if args.exportar_experiencias:
            rede.exportar(args.exportar_experiencias);return
        if args.calibrar:
            a,b=(abrir(x) for x in args.calibrar)
            r=calibrar(a,b);exp=rede.registrar(a,b,r["receita"])
            print(json.dumps({**r,"experiencia":exp},ensure_ascii=False));return
        if args.validar:
            original,alvo,receita_path=args.validar
            r=rede.validar(abrir(original),abrir(alvo),json.loads(Path(receita_path).read_text(encoding="utf-8")))
            print(json.dumps(r,ensure_ascii=False));return
        original,receita_path,destino=args.aplicar
        if Path(destino).suffix.lower()!=".png":raise ValueError("Destino deve ser PNG.")
        a=abrir(original);receita=json.loads(Path(receita_path).read_text(encoding="utf-8"))
        b=aplicar(a,receita)
        if Path(destino).resolve()==Path(original).resolve():raise ValueError("Preserve o original.")
        import io
        buffer=io.BytesIO();b.save(buffer,format="PNG")
        with Path(destino).open("xb") as f:f.write(buffer.getvalue())
        try:
            eid=rede.registrar_uso(a,b,receita)
        except Exception:
            print(json.dumps({"estado":"exportado","aviso":"Arquivo salvo; memória indisponível."}));return
        print(json.dumps({"estado":"exportado","experiencia_id":eid}));return
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    from ferramentas.gerar_identidade import garantir
    if os.name=="nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FotonStudio.Editor")
    root=tk.Tk();root.title("FOTON Studio — 0.3.0");root.geometry("1200x820");root.minsize(900,650);root.configure(bg="#0A1428")
    pasta.mkdir(parents=True,exist_ok=True)
    png,ico=garantir(pasta/"identidade_visual")
    icon=tk.PhotoImage(file=str(png));root.iconphoto(True,icon)
    if os.name=="nt":root.iconbitmap(str(ico))
    rede=Grafo(pasta/"experiencias.sqlite")
    estado={"original":None,"saida":None,"alvo":None,"receita":[],"fotos":[],"origem":None}
    barra=ttk.Frame(root);barra.pack(fill="x",padx=14,pady=10)
    tk.Label(barra,text="FOTON Studio",font=("Segoe UI",22,"bold"),fg="#087EAA").pack(side="left",padx=12)
    status=tk.StringVar(value="Abra uma imagem para começar.")
    centro=ttk.Frame(root);centro.pack(fill="both",expand=True,padx=14)
    controles=ttk.Frame(centro,width=220);controles.pack(side="right",fill="y",padx=(12,0))
    painel=ttk.Frame(centro);painel.pack(side="left",fill="both",expand=True)
    painel.columnconfigure(0,weight=1);painel.columnconfigure(1,weight=1);painel.rowconfigure(1,weight=1)
    ttk.Label(painel,text="ORIGINAL").grid(row=0,column=0);ttk.Label(painel,text="PRÉVIA").grid(row=0,column=1)
    views=[ttk.Label(painel),ttk.Label(painel)]
    for i,v in enumerate(views):v.grid(row=1,column=i,sticky="nsew",padx=5,pady=5)
    ttk.Label(root,textvariable=status,wraplength=1080).pack(fill="x",padx=14,pady=12)
    def mostrar():
        fotos=[]
        for v,im in zip(views,[estado["original"],estado["saida"]]):
            if im is not None:
                a=im.copy();a.thumbnail((430,530));f=ImageTk.PhotoImage(a);v.configure(image=f);fotos.append(f)
        estado["fotos"]=fotos
    def abrir_imagem():
        path=filedialog.askopenfilename(filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff")])
        if path:
            try:
                im=abrir(path);estado.update(original=im,saida=im.copy(),alvo=None,receita=[],origem=Path(path).resolve());mostrar();status.set("Imagem aberta. Original preservado.")
            except Exception as e:messagebox.showerror("Imagem",str(e))
    def atualizar(receita):
        if estado["original"] is None:return
        estado["saida"]=aplicar(estado["original"],receita);estado["receita"]=receita;mostrar()
    def manual():
        try:atualizar([{"op":k,"valor":v.get()} for k,v in sliders.items()])
        except Exception as e:messagebox.showerror("Efeito",str(e))
    def mimetismo():
        if estado["original"] is None:return messagebox.showinfo("FOTON","Abra a imagem original.")
        path=filedialog.askopenfilename(title="Referência alinhada, mesma imagem com efeito",filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp")])
        if not path:return
        try:
            alvo=abrir(path);r=calibrar(estado["original"],alvo)
            estado["alvo"]=alvo;atualizar(r["receita"])
            exp=rede.registrar(estado["original"],alvo,r["receita"])
            status.set(f"Erro RGB: {r['erro_base']:.4f} → {r['erro_final']:.4f}. {r['candidatos']} candidatos; {exp['estado']}. Evidência local, sem garantia de generalização.")
        except Exception as e:messagebox.showerror("Mimetismo",str(e))
    def salvar():
        if estado["saida"] is None:return
        path=filedialog.asksaveasfilename(defaultextension=".png",filetypes=[("PNG","*.png")])
        if path:
            try:
                dest=Path(path).resolve()
                if dest==estado["origem"] or dest.exists():raise ValueError("Escolha um novo arquivo; originais e saídas existentes são preservados.")
                estado["saida"].save(dest)
                try:
                    rede.registrar_uso(estado["original"],estado["saida"],estado["receita"])
                    status.set("PNG exportado; uso registrado sem inferir qualidade.")
                except Exception:
                    status.set("PNG exportado; registro de experiência indisponível.")
            except Exception as e:messagebox.showerror("Exportar",str(e))
    def reset():
        atualizar([])
        for v in sliders.values():v.set(1)
    def biblioteca():
        receitas=rede.receitas()
        w=tk.Toplevel(root);w.title("Receitas aprendidas");w.geometry("640x440")
        box=tk.Listbox(w);box.pack(fill="both",expand=True,padx=12,pady=12)
        for r in receitas:box.insert("end",f"{r['estado']} | {r['pares']} imagens | ganho {r['ganho_medio']:.4f} | {r['receita']}")
        def usar():
            if box.curselection():atualizar(receitas[box.curselection()[0]]["receita"]);w.destroy()
        ttk.Button(w,text="Aplicar receita selecionada",command=usar).pack(pady=8)
    for label,cmd in [("Abrir imagem",abrir_imagem),("Mimetizar efeito",mimetismo),("Biblioteca de receitas",biblioteca),("Exportar PNG",salvar)]:
        ttk.Button(barra,text=label,command=cmd).pack(side="left",padx=4)
    sliders={}
    for k,lo,hi in [("brilho",.5,1.8),("contraste",.5,1.8),("saturacao",0,2),("nitidez",0,2)]:
        ttk.Label(controles,text=k.capitalize()).pack(pady=(12,0));v=tk.DoubleVar(value=1);sliders[k]=v
        ttk.Scale(controles,from_=lo,to=hi,variable=v,orient="horizontal").pack(fill="x")
    ttk.Button(controles,text="Aplicar ajustes",command=manual).pack(fill="x",pady=12)
    ttk.Button(controles,text="Restaurar original",command=reset).pack(fill="x")
    root.mainloop()
if __name__=="__main__":main()
