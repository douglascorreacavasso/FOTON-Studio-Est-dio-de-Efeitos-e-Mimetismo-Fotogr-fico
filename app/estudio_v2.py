"""Bancada V2 experimental, independente da interface legada."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import json
from PIL import Image, ImageTk, ImageDraw, ImageOps
from .efeitos_v2 import aplicar, lote

OPERADORES={"Desfoque gaussiano":("gaussiano",4),"Mediana":("mediana",1),"Nitidez":("nitidez",2),"Autocontraste":("autocontraste",1),"Equalização":("equalizar",1),"Preto e branco":("cinza",1),"Duotone":("duotone",1),"Negativo":("negativo",1),"Posterização":("posterizar",4),"Solarização":("solarizar",128),"Relevo":("relevo",1),"Contornos":("bordas",1)}

class Studio:
    def __init__(self,root):
        self.root=root; self.original=None; self.resultado=None; self.mascara=None; self.etapas=[]; self.undo=[]; self.redo=[]; self.arquivos=(); self.arraste=None; self.caixa=None; self.path=None
        root.title("FOTON Studio — bancada experimental V2"); root.geometry("1450x850");root.minsize(1000,680)
        style=ttk.Style(root); style.theme_use("clam");style.configure(".",background="#172235",foreground="#e7edf6",fieldbackground="#26364d");style.configure("TButton",padding=7);style.configure("TNotebook.Tab",padding=(10,7))
        root.configure(bg="#101827")
        top=ttk.Frame(root,padding=8);top.pack(fill="x")
        for label,cmd in [("Abrir foto",self.abrir),("Importar máscara",self.importar_mascara),("Limpar seleção",self.limpar),("Desfazer",self.voltar),("Refazer",self.refazer),("Exportar PNG",self.exportar),("Salvar receita",self.salvar_receita),("Importar lote",self.importar_lote),("Aplicar lote",self.lote)]:
            ttk.Button(top,text=label,command=cmd).pack(side="left",padx=2)
        panes=ttk.Panedwindow(root,orient="horizontal");panes.pack(fill="both",expand=True,padx=8,pady=6)
        tools=ttk.Frame(panes,padding=12); center=ttk.Frame(panes); properties=ttk.Frame(panes,padding=12)
        panes.add(tools,weight=0);panes.add(center,weight=5);panes.add(properties,weight=1)
        ttk.Label(tools,text="BIBLIOTECA DE EFEITOS",font=("Segoe UI",12,"bold")).pack(anchor="w",pady=(0,12))
        self.op=tk.StringVar(value="Desfoque gaussiano"); self.val=tk.DoubleVar(value=4)
        for name in OPERADORES:
            ttk.Radiobutton(tools,text=name,value=name,variable=self.op,command=self.selecionar_op).pack(anchor="w",pady=3)
        ttk.Label(tools,text="Intensidade / parâmetro").pack(anchor="w",pady=(12,0));ttk.Spinbox(tools,from_=0,to=255,increment=.5,textvariable=self.val,width=10).pack(anchor="w")
        ttk.Button(tools,text="Adicionar à pilha",command=self.adicionar).pack(fill="x",pady=12)
        tabs=ttk.Notebook(center); tabs.pack(fill="both",expand=True); view=ttk.Frame(tabs); tabs.add(view,text="Comparação original / edição")
        self.canvas_a=tk.Canvas(view,bg="#0b1019",highlightthickness=0);self.canvas_b=tk.Canvas(view,bg="#0b1019",highlightthickness=0)
        for canvas in (self.canvas_a,self.canvas_b): canvas.pack(side="left",fill="both",expand=True,padx=2);canvas.bind("<Configure>",lambda e:self.mostrar())
        self.canvas_b.bind("<ButtonPress-1>",self.iniciar);self.canvas_b.bind("<B1-Motion>",self.arrastar);self.canvas_b.bind("<ButtonRelease-1>",self.terminar)
        ttk.Label(properties,text="PILHA NÃO DESTRUTIVA",font=("Segoe UI",12,"bold")).pack(anchor="w")
        self.lista=tk.Listbox(properties,height=13,bg="#101827",fg="#e7edf6",selectbackground="#137d90");self.lista.pack(fill="both",expand=True,pady=8)
        ttk.Button(properties,text="Remover efeito selecionado",command=self.remover).pack(fill="x")
        ttk.Label(properties,text="Seleção retangular: arraste na edição.\nMáscara: branco aplica, preto protege.\nA seleção atual vale para toda a pilha.").pack(anchor="w",pady=12)
        ttk.Label(properties,text="LOTE DE FOTOS",font=("Segoe UI",11,"bold")).pack(anchor="w")
        self.lote_txt=ttk.Label(properties,text="Nenhuma foto selecionada");self.lote_txt.pack(anchor="w")
        self.status=tk.StringVar(value="Abra uma imagem. A interface legada continua disponível.")
        ttk.Label(root,textvariable=self.status,padding=10).pack(fill="x")
    def erro(self,exc): messagebox.showerror("FOTON",str(exc),parent=self.root)
    def abrir(self):
        p=filedialog.askopenfilename(filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.tif *.bmp"),("Todos","*.*")])
        if not p:return
        try:
            with Image.open(p) as im:
                if im.width*im.height>20_000_000:raise ValueError("Limite de 20 MP")
                self.original=ImageOps.exif_transpose(im).convert("RGBA")
            self.path=Path(p);self.etapas=[];self.undo=[];self.redo=[];self.mascara=None;self.atualizar()
        except Exception as e:self.erro(e)
    def checkpoint(self):
        self.undo.append(([dict(x) for x in self.etapas],self.mascara))
        self.undo=self.undo[-12:]; self.redo=[]
    def selecionar_op(self):self.val.set(OPERADORES[self.op.get()][1])
    def adicionar(self):
        if self.original is None:return
        try:
            etapa={"op":OPERADORES[self.op.get()][0],"valor":self.val.get()}
            aplicar(self.original,[etapa],self.mascara);self.checkpoint();self.etapas.append(etapa);self.atualizar()
        except Exception as e:self.erro(e)
    def remover(self):
        sel=self.lista.curselection()
        if sel:self.checkpoint();self.etapas.pop(sel[0]);self.atualizar()
    def voltar(self):
        if self.undo:self.redo.append((self.etapas,self.mascara));self.etapas,self.mascara=self.undo.pop();self.atualizar()
    def refazer(self):
        if self.redo:self.undo.append((self.etapas,self.mascara));self.etapas,self.mascara=self.redo.pop();self.atualizar()
    def atualizar(self):
        if self.original is None:return
        self.resultado=aplicar(self.original,self.etapas,self.mascara);self.lista.delete(0,"end")
        for e in self.etapas:self.lista.insert("end",e["op"]+"  •  "+str(e["valor"]))
        self.status.set(f"{self.path.name}  •  {self.original.width} × {self.original.height}  •  {len(self.etapas)} efeitos  •  "+("Seleção ativa" if self.mascara is not None else "Imagem inteira"))
        self.mostrar()
    def mostrar(self):
        if self.original is None or self.resultado is None:return
        for cv,im,label in [(self.canvas_a,self.original,"ORIGINAL"),(self.canvas_b,self.resultado,"EDIÇÃO")]:
            w,h=max(1,cv.winfo_width()),max(1,cv.winfo_height())
            thumb=ImageOps.contain(im,(max(1,w-14),max(1,h-40)));photo=ImageTk.PhotoImage(thumb)
            x=(w-thumb.width)//2;y=(h-thumb.height)//2
            cv.delete("all");cv.create_image(x,y,anchor="nw",image=photo);cv.image=photo
            cv.create_text(12,12,anchor="nw",text=label,fill="#82e6ec",font=("Segoe UI",11,"bold"))
            if cv is self.canvas_b:self.caixa=(x,y,thumb.width,thumb.height)
    def iniciar(self,e):
        if self.caixa:self.arraste=(e.x,e.y)
    def arrastar(self,e):
        if self.arraste:
            self.canvas_b.delete("selection");self.canvas_b.create_rectangle(*self.arraste,e.x,e.y,outline="#36e5ea",width=2,tags="selection")
    def terminar(self,e):
        if not self.arraste or not self.caixa:return
        x0,y0=self.arraste;self.arraste=None;x,y,w,h=self.caixa
        def xy(a,b):return (max(0,min(self.original.width-1,round((a-x)*self.original.width/w))),max(0,min(self.original.height-1,round((b-y)*self.original.height/h))))
        a,b=xy(x0,y0),xy(e.x,e.y)
        if a==b:return
        self.checkpoint();self.mascara=Image.new("L",self.original.size);ImageDraw.Draw(self.mascara).rectangle((min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])),fill=255);self.atualizar()
    def limpar(self):
        if self.original is not None:self.checkpoint();self.mascara=None;self.atualizar()
    def importar_mascara(self):
        if self.original is None:return
        p=filedialog.askopenfilename()
        if not p:return
        try:
            with Image.open(p) as m:
                if m.size!=self.original.size:raise ValueError("Dimensões diferentes")
                self.checkpoint();self.mascara=m.convert("L")
            self.atualizar()
        except Exception as e:self.erro(e)
    def exportar(self):
        if self.resultado is None:return
        p=filedialog.asksaveasfilename(defaultextension=".png",filetypes=[("PNG","*.png")])
        if not p:return
        try:
            if Path(p).suffix.lower()!=".png":raise ValueError("Selecione PNG")
            with Path(p).open("xb") as f:self.resultado.save(f,format="PNG")
        except Exception as e:self.erro(e)
    def salvar_receita(self):
        if self.mascara is not None:messagebox.showinfo("Receita","Limpe a seleção antes de exportar receita global; máscaras são locais.",parent=self.root);return
        p=filedialog.asksaveasfilename(defaultextension=".json")
        if p:
            try:
                with Path(p).open("x",encoding="utf-8") as f:json.dump(self.etapas,f,indent=2)
            except Exception as e:self.erro(e)
    def importar_lote(self):
        self.arquivos=filedialog.askopenfilenames(filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.tif *.bmp")]);self.lote_txt.configure(text=str(len(self.arquivos))+" fotos selecionadas")
    def lote(self):
        if not self.arquivos or not self.etapas:return
        if self.mascara is not None:messagebox.showerror("Lote","Limpe a seleção local para aplicar receita global.",parent=self.root);return
        p=filedialog.askdirectory()
        if p:
            try:r=lote(self.arquivos,self.etapas,p);self.status.set(f"{len(r)} imagens exportadas.")
            except Exception as e:self.erro(e)

def main():
    root=tk.Tk();Studio(root);root.mainloop()
if __name__=="__main__":main()
