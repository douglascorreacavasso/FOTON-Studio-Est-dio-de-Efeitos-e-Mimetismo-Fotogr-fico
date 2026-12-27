# Janela do Windows • infraestrutura Codex, 27/12/2026
def janela_desktop(root):
    import sys
    if sys.platform == 'win32':
        root.after(60, lambda: _integrar_topo(root))
    return root


def _integrar_topo(root):
    import ctypes
    from ctypes import wintypes
    import tkinter as tk
    from tkinter import ttk
    name = '.!frame'
    head = root.nametowidget(name) if name else root
    u=ctypes.WinDLL('user32',use_last_error=True);g=ctypes.WinDLL('gdi32')
    u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];u.GetAncestor.restype=wintypes.HWND
    u.GetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int];u.GetWindowLongW.restype=ctypes.c_long
    u.SetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int,ctypes.c_long];u.SetWindowLongW.restype=ctypes.c_long
    u.SetWindowPos.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
    u.IsZoomed.argtypes=[wintypes.HWND];u.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
    u.ShowWindow.argtypes=[wintypes.HWND,ctypes.c_int]
    u.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    u.SetWindowRgn.argtypes=[wintypes.HWND,wintypes.HANDLE,wintypes.BOOL]
    g.CreateRoundRectRgn.argtypes=[ctypes.c_int]*6;g.CreateRoundRectRgn.restype=wintypes.HANDLE
    g.DeleteObject.argtypes=[wintypes.HANDLE]
    g.CreateRectRgn.argtypes=[ctypes.c_int]*4;g.CreateRectRgn.restype=wintypes.HANDLE
    g.CombineRgn.argtypes=[wintypes.HANDLE,wintypes.HANDLE,wintypes.HANDLE,ctypes.c_int]
    def hwnd():return u.GetAncestor(root.winfo_id(),2)
    last_region=[None]
    def region(event=None):
        if event is not None and event.widget!=root:return
        h=hwnd()
        if not h:return
        a=wintypes.RECT();u.GetWindowRect(h,ctypes.byref(a));w=a.right-a.left;z=a.bottom-a.top
        zoomed=bool(u.IsZoomed(h));key=(h,w,z,zoomed)
        if key==last_region[0] or min(w,z)<30:return
        last_region[0]=key
        if zoomed:u.SetWindowRgn(h,None,True)
        else:
            reg=g.CreateRoundRectRgn(0,0,w+1,z+1,28,28)
            bottom=g.CreateRectRgn(0,22,w+1,z+1);g.CombineRgn(reg,reg,bottom,2);g.DeleteObject(bottom)
            if not u.SetWindowRgn(h,reg,True):g.DeleteObject(reg)
    def frame(event=None):
        if event is not None and event.widget!=root:return
        h=hwnd()
        if not h:return
        s=u.GetWindowLongW(h,-16)
        desired=s&~(0x00C00000|0x00040000) # sem título e sem borda; grip Tk mantém redimensionamento
        if s!=desired:
            u.SetWindowLongW(h,-16,desired)
            u.SetWindowPos(h,None,0,0,0,0,0x37)
        region()
    def toggle():
        h=hwnd()
        if h:u.ShowWindow(h,9 if u.IsZoomed(h) else 3)
    def minimise():
        h=hwnd()
        if h:u.ShowWindow(h,6)
    def close():
        # original WM_DELETE_WINDOW custom protocol (investigation stop/return) preserved.
        protocol=root.protocol('WM_DELETE_WINDOW')
        if protocol:root.tk.eval(protocol)
        else:root.destroy()
    def drag(e):
        h=hwnd()
        if h:u.ReleaseCapture();u.SendMessageW(h,0xA1,2,0)
        return 'break'
    bg = head.cget('background') if 'background' in head.keys() else ttk.Style().lookup('TFrame','background') or '#eeeeee'
    fg = '#f4f5fa' if sum(root.winfo_rgb(bg)) < 100000 else '#1f2732'
    ctrl = tk.Frame(head, bg=bg)
    if name:
        ctrl.pack(side='right',before=head.pack_slaves()[0],padx=(3,9))
    else:
        ctrl.place(relx=1,x=-9,y=8,anchor='ne')
    handle = tk.Label(ctrl,text='⠿',bg=bg,fg=fg,cursor='fleur',font=('Segoe UI Symbol',12))
    handle.pack(side='left',padx=3)
    for label,action in [('−',minimise),('□',toggle),('×',close)]:
        tk.Button(ctrl,text=label,command=action,takefocus=True,width=2,relief='flat',bd=0,
                  bg=bg,fg=fg,activebackground='#b33139' if label=='×' else '#506079',
                  activeforeground='white',font=('Segoe UI Symbol',12)).pack(side='left',padx=1)
    handle.bind('<ButtonPress-1>',drag)
    if name:
        head.bind('<ButtonPress-1>',drag,add='+')
        head.bind('<Double-Button-1>',lambda e:toggle(),add='+')
    root.bind('<Map>',frame,add='+');root.bind('<Configure>',region,add='+')
    root.after_idle(frame)
    # Native Tk sizegrip maintains resize without the Windows rim.
    grip=ttk.Sizegrip(root);grip.place(relx=1,rely=1,anchor='se',x=-2,y=-2)
    root._frame_controls=ctrl
    root._frame_grip=grip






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
    root=janela_desktop(tk.Tk());root.title("FOTON Studio — 0.10.0");root.geometry("1200x820");root.minsize(1000,650);root.configure(bg="#0A1428")
    from .tema import instalar
    instalar(root,"#22D3EE")
    pasta.mkdir(parents=True,exist_ok=True)
    png,ico=garantir(pasta/"identidade_visual")
    icon=tk.PhotoImage(file=str(png));root.iconphoto(True,icon)
    if os.name=="nt":root.iconbitmap(str(ico))
    rede=Grafo(pasta/"experiencias.sqlite")
    estado={"original":None,"saida":None,"alvo":None,"receita":[],"fotos":[],"origem":None}
    barra=ttk.Frame(root);barra.pack(fill="x",padx=14,pady=10)
    tk.Label(barra,text="FOTON Studio",font=("Segoe UI",18,"bold"),fg="#22D3EE",bg="#0A1428").pack(side="left",padx=12)
    status=tk.StringVar(value="Abra uma imagem para começar.")
    centro=ttk.Frame(root);centro.pack(fill="both",expand=True,padx=14)
    controles=ttk.Frame(centro,width=220);controles.pack(side="right",fill="y",padx=(12,0))
    painel=ttk.Frame(centro);painel.pack(side="left",fill="both",expand=True)
    painel.columnconfigure(0,weight=1,uniform="preview");painel.columnconfigure(1,weight=1,uniform="preview");painel.rowconfigure(1,weight=1)
    painel.grid_propagate(False)
    ttk.Label(painel,text="ORIGINAL").grid(row=0,column=0);ttk.Label(painel,text="PRÉVIA").grid(row=0,column=1)
    views=[ttk.Label(painel,anchor="center"),ttk.Label(painel,anchor="center")]
    for i,v in enumerate(views):v.grid(row=1,column=i,sticky="nsew",padx=5,pady=5)
    ttk.Label(root,textvariable=status,wraplength=1080).pack(fill="x",padx=14,pady=12)
    def mostrar():
        fotos=[]
        for v,im in zip(views,[estado["original"],estado["saida"]]):
            if im is not None:
                a=im.copy();a.thumbnail((max(32,(painel.winfo_width()-24)//2),max(32,painel.winfo_height()-46)));f=ImageTk.PhotoImage(a);v.configure(image=f);fotos.append(f)
        estado["fotos"]=fotos
    resize_job=None
    def redimensionar(_):
        nonlocal resize_job
        if resize_job is not None:root.after_cancel(resize_job)
        resize_job=root.after(80,mostrar)
    painel.bind("<Configure>",redimensionar)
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
                if dest.suffix.lower()!=".png":raise ValueError("Escolha um arquivo PNG.")
                import io
                buffer=io.BytesIO();estado["saida"].save(buffer,format="PNG")
                with dest.open("xb") as f:f.write(buffer.getvalue())
                try:
                    rede.registrar_uso(estado["original"],estado["saida"],estado["receita"])
                    status.set("PNG exportado; uso registrado sem inferir qualidade.")
                except Exception:
                    status.set("PNG exportado; registro de experiência indisponível.")
            except Exception as e:messagebox.showerror("Exportar",str(e))
    def reset():
        atualizar([])
        for v in sliders.values():v.set(1)
    def mesa_validacao(receita):
        w=tk.Toplevel(root);w.title("Validação fotográfica — receita congelada");w.geometry("1120x690");w.minsize(850,560)
        w.transient(root);w.grab_set()
        dados={"original":None,"alvo":None,"reproducao":None,"fotos":[]}
        ttk.Label(w,text="Compare original, referência e reprodução. A receita não será ajustada.",wraplength=810).pack(pady=12)
        faixa=ttk.Frame(w);faixa.pack(fill="both",expand=True,padx=12)
        for i in range(3):faixa.columnconfigure(i,weight=1)
        faixa.rowconfigure(1,weight=1)
        labels=[]
        for i,nome in enumerate(("ORIGINAL DE TESTE","REFERÊNCIA","REPRODUÇÃO")):
            ttk.Label(faixa,text=nome).grid(row=0,column=i,pady=5)
            view=ttk.Label(faixa,anchor="center");view.grid(row=1,column=i,sticky="nsew",padx=5);labels.append(view)
        info=tk.StringVar(value="Selecione um novo par alinhado, não usado para calibração.")
        ttk.Label(w,textvariable=info,wraplength=810).pack(fill="x",padx=12,pady=8)
        botoes=ttk.Frame(w);botoes.pack(fill="x",padx=12,pady=10)
        def mostrar():
            fotos=[]
            for label,key in zip(labels,("original","alvo","reproducao")):
                im=dados[key]
                if im is None:label.configure(image="",text="Não selecionada");continue
                thumb=im.copy();thumb.thumbnail((255,350));foto=ImageTk.PhotoImage(thumb)
                label.configure(image=foto,text="");fotos.append(foto)
            dados["fotos"]=fotos
        def escolher(chave):
            path=filedialog.askopenfilename(parent=w,title="Selecionar "+chave,filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff")])
            if not path:return
            try:
                im=abrir(path)
                if chave=="original":
                    saida=aplicar(im,receita);dados.update(original=im,reproducao=saida)
                else:dados["alvo"]=im
                mostrar()
                pronto=dados["original"] is not None and dados["alvo"] is not None
                registrar_btn.configure(state="normal" if pronto else "disabled")
                info.set("Confira as três imagens e registre a avaliação." if pronto else "Selecione o outro arquivo.")
            except Exception as exc:messagebox.showerror("Validação",str(exc),parent=w)
        def registrar_validacao():
            try:
                r=rede.validar(dados["original"],dados["alvo"],receita)
                info.set(f"Erro RGB: {r['erro_base']:.4f} → {r['erro_final']:.4f} | {r['amostras_separadas']} amostra(s) | {r['estado']}"+("" if r["nova"] else " | Amostra já registrada."))
                registrar_btn.configure(state="disabled")
            except Exception as exc:messagebox.showerror("Validação",str(exc),parent=w)
        ttk.Button(botoes,text="Abrir original de teste",command=lambda:escolher("original")).pack(side="left",padx=4)
        ttk.Button(botoes,text="Abrir referência",command=lambda:escolher("alvo")).pack(side="left",padx=4)
        registrar_btn=ttk.Button(botoes,text="Validar e registrar",command=registrar_validacao,state="disabled")
        registrar_btn.pack(side="left",padx=4)
        ttk.Button(botoes,text="Fechar",command=w.destroy).pack(side="right")
        mostrar();root.wait_window(w)
    def biblioteca():
        w=tk.Toplevel(root);w.title("Receitas aprendidas");w.geometry("900x520");w.minsize(720,400)
        w.transient(root);w.grab_set()
        box=tk.Listbox(w);box.pack(fill="both",expand=True,padx=12,pady=12)
        detalhe=tk.StringVar(value="Selecione uma receita. Validação local não garante generalização.")
        ttk.Label(w,textvariable=detalhe,wraplength=690).pack(fill="x",padx=12)
        receitas=[]
        def atualizar_lista():
            receitas[:]=rede.receitas();box.delete(0,"end")
            for i,r in enumerate(receitas):
                box.insert("end",f"{i+1}. {r['estado']} | calibração: {r['pares']} | validação: {r['amostras_separadas']}")
        def selecionada():
            if not box.curselection():raise ValueError("Selecione uma receita.")
            return receitas[box.curselection()[0]]
        def mostrar_receita(_=None):
            try:
                r=selecionada();detalhe.set(json.dumps(r["receita"],ensure_ascii=False)+f" | ganho calibração {r['ganho_medio']:.4f} | ganho validação {r['ganho_validacao']}")
            except ValueError:detalhe.set("Selecione uma receita.")
        def usar():
            try:
                if estado["original"] is None:raise ValueError("Abra uma imagem primeiro.")
                atualizar(selecionada()["receita"]);w.destroy()
            except Exception as exc:messagebox.showerror("Receita",str(exc),parent=w)
        def validar_receita():
            try:
                r=selecionada()
                w.grab_release()
                try:mesa_validacao(r["receita"])
                finally:
                    if w.winfo_exists():w.grab_set()
                atualizar_lista()
            except Exception as exc:messagebox.showerror("Receita",str(exc),parent=w)
        b=ttk.Frame(w);b.pack(fill="x",padx=12,pady=12)
        ttk.Button(b,text="Aplicar receita",command=usar).pack(side="left",padx=4)
        ttk.Button(b,text="Validar em novo par",command=validar_receita).pack(side="left",padx=4)
        ttk.Button(b,text="Atualizar",command=atualizar_lista).pack(side="left",padx=4)
        box.bind("<<ListboxSelect>>",mostrar_receita)
        atualizar_lista()
    for label,cmd in [("Abrir imagem",abrir_imagem),("Mimetizar efeito",mimetismo),("Biblioteca de receitas",biblioteca),("Exportar PNG",salvar)]:
        ttk.Button(barra,text=label,command=cmd).pack(side="left",padx=4)
    sliders={}
    for k,lo,hi in [("brilho",.5,1.8),("contraste",.5,1.8),("saturacao",0,2),("nitidez",0,2)]:
        ttk.Label(controles,text=k.capitalize()).pack(pady=(12,0));v=tk.DoubleVar(value=1);sliders[k]=v
        ttk.Scale(controles,from_=lo,to=hi,variable=v,orient="horizontal").pack(fill="x")
    ttk.Button(controles,text="Aplicar ajustes",command=manual,style="Accent.TButton").pack(fill="x",pady=12)
    ttk.Button(controles,text="Restaurar original",command=reset).pack(fill="x")
    def camadas():
        from .mesa_camadas import abrir_mesa
        abrir_mesa(root,estado["saida"] if estado["saida"] is not None else Image.new("RGBA",(1024,768)),rede)
    ttk.Button(controles,text="Mesa de camadas",command=camadas).pack(fill="x",pady=8)
    def fotografia():
        from .mesa_fotografia import abrir_mesa
        abrir_mesa(root,estado["saida"],rede)
    ttk.Button(controles,text="Laboratório fotográfico",command=fotografia).pack(fill="x",pady=6)
    def engenharia_optica():
        from .mesa_visao import abrir_mesa
        abrir_mesa(root,estado["saida"],rede)
    ttk.Button(controles,text="Engenharia óptica",command=engenharia_optica).pack(fill="x",pady=6)
    def ajustes():
        from .mesa_ajustes import abrir_mesa
        abrir_mesa(root,estado["saida"])
    ttk.Button(controles,text="Editor não destrutivo",command=ajustes).pack(fill="x",pady=6)
    root.mainloop()
if __name__=="__main__":main()
