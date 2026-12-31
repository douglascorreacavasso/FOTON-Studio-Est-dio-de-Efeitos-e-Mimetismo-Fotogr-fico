import argparse
import json
import os
from pathlib import Path
from PIL import Image, ImageTk
from .effects import abrir, aplicar, calibrar
from .graph import Grafo

def _integrar_janela(root, barra, titulo, tk, ttk):
    """Moldura própria do FOTON Windows; mantém o gerenciador de janela nativo."""
    if os.name != "nt":
        return
    import ctypes
    class RECT(ctypes.Structure):
        _fields_=[("left",ctypes.c_long),("top",ctypes.c_long),("right",ctypes.c_long),("bottom",ctypes.c_long)]
    class w:
        HWND=HANDLE=ctypes.c_void_p
        UINT=ctypes.c_uint
        DWORD=ctypes.c_ulong
        BOOL=ctypes.c_int
        WPARAM=ctypes.c_size_t
        LPARAM=ctypes.c_ssize_t
    w.RECT=RECT
    u=ctypes.WinDLL("user32",use_last_error=True);g=ctypes.WinDLL("gdi32",use_last_error=True)
    u.GetAncestor.argtypes=[w.HWND,w.UINT];u.GetAncestor.restype=w.HWND
    u.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
    u.GetWindowLongW.argtypes=[w.HWND,ctypes.c_int];u.GetWindowLongW.restype=ctypes.c_long
    u.SetWindowLongW.argtypes=[w.HWND,ctypes.c_int,ctypes.c_long];u.SetWindowLongW.restype=ctypes.c_long
    u.SetWindowPos.argtypes=[w.HWND,w.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,w.UINT];u.SetWindowPos.restype=w.BOOL
    u.GetWindowRect.argtypes=[w.HWND,ctypes.POINTER(w.RECT)];u.GetWindowRect.restype=w.BOOL
    u.SetWindowRgn.argtypes=[w.HWND,w.HANDLE,w.BOOL];u.SetWindowRgn.restype=ctypes.c_int
    u.SendMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    g.CreateRoundRectRgn.argtypes=[ctypes.c_int]*6;g.CreateRoundRectRgn.restype=w.HANDLE
    g.DeleteObject.argtypes=[w.HANDLE]
    root.update_idletasks()
    hwnd=u.GetAncestor(w.HWND(root.winfo_id()),2)
    pid=w.DWORD()
    if not hwnd or not u.GetWindowThreadProcessId(hwnd,ctypes.byref(pid)) or pid.value!=os.getpid():
        return
    # Remove caption only; retain native taskbar, minimize and maximize; own grip replaces resize frame.
    style=u.GetWindowLongW(hwnd,-16)
    u.SetWindowLongW(hwnd,-16,style & ~0x00c40000)
    u.SetWindowPos(hwnd,None,0,0,0,0,0x0027)
    if u.GetWindowLongW(hwnd,-16)&0x00c00000:
        return
    last=[None]
    def forma(event=None):
        if event is not None and event.widget is not root:return
        if root.state()=="iconic":return
        rc=w.RECT()
        if not u.GetWindowRect(hwnd,ctypes.byref(rc)):return
        key=(rc.right-rc.left,rc.bottom-rc.top,root.state())
        if key==last[0]:return
        last[0]=key
        if key[2]=="zoomed":
            u.SetWindowRgn(hwnd,None,True);return
        if min(key[:2])<32:return
        region=g.CreateRoundRectRgn(0,0,key[0]+1,key[1]+1,28,28)
        if region and not u.SetWindowRgn(hwnd,region,True):g.DeleteObject(region)
    def maximizar():
        root.state("normal" if root.state()=="zoomed" else "zoomed")
        root.after_idle(forma)
    def arrastar(event):
        u.ReleaseCapture()
        u.SendMessageW(hwnd,0x00A1,2,0)
    titulo.configure(cursor="fleur")
    titulo.bind("<ButtonPress-1>",arrastar,add="+")
    # Labels remain part of the existing toolbar; no extra title row.
    for name,text,cmd in (("Fechar","×",root.destroy),("Maximizar","□",maximizar),("Minimizar","−",root.iconify)):
        b=ttk.Button(barra,text=text,width=3,command=cmd,takefocus=True)
        b.pack(side="right",padx=2)
    grip=tk.Label(root,text="◢",fg="#22D3EE",bg="#0A1428",cursor="size_nw_se",font=("Segoe UI",10))
    grip.place(relx=1,rely=1,anchor="se")
    resize_start=[None]
    def iniciar_resize(event):
        if root.state()!="zoomed":resize_start[0]=(event.x_root,event.y_root,root.winfo_width(),root.winfo_height())
    def mover_resize(event):
        if resize_start[0] is None:return
        x,y,ww,hh=resize_start[0];mw,mh=root.minsize()
        root.geometry(f"{max(mw,ww+event.x_root-x)}x{max(mh,hh+event.y_root-y)}")
    def terminar_resize(event):resize_start[0]=None
    grip.bind("<ButtonPress-1>",iniciar_resize)
    grip.bind("<B1-Motion>",mover_resize)
    grip.bind("<ButtonRelease-1>",terminar_resize)
    root.bind("<Configure>",forma,add="+")
    root.bind("<Map>",forma,add="+")
    forma()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--autoteste",action="store_true")
    p.add_argument("--direcao-visual",nargs=2,metavar=("IMAGEM","PERFIL"))
    p.add_argument("--cain-variacoes",nargs="+",metavar="ORIGINAL [ALVO]")
    p.add_argument("--calibrar",nargs=2,metavar=("ORIGINAL","ALVO"))
    p.add_argument("--validar",nargs=3,metavar=("ORIGINAL","ALVO","RECEITA_JSON"))
    p.add_argument("--aplicar",nargs=3,metavar=("ORIGINAL","RECEITA_JSON","SAIDA_PNG"))
    p.add_argument("--exportar-experiencias",type=Path)
    args=p.parse_args()
    if args.direcao_visual:
        if any((args.autoteste,args.cain_variacoes,args.calibrar,args.aplicar,args.exportar_experiencias,args.validar)):p.error("Escolha uma operação por chamada.")
        from .visual_palette import analyze
        print(json.dumps(analyze(abrir(args.direcao_visual[0]),args.direcao_visual[1]),ensure_ascii=False));return
    if args.autoteste:
        a=Image.new("RGBA",(24,24),(80,100,120,255));b=aplicar(a,[{"op":"brilho","valor":1.5}])
        r=calibrar(a,b);assert r["melhorou"];print(json.dumps(r));return
    pasta=Path(os.environ.get("FOTON_DADOS") or Path(os.environ.get("LOCALAPPDATA",str(Path.home()/".local/share")))/"FotonStudio")
    if args.cain_variacoes:
        if len(args.cain_variacoes) not in (1,2) or any((args.calibrar,args.aplicar,args.exportar_experiencias,args.validar)):p.error("CAIN: original e referência alinhada opcional, uma operação.")
        from .creative import propose,Memory
        a=abrir(args.cain_variacoes[0]);t=abrir(args.cain_variacoes[1]) if len(args.cain_variacoes)==2 else None
        print(json.dumps(propose(a,t,Memory(pasta/"cain-r19-feedback.sqlite")),ensure_ascii=False));return
    if args.calibrar or args.aplicar or args.exportar_experiencias or args.validar:
        if sum(bool(x) for x in (args.calibrar,args.aplicar,args.exportar_experiencias,args.validar))!=1:
            p.error("Escolha uma operação por chamada.")
        rede=Grafo(pasta/"experiencias.sqlite")
        if args.exportar_experiencias:
            rede.exportar(args.exportar_experiencias);return
        if args.calibrar:
            a,b=(abrir(x) for x in args.calibrar)
            from .creative import calibrar_com_cain; r=calibrar_com_cain(a,b);exp=rede.registrar(a,b,r["receita"])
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
    root=tk.Tk();root.title("FOTON Studio — 0.10.0");root.geometry("1200x820");root.minsize(1000,650);root.configure(bg="#0A1428")
    from .tema import instalar
    instalar(root,"#22D3EE")
    from .botoes_n10 import CamadaN10
    botoes_n10=CamadaN10(root)
    pasta.mkdir(parents=True,exist_ok=True)
    png,ico=garantir(pasta/"identidade_visual")
    icon=tk.PhotoImage(file=str(png));root.iconphoto(True,icon)
    if os.name=="nt":root.iconbitmap(str(ico))
    rede=Grafo(pasta/"experiencias.sqlite")
    estado={"original":None,"saida":None,"alvo":None,"receita":[],"fotos":[],"origem":None}
    barra=ttk.Frame(root);barra.pack(fill="x",padx=14,pady=10)
    titulo=tk.Label(barra,text="FOTON Studio",font=("Segoe UI",18,"bold"),fg="#22D3EE",bg="#0A1428")
    titulo.pack(side="left",padx=12)
    status=tk.StringVar(value="Abra uma imagem para começar.")
    centro=ttk.Frame(root);centro.pack(fill="both",expand=True,padx=14)
    controles=ttk.Frame(centro,width=220);controles.pack(side="right",fill="y",padx=(12,0))
    painel=ttk.Frame(centro);painel.pack(side="left",fill="both",expand=True)
    painel.columnconfigure(0,weight=1,uniform="preview");painel.columnconfigure(1,weight=1,uniform="preview");painel.rowconfigure(1,weight=1)
    painel.grid_propagate(False)
    ttk.Label(painel,text="ORIGINAL").grid(row=0,column=0);ttk.Label(painel,text="PRÉVIA").grid(row=0,column=1)
    views=[ttk.Label(painel,anchor="center"),ttk.Label(painel,anchor="center")]
    for i,v in enumerate(views):v.grid(row=1,column=i,sticky="nsew",padx=5,pady=5)
    barra_status=ttk.Frame(root);barra_status.pack(side="bottom",fill="x",padx=14,pady=8,before=centro)
    barra_status.columnconfigure(0,weight=1)
    ttk.Label(barra_status,textvariable=status,wraplength=810).grid(row=0,column=0,sticky="ew",padx=(0,8))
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
        try:
            receita=[{"op":("cinema_neon" if k=="cinema" and perfil_cinema.get()=="NEON forte" else k),"valor":v.get()} for k,v in sliders.items()]
            if geometria_ativa.get():receita.append({"op":"geometria","valor":1.0})
            if nucleo_ativo.get():receita.append({"op":"nucleo_luminoso","valor":1.0})
            atualizar(receita)
            if nucleo_ativo.get() and estado["original"] is not None:status.set("Núcleo luminoso seletivo: só barras comprovadas por perfil. Compare antes de exportar.")
            elif geometria_ativa.get() and estado["original"] is not None:status.set("Retificação geométrica seletiva em prévia: linhas/cantos evidenciados; sem recriar textura. Compare antes de exportar.")
        except Exception as e:messagebox.showerror("Efeito",str(e))
    def mimetismo():
        if estado["original"] is None:return messagebox.showinfo("FOTON","Abra a imagem original.")
        path=filedialog.askopenfilename(title="Referência alinhada, mesma imagem com efeito",filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp")])
        if not path:return
        try:
            from .creative import calibrar_com_cain; alvo=abrir(path);r=calibrar_com_cain(estado["original"],alvo)
            estado["alvo"]=alvo;atualizar(r["receita"])
            exp=rede.registrar(estado["original"],alvo,r["receita"])
            status.set(f"Erro RGB: {r['erro_base']:.4f} → {r['erro_final']:.4f}. {r['candidatos']} candidatos; {r.get('origem','calibrador conhecido')}; {exp['estado']}. Evidência local, sem garantia de generalização.")
        except Exception as e:messagebox.showerror("Mimetismo",str(e))
    def cain_creative():
        if estado["original"] is None:return messagebox.showinfo("FOTON","Abra a imagem original.")
        from .creative import propose,Memory
        from .graph import hash_image
        choice=messagebox.askyesnocancel("CAIN R24","Usar uma referência alinhada para avaliar as variações?\nSim: comparar com alvo. Não: variações estéticas locais, sem alegar melhor qualidade.")
        if choice is None:return
        target=None
        if choice:
            f=filedialog.askopenfilename(title="Referência alinhada (opcional)",filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp")])
            if not f:return
            try:target=abrir(f)
            except Exception as exc:return messagebox.showerror("CAIN R24",str(exc))
        original=estado["original"];memory=Memory(pasta/"cain-r19-feedback.sqlite")
        try:batch=propose(original,target,memory)
        except Exception as exc:return messagebox.showerror("CAIN R24",str(exc))
        if not batch["proposals"]:return messagebox.showinfo("CAIN R24","Abstenção: nenhuma candidata nova e segura. Original e prévia preservados.")
        w=tk.Toplevel(root);w.title("FOTON • CAIN R24 / Variações locais");w.geometry("1150x720");w.minsize(900,560);w.transient(root);w.grab_set()
        ttk.Label(w,text="CAIN R24 • Varie a estrutura da receita, não a identidade da imagem",style="Section.TLabel").pack(anchor="w",padx=14,pady=(12,5))
        info=tk.StringVar(value=f"Busca {batch.get("planning_engine","R19")}: baseline {batch['baseline']['evaluation_count']} / CAIN {batch['creative_evaluation_count']} candidatos. Gate finito verificável; nenhuma aplicação automática.")
        ttk.Label(w,textvariable=info,wraplength=1080).pack(anchor="w",padx=14,pady=(2,10))
        panel=ttk.Frame(w);panel.pack(fill="both",expand=True,padx=12);photos=[]
        for i,row in enumerate(batch["proposals"]):
            panel.columnconfigure(i,weight=1,uniform="cain");card=ttk.Frame(panel,padding=8);card.grid(row=0,column=i,sticky="nsew",padx=5)
            ttk.Label(card,text=f"Proposta {i+1} • {row['family']}",style="Section.TLabel").pack(anchor="w")
            image=aplicar(original,row["recipe"]);assert hash_image(image)==row["output_sha"];image.thumbnail((335,400));photo=ImageTk.PhotoImage(image,master=w);photos.append(photo);ttk.Label(card,image=photo,anchor="center").pack(fill="both",expand=True,pady=6)
            ttk.Label(card,text=" → ".join(x["op"] for x in row["recipe"]),wraplength=300).pack(anchor="w")
            ttk.Label(card,text=f"Diferença visual {row['source_delta']:.3f} | gate 3/3 | {row['gate']['preference']}",wraplength=300).pack(anchor="w",pady=4)
            if target is not None:ttk.Label(card,text=f"Erro RGB no alvo: {row['full_target_error']:.4f}").pack(anchor="w")
            buttons=ttk.Frame(card);buttons.pack(fill="x",pady=5)
            def decide(accepted,r=row,button_group=buttons):
                try:
                    if estado["original"] is None or hash_image(estado["original"])!=batch["original_sha"]:raise ValueError("Original mudou; abra novo lote.")
                    memory.record(original,target,batch,r["candidate"],accepted)
                    if accepted:
                        atualizar(r["recipe"]);status.set("Prévia CAIN aplicada após escolha explícita; original intacto. Exportação separada.");w.destroy()
                    else:
                        for btn in button_group.winfo_children():btn.configure(state="disabled")
                        info.set("Rejeição explícita registrada somente neste projeto; outras propostas continuam disponíveis.")
                except Exception as exc:messagebox.showerror("CAIN R24",str(exc),parent=w)
            ttk.Button(buttons,text="Usar prévia",style="Accent.TButton",command=lambda f=decide:f(True)).pack(side="left",padx=3)
            ttk.Button(buttons,text="Rejeitar",command=lambda f=decide:f(False)).pack(side="left",padx=3)
        ttk.Button(w,text="Fechar sem aplicar",command=w.destroy).pack(anchor="e",padx=14,pady=12)
        w._cain_photos=photos;root.wait_window(w)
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
        for k,v in sliders.items():v.set(0 if k in ("detalhe","cinema") else 1)
        perfil_cinema.set("Suave")
        geometria_ativa.set(False)
        nucleo_ativo.set(False)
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
    def mesa_wiener():
        from .mesa_wiener import abrir_mesa
        abrir_mesa(root,estado["original"],estado["origem"])
    ttk.Button(barra_status,text="Wiener calibrado",command=mesa_wiener).grid(row=0,column=1,sticky="e")
    def abrir_semantico():
        from .laboratorio_semantico import abrir_laboratorio_semantico
        abrir_laboratorio_semantico(root,estado["saida"],estado["origem"])
    ttk.Button(barra_status,text="Laboratório semântico",command=abrir_semantico).grid(row=0,column=2,sticky="e",padx=(4,0))
    modo_n10=tk.BooleanVar(value=False)
    escolha_n10=ttk.Checkbutton(barra_status,text="Botões N10",variable=modo_n10,command=lambda:modo_n10.set(botoes_n10.ativar(modo_n10.get())))
    escolha_n10.grid(row=0,column=3,sticky="e",padx=(8,0))
    if not botoes_n10.available:
        escolha_n10.state(["disabled"])
    for label,cmd in [("Abrir imagem",abrir_imagem),("Mimetizar efeito",mimetismo),("CAIN R24 • Variações",cain_creative),("Biblioteca de receitas",biblioteca),("Exportar PNG",salvar)]:
        botao=ttk.Button(barra,text=label,command=cmd,style="Accent.TButton" if label.startswith("CAIN") else "TButton")
        botoes_n10.registrar(botao,"vidro" if label.startswith("CAIN") or label=="Exportar PNG" else "metal").pack(side="left",padx=4)
    sliders={}
    for k,lo,hi in [("brilho",.5,1.8),("contraste",.5,1.8),("saturacao",0,2),("nitidez",0,2),("detalhe",0,1.5),("cinema",0,1)]:
        ttk.Label(controles,text=("Detalhes existentes (sem ampliação)" if k=="detalhe" else "Cinema float32 (estética)" if k=="cinema" else k.capitalize())).pack(pady=(12,0));v=tk.DoubleVar(value=0 if k in ("detalhe","cinema") else 1);sliders[k]=v
        ttk.Scale(controles,from_=lo,to=hi,variable=v,orient="horizontal").pack(fill="x")
    perfil_cinema=tk.StringVar(value="Suave")
    ttk.Combobox(controles,textvariable=perfil_cinema,values=("Suave","NEON forte"),state="readonly").pack(fill="x",pady=(3,0))
    geometria_ativa=tk.BooleanVar(value=False)
    ttk.Checkbutton(controles,text="Retificar linhas e cantos (prévia)",variable=geometria_ativa).pack(fill="x",pady=(3,0))
    nucleo_ativo=tk.BooleanVar(value=False)
    ttk.Checkbutton(controles,text="Núcleo luminoso (barras comprovadas)",variable=nucleo_ativo).pack(fill="x",pady=(3,0))
    def diagnostico_nucleo():
        if estado["saida"] is None:return messagebox.showinfo("Núcleo luminoso","Abra uma imagem.")
        try:
            import numpy as np
            from .nucleo_luminoso import process
            im=estado["saida"]
            if im.getchannel("A").getextrema()!=(255,255):return messagebox.showinfo("Núcleo luminoso","Diagnóstico requer imagem opaca.")
            _,mask,regioes=process(np.asarray(im.convert("RGB")))
            messagebox.showinfo("Núcleo luminoso (somente leitura)",f"{len(regioes)} barras com evidência; {int(mask.sum())} pixels candidatos.\nPrévias e arquivos não alterados. Não é recuperação óptica.")
        except Exception as e:messagebox.showerror("Núcleo luminoso",str(e))
    ttk.Button(controles,text="Diagnóstico de barras (sem alterar)",command=diagnostico_nucleo).pack(fill="x",pady=(3,0))
    botoes_n10.registrar(ttk.Button(controles,text="Aplicar ajustes",command=manual,style="Accent.TButton"),"vidro").pack(fill="x",pady=12)
    botoes_n10.registrar(ttk.Button(controles,text="Restaurar original",command=reset)).pack(fill="x")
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
    def direcao_visual():
        image=estado["saida"] if estado["saida"] is not None else estado["original"]
        if image is None:return messagebox.showinfo("FOTON","Abra uma imagem.")
        from .visual_palette import analyze,PROFILES
        w=tk.Toplevel(root);w.title("MOTRIZ · Paleta da prévia");w.geometry("760x580")
        profile=tk.StringVar(value="livre")
        ttk.Label(w,text="Perfil de referência (nenhuma alteração na imagem)").pack(anchor="w",padx=12,pady=8)
        ttk.Combobox(w,textvariable=profile,values=PROFILES,state="readonly").pack(anchor="w",padx=12)
        body=ttk.Frame(w);body.pack(fill="both",expand=True,padx=12,pady=8)
        def refresh(*_):
            for child in body.winfo_children():child.destroy()
            try:r=analyze(image,profile.get())
            except (ValueError,RuntimeError) as ex:
                ttk.Label(body,text=str(ex),wraplength=700).pack();return
            def swatches(cores):
                row=ttk.Frame(body);row.pack(fill="x",pady=3)
                for cor in cores:
                    cell=ttk.Frame(row);cell.pack(side="left",padx=3)
                    tk.Label(cell,bg=cor,width=7,height=2).pack()
                    ttk.Label(cell,text=cor).pack()
            ttk.Label(body,text="Paleta observada · "+str(r["amostra_opaca"])+" pixels opacos").pack(anchor="w")
            swatches([x["cor"] for x in r["paleta"]])
            current=next((x for x in r["direcao"]["ranking"] if x["id"]=="amostra_da_imagem"),None)
            ttk.Label(body,text="Aderência do original: "+(str(round(current["score"],3)) if current else "não avaliada")).pack(anchor="w")
            for v in r["direcao"]["ranking"][:3]:
                colors=next((x["cores"] for x in r["harmonia"]["variantes"] if x["modo"]==v["id"]),None)
                if colors:
                    ttk.Label(body,text=v["id"]+" · "+str(round(v["score"],3))).pack(anchor="w")
                    swatches(colors)
            ttk.Label(body,text=r["premissa"],wraplength=690).pack(anchor="w",pady=10)
        ttk.Button(w,text="Analisar",command=refresh).pack(anchor="e",padx=12)
        refresh()
    ttk.Button(controles,text="MOTRIZ · Paleta da prévia",command=direcao_visual).pack(fill="x",pady=6)
    def ajustes():
        from .mesa_ajustes import abrir_mesa
        abrir_mesa(root,estado["saida"],botoes_n10=botoes_n10)
    botoes_n10.registrar(ttk.Button(controles,text="Editor não destrutivo",command=ajustes)).pack(fill="x",pady=6)
    def diagnostico_4k():
        if estado["saida"] is None:return messagebox.showinfo("Diagnóstico 4K","Abra uma imagem antes.")
        try:
            import numpy as np,cv2
            from .diagnostico_4k import diagnosticar
            im=estado["saida"]
            # Não converter áreas transparentes sem fundo definido, para não interpretar pixels invisíveis.
            if im.getchannel("A").getextrema()!=(255,255):return messagebox.showinfo("Diagnóstico 4K","Use uma imagem opaca; áreas transparentes não são evidência de detalhe.")
            q=diagnosticar(cv2.cvtColor(np.asarray(im.convert("RGB")),cv2.COLOR_RGB2BGR))
            titulo=f"{q['dimensoes'][0]} × {q['dimensoes'][1]} px"
            linhas=[f"{round(z['fracao']*100)}% → {z['temporario'][0]} × {z['temporario'][1]} → original: PSNR {z['psnr']:.1f} dB; MAE {z['mae']:.2f}" for z in q["comparacoes"]]
            rec=(f"Ensaio recomendado a {round(q['fracao_ensaio']*100)}% temporariamente." if q["fracao_ensaio"] else "Não há redução recomendada pelo teste.")
            do=[]
            if min(im.size)>=24:
                from .diagnostico_estrutural import diagnosticar as analisar_estrutura
                estrutural=analisar_estrutura(cv2.cvtColor(np.asarray(im.convert("RGB")),cv2.COLOR_RGB2BGR))
                do=["Regiões estruturais: "+str(len(estrutural["regioes"])),", ".join(f"{k}: {v}" for k,v in estrutural["classes_contagem"].items()),"Classificação heurística: não comprova origem óptica; nenhuma correção automática."]
            messagebox.showinfo("Diagnóstico 4K (somente leitura)","\n".join([titulo,*linhas,rec,*do,q["nota"],"Original e prévia intactos."]))
        except Exception as e:messagebox.showerror("Diagnóstico 4K",str(e))
    ttk.Button(controles,text="Diagnóstico 4K (sem alterar)",command=diagnostico_4k).pack(fill="x",pady=6)
    def ensaios_externos():
        if estado["saida"] is None:return messagebox.showinfo("Ensaios MOTRIZ","Abra uma imagem antes.")
        from .ensaios_motriz import ensaiar
        import queue,threading,numpy as np
        conf=pasta/"motriz-modelos-config.json"
        if not conf.is_file():return messagebox.showinfo("Ensaios MOTRIZ","Runtime local ainda não configurado. Nenhum modelo será baixado automaticamente.")
        if estado["saida"].getchannel("A").getextrema()!=(255,255):return messagebox.showinfo("Ensaios MOTRIZ","Use uma prévia opaca para não tratar pixels transparentes como evidência.")
        # Snapshot only for this read-only experiment; it is never written back into estado.
        img=np.asarray(estado["saida"].convert("RGB")).copy()
        w=tk.Toplevel(root);w.title("Ensaios locais MOTRIZ · sem alterar a imagem");w.geometry("960x580");w.transient(root);w.grab_set()
        modo=tk.StringVar(value="HAT-L PSNR (recorte redundante)")
        ttk.Combobox(w,textvariable=modo,values=("HAT-L PSNR (recorte redundante)","Depth Anything Small (mapa relativo)"),state="readonly").pack(fill="x",padx=12,pady=8)
        nota=tk.StringVar(value="CPU local. Não modifica a prévia; HAT-L só em recorte central quando AREA 25% é justificável; Depth não mede distâncias.")
        ttk.Label(w,textvariable=nota,wraplength=860).pack(padx=12,pady=8)
        quadro=ttk.Frame(w);quadro.pack(fill="both",expand=True,padx=12);quadro.columnconfigure((0,1),weight=1);quadro.rowconfigure(1,weight=1)
        ttk.Label(quadro,text="REFERÊNCIA DO ENSAIO").grid(row=0,column=0);ttk.Label(quadro,text="RESULTADO ESTIMADO").grid(row=0,column=1)
        vistas=[ttk.Label(quadro,anchor="center") for _ in range(2)]
        for i,l in enumerate(vistas):l.grid(row=1,column=i,sticky="nsew",padx=5,pady=6)
        busy=[False];fotos_local=[];q=queue.Queue()
        def fechar():
            if busy[0]:nota.set("Aguarde a execução local em andamento (limite 150 segundos).")
            else:w.destroy()
        w.protocol("WM_DELETE_WINDOW",fechar)
        def receber():
            if not w.winfo_exists():return
            try:tipo,payload=q.get_nowait()
            except queue.Empty:w.after(150,receber);return
            busy[0]=False;bot.configure(state="normal")
            if tipo=="erro":nota.set(str(payload));return
            a,b,meta=payload;fotos_local.clear()
            for label,arr in zip(vistas,(a,b)):
                pic=Image.fromarray(arr);pic.thumbnail((420,400));photo=ImageTk.PhotoImage(pic);label.configure(image=photo);fotos_local.append(photo)
            nota.set(meta["modo"]+" · Sem alteração do original/prévia. "+("Mapa relativo; arte abstrata pode ser imprecisa." if "metrica" in meta else "Sem recuperação óptica comprovada; PSNR vs prévia atual %.1f dB."%meta["psnr_vs_referencia_atual"]))
        def executar_ensaio():
            if busy[0]:return
            busy[0]=True;bot.configure(state="disabled");nota.set("Executando motor local em CPU… (não altera suas imagens)");escolhido="hatl" if modo.get().startswith("HAT-L") else "depth"
            def worker():
                try:q.put(("ok",ensaiar(img,escolhido,conf)))
                except Exception as e:q.put(("erro",str(e)))
            threading.Thread(target=worker,daemon=True).start();w.after(150,receber)
        bot=ttk.Button(w,text="Executar ensaio local (CPU)",command=executar_ensaio);bot.pack(fill="x",padx=12,pady=6)
        ttk.Button(w,text="Fechar",command=fechar).pack(pady=6)
    ttk.Button(controles,text="Ensaios MOTRIZ (HAT-L / Depth)",command=ensaios_externos).pack(fill="x",pady=6)


    _integrar_janela(root,barra,titulo,tk,ttk)
    root.mainloop()
if __name__=="__main__":main()
