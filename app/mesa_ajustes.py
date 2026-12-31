"""Editor de ajustes não destrutivos em canvas próprio."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox,colorchooser
from PIL import Image,ImageTk
from . import ajustes,cor_icc,imagens_grandes

def abrir_mesa(root,base=None,*,botoes_n10=None):
    def botao(parent,text,command,familia="metal"):
        b=ttk.Button(parent,text=text,command=command)
        return botoes_n10.registrar(b,familia) if botoes_n10 is not None else b
    w=tk.Toplevel(root);w.title("FOTON — Ajustes não destrutivos · V0.10");w.geometry("1200x800");w.minsize(1000,680)
    s={"doc":ajustes.Documento(cor_icc.converter(base,cor_icc.srgb())) if base is not None else None,"sel":None,"points":[],"color":[255,180,40],"pic":None,"scale":1,"offset":(0,0)}
    status=tk.StringVar(value="Abra uma imagem RGB ou projeto de ajustes.")
    bar=ttk.Frame(w);bar.pack(fill="x",padx=10,pady=8)
    body=ttk.Frame(w);body.pack(fill="both",expand=True,padx=10)
    left=ttk.Frame(body);left.pack(side="left",fill="y")
    right=ttk.Frame(body,width=250);right.pack(side="right",fill="y",padx=8)
    canvas=tk.Canvas(body,bg="#2B2B2B",highlightthickness=0);canvas.pack(side="left",fill="both",expand=True,padx=8)
    mode=tk.StringVar(value="laco")
    for title,value in (("Laço livre","laco"),("Varinha contígua","varinha"),("Pincel","pincel")):
        ttk.Radiobutton(left,text=title,variable=mode,value=value).pack(anchor="w",pady=3)
    vars={k:tk.IntVar(value=v) for k,v in (("Tolerância",25),("Raio",18),("Opacidade",70),("Dureza",60),("Pressão",100))}
    for k,v in vars.items():
        ttk.Label(left,text=k).pack(anchor="w",pady=(8,0));ttk.Spinbox(left,from_=1 if k=="Raio" else 0,to=200 if k=="Raio" else 255 if k=="Tolerância" else 100,textvariable=v,width=7).pack(anchor="w")
    ttk.Label(right,text="Pilha de ajustes / histórico",style="Section.TLabel").pack(anchor="w",pady=8)
    hist=tk.Listbox(right,width=29,height=14);hist.pack(fill="x")
    op=tk.StringVar(value="brilho");val=tk.DoubleVar(value=1.2)
    ttk.Combobox(right,textvariable=op,values=("brilho","contraste","saturacao","nitidez"),state="readonly").pack(fill="x",pady=4)
    ttk.Spinbox(right,from_=0,to=2,increment=.05,textvariable=val).pack(fill="x")
    def doc():
        if s["doc"] is None:raise ValueError("Abra uma imagem.")
        return s["doc"]
    def safe(fn):
        try:fn()
        except Exception as e:messagebox.showerror("FOTON",str(e),parent=w)
    def show():
        if s["doc"] is None:return
        d=doc();im=d.render();width=max(1,canvas.winfo_width());height=max(1,canvas.winfo_height())
        a=im.copy();a.thumbnail((width,height));s["scale"]=a.width/im.width;s["offset"]=((width-a.width)//2,(height-a.height)//2)
        s["pic"]=ImageTk.PhotoImage(a);canvas.delete("all");canvas.create_image(*s["offset"],image=s["pic"],anchor="nw")
        hist.delete(0,"end")
        for i,o in enumerate(d.ops):hist.insert("end",("● " if i<d.cursor else "○ ")+o["tipo"]+(" / "+o["receita"][0]["op"] if o["tipo"]=="ajuste" else ""))
        status.set(f"{im.width} × {im.height} | {d.cursor}/{len(d.ops)} operações | seleção: "+(s["sel"]["tipo"] if s["sel"] else "nenhuma"))
    def open_image(large=False):
        p=filedialog.askopenfilename(parent=w,filetypes=[("Imagens","*.jpg *.jpeg *.png *.tif *.tiff *.webp")])
        if not p:return
        if large:
            im,motor=imagens_grandes.previa(p);im=cor_icc.converter(im,cor_icc.srgb());msg="Prévia reduzida, motor "+motor
        else:im,msg=cor_icc.abrir_srgb(p)
        s.update(doc=ajustes.Documento(im),sel=None);show();status.set(msg)
    def open_project():
        p=filedialog.askopenfilename(parent=w,filetypes=[("FOTON ajustes","*.foton")])
        if p:s.update(doc=ajustes.Documento.abrir(p),sel=None);show()
    def save():
        p=filedialog.asksaveasfilename(parent=w,defaultextension=".foton")
        if p:doc().salvar(p)
    def export(p3=False):
        perfil=None
        if p3:
            p=filedialog.askopenfilename(parent=w,filetypes=[("ICC","*.icc *.icm")])
            if not p:return
            perfil=cor_icc.perfil_p3(p)
        p=filedialog.asksaveasfilename(parent=w,defaultextension=".png")
        if p:cor_icc.exportar(doc().render(),p,perfil)
    def add():
        doc().adicionar({"tipo":"ajuste","receita":[{"op":op.get(),"valor":val.get()}],"selecao":s["sel"]});show()
    def undo():doc().desfazer();show()
    def redo():doc().refazer();show()
    def color():
        rgb,_=colorchooser.askcolor(color="#ffb428",parent=w)
        if rgb:s["color"]=[round(x) for x in rgb]
    def coord(e):
        d=doc();x,y=s["offset"];return [max(0,min(d.base.width-1,round((e.x-x)/s["scale"]))),max(0,min(d.base.height-1,round((e.y-y)/s["scale"])))]
    def press(e):
        if s["doc"] is None:return
        s["points"]=[coord(e)]
    def drag(e):
        if not s["points"]:return
        if len(s["points"])<2048:s["points"].append(coord(e))
    def release(e):
        if not s["points"]:return
        pts=s["points"];s["points"]=[]
        if mode.get()=="laco":
            if len(pts)<3:raise ValueError("Desenhe o contorno arrastando.")
            s["sel"]={"tipo":"laco","pontos":pts}
        elif mode.get()=="varinha":
            x,y=pts[0];s["sel"]={"tipo":"varinha","x":x,"y":y,"tolerancia":vars["Tolerância"].get()}
        else:
            doc().adicionar({"tipo":"pincel","pontos":pts,"cor":s["color"],"raio":vars["Raio"].get(),"opacidade":vars["Opacidade"].get()/100,"dureza":vars["Dureza"].get()/100,"pressao":vars["Pressão"].get()/100,"selecao":s["sel"]})
        show()
        if s["sel"] and s["sel"]["tipo"]=="laco":
            points=[q*s["scale"]+s["offset"][i%2] for p in s["sel"]["pontos"] for i,q in enumerate(p)]
            canvas.create_polygon(*points,outline="#43E6D5",fill="",dash=(4,4),width=2)
    canvas.bind("<ButtonPress-1>",press);canvas.bind("<B1-Motion>",drag);canvas.bind("<ButtonRelease-1>",lambda e:safe(lambda:release(e)))
    canvas.bind("<Configure>",lambda e:show())
    for t,f in (("Abrir imagem",open_image),("Prévia grande",lambda:open_image(True)),("Abrir projeto",open_project),("Salvar projeto",save),("Exportar sRGB",export),("Exportar P3",lambda:export(True))):
        botao(bar,t,lambda f=f:safe(f),"vidro" if t.startswith("Exportar") else "metal").pack(side="left",padx=3)
    for parent,t,f in ((left,"Cor do pincel",color),(left,"Limpar seleção",lambda:s.update(sel=None) or show()),(right,"Adicionar ajuste",add),(right,"Desfazer",undo),(right,"Refazer",redo)):
        botao(parent,t,lambda f=f:safe(f),"vidro" if t=="Adicionar ajuste" else "metal").pack(fill="x",pady=3)
    ttk.Label(w,textvariable=status).pack(fill="x",padx=12,pady=8)
    w.after_idle(show)
    return w
