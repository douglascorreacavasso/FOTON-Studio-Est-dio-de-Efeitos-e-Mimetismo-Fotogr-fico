# Janela do Windows • infraestrutura Codex, 27/12/2026
"""Moldura Windows para a janela principal. Mantém cliente, eventos e menu do sistema."""
def janela_desktop(app):
    import sys
    if sys.platform != "win32":
        return app
    if hasattr(app, "winfo_id"):
        def attach():
            import ctypes as c
            root = c.windll.user32.GetAncestor(app.winfo_id(), 2)
            if root:
                _moldura_windows(root, app)
        app.bind("<Map>", lambda e: attach() if e.widget is app else None, add="+")
        app.after(60, attach)
    elif hasattr(app.events, "before_show"):
        def attach():
            if hasattr(app.native, "Handle"):
                _moldura_windows(int(app.native.Handle.ToInt64()), app)
        app.events.before_show += attach
    return app


def _moldura_windows(hwnd, owner):
    import ctypes as c
    from ctypes import wintypes as w
    import logging
    if getattr(owner, "_desktop_frame_hwnd", None) == hwnd:
        return
    u, g, cc = (c.WinDLL(x) for x in ("user32", "gdi32", "comctl32"))
    ptr, num, uint, rect = c.c_void_p, c.c_ssize_t, c.c_size_t, w.RECT
    callback = c.WINFUNCTYPE(num, ptr, w.UINT, uint, num, uint, uint)
    def api(lib, name, out, *types):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = out, types
        return fn
    forward = api(cc, "DefSubclassProc", num, ptr, w.UINT, uint, num)
    install = api(cc, "SetWindowSubclass", w.BOOL, ptr, callback, uint, uint)
    remove = api(cc, "RemoveWindowSubclass", w.BOOL, ptr, callback, uint)
    region = api(u, "SetWindowRgn", c.c_int, ptr, ptr, w.BOOL)
    rounded = api(g, "CreateRoundRectRgn", ptr, *([c.c_int] * 6))
    box = api(g, "CreateRectRgn", ptr, *([c.c_int] * 4))
    union = api(g, "CombineRgn", c.c_int, ptr, ptr, ptr, c.c_int)
    delete = api(g, "DeleteObject", w.BOOL, ptr)
    zoom = api(u, "IsZoomed", w.BOOL, ptr)
    iconic = api(u, "IsIconic", w.BOOL, ptr)
    bounds = api(u, "GetWindowRect", w.BOOL, ptr, c.POINTER(rect))
    dc_for = api(u, "GetWindowDC", ptr, ptr)
    release = api(u, "ReleaseDC", c.c_int, ptr, ptr)
    paint = api(u, "FillRect", c.c_int, ptr, c.POINTER(rect), ptr)
    brush = api(g, "CreateSolidBrush", ptr, w.DWORD)
    font = api(g, "GetStockObject", ptr, c.c_int)
    select = api(g, "SelectObject", ptr, ptr, ptr)
    text = api(u, "DrawTextW", c.c_int, ptr, w.LPCWSTR, c.c_int, c.POINTER(rect), w.UINT)
    color = api(g, "SetTextColor", w.DWORD, ptr, w.DWORD)
    mode = api(g, "SetBkMode", c.c_int, ptr, c.c_int)
    title = api(u, "GetWindowTextW", c.c_int, ptr, w.LPWSTR, c.c_int)
    post = api(u, "PostMessageW", w.BOOL, ptr, w.UINT, uint, num)
    style = api(u, "GetWindowLongW", w.LONG, ptr, c.c_int)
    position = api(u, "SetWindowPos", w.BOOL, ptr, ptr, *([c.c_int] * 5))
    dpi = api(u, "GetDpiForWindow", w.UINT, ptr) if hasattr(u, "GetDpiForWindow") else lambda h: 96
    adjust = api(u, "AdjustWindowRectExForDpi", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD, w.UINT) if hasattr(u, "AdjustWindowRectExForDpi") else None
    classic = api(u, "AdjustWindowRectEx", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD)
    last = None

    def frame(h, msg, wp, lp, ident, data):
        nonlocal last
        try:
            if msg == 0x82:  # WM_NCDESTROY
                remove(h, proc, ident)
            elif msg in (0x83, 5, 0x85, 0x86, 0x84, 0xa1, 0xae, 0xaf):
                flags = style(h, -16)
                if flags & 0xc00000 != 0xc00000 or iconic(h) or u.GetMenu(w.HWND(h)):
                    return forward(h, msg, wp, lp)
                scale = (dpi(h) or 96) / 96
                full = bool(zoom(h))
                edge = round((8 if full else 3) * scale)
                bar, button, radius = round(27*scale), round(42*scale), round(14*scale)
                # Preserve native client margins. WinForms uses these to recover RestoreBounds.
                if not full:
                    margins = rect()
                    args = (c.byref(margins), flags, False, style(h, -20))
                    valid = adjust(*args, dpi(h) or 96) if adjust else classic(*args)
                    if valid and margins.right > 0 and -margins.top > margins.right:
                        edge = margins.right
                        bar = -margins.top - edge
                if msg == 0x83 and lp:  # WM_NCCALCSIZE
                    r = c.cast(lp, c.POINTER(rect)).contents
                    r.left += edge
                    r.right -= edge
                    r.top += edge + bar
                    r.bottom -= edge
                    return 0
                r = rect()
                bounds(h, c.byref(r))
                width, height = r.right-r.left, r.bottom-r.top
                if msg == 5 and width > 60 and height > 60:
                    key = (width, height, full, radius)
                    if last != key:
                        last = key
                        if full:
                            region(h, None, True)
                        else:
                            top = rounded(0, 0, width+1, height+1, radius*2, radius*2)
                            bottom = box(0, radius, width, height)
                            if top and bottom and union(top, top, bottom, 2) and region(h, top, True):
                                top = None  # Windows owns the region after success.
                            if top:
                                delete(top)
                            if bottom:
                                delete(bottom)
                elif msg in (0x85, 0x86, 0xae, 0xaf):
                    dc = dc_for(h)
                    if dc:
                        bg = brush(0x261a10)
                        old = select(dc, font(17))
                        try:
                            for band in ((0,0,width,edge+bar),(0,edge+bar,edge,height),
                                         (width-edge,edge+bar,width,height),(edge,height-edge,width-edge,height)):
                                paint(dc, c.byref(rect(*band)), bg)
                            mode(dc, 1)
                            color(dc, 0xefe5da)
                            caption = c.create_unicode_buffer(300)
                            title(h, caption, len(caption))
                            right = width-edge
                            text(dc, caption.value, -1, c.byref(rect(radius,edge,right-3*button,edge+bar)), 0x8824)
                            for i, label in enumerate(("×", "❐" if full else "□", "–")):
                                x = right-(i+1)*button
                                text(dc, label, -1, c.byref(rect(x,edge,x+button,edge+bar)), 0x25)
                        finally:
                            select(dc, old)
                            delete(bg)
                            release(h, dc)
                    return 1 if msg == 0x86 else 0
                elif msg == 0x84:  # WM_NCHITTEST
                    x, y = c.c_short(lp).value-r.left, c.c_short(lp >> 16).value-r.top
                    if not full and flags & 0x40000:
                        side = -1 if x < edge else 1 if x >= width-edge else 0
                        if y < edge:
                            return 13 if side < 0 else 14 if side > 0 else 12
                        if y >= height-edge:
                            return 16 if side < 0 else 17 if side > 0 else 15
                        if side:
                            return 10 if side < 0 else 11
                    if y < edge + bar:
                        slot = (width-edge-1-x) // button
                        if slot == 0:
                            return 20
                        if slot == 1 and flags & 0x10000:
                            return 9
                        if slot == 2 and flags & 0x20000:
                            return 8
                        return 2
                    return 1
                elif msg == 0xa1 and wp in (8,9,20):
                    post(h, 0x112, {8:0xf020, 9:0xf120 if full else 0xf030, 20:0xf060}[wp], 0)
                    return 0
        except Exception:
            logging.exception("Falha na moldura da janela")
        return forward(h, msg, wp, lp)

    proc = callback(frame)
    if install(hwnd, proc, 311, 0):
        owner._desktop_frame_ref = proc
        owner._desktop_frame_hwnd = hwnd
        position(hwnd, None, 0, 0, 0, 0, 0x37)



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
