"""FOTON N10: material visual 2D para controles ttk, não renderização física 3D.
A imagem de nove partes é gerada uma vez por janela/escala; ttk mantém comandos,
foco, teclado e estados nativos. Sem animações, captura de tela ou dependência de GPU.
"""
from __future__ import annotations
from math import hypot, exp, isfinite
from weakref import WeakKeyDictionary

from PIL import Image, ImageTk
from tkinter import ttk, TclError

FAMILIAS = ("metal", "vidro")
ESTADOS = ("normal", "active", "pressed", "disabled")
CLASSES = {"metal": "FotonN10Metal.TButton", "vidro": "FotonN10Vidro.TButton"}
FG = "#ECF7FF"
FG_DISABLED = "#A8BBD2"


def _linear(v):
    v = v / 255.0
    return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4


def _srgb(v):
    v = min(1., max(0., v))
    return round(255*(12.92*v if v <= .0031308 else 1.055*v**(1/2.4)-.055))


def _rgb(hexcolor):
    return tuple(_linear(int(hexcolor[i:i+2], 16)) for i in (1, 3, 5))


def _mix(a, b, t):
    return tuple(x*(1-t)+y*t for x,y in zip(a,b))


def contraste(a, b):
    """Contraste WCAG entre valores RGB de 8 bits."""
    def lum(color):
        return sum(k*_linear(c) for k,c in zip((.2126,.7152,.0722),color))
    x,y = sorted((lum(a),lum(b)))
    return (y+.05)/(x+.05)


def _sdf(x, y, x0, y0, x1, y1, radius):
    qx = abs(x-(x0+x1)/2)-(x1-x0)/2+radius
    qy = abs(y-(y0+y1)/2)-(y1-y0)/2+radius
    return hypot(max(qx,0),max(qy,0))+min(max(qx,qy),0)-radius


def material(familia="metal", estado="normal", foco=False, escala=1.0):
    """Textura RGBA procedural, borda arredondada e centro extensível em nove partes.

    Sombreamento analítico em RGB linear: luz superior, borda especular aproximada,
    reflexão rasante estilizada e sombra de contato, sem alegar simulação óptica/GI.
    """
    if familia not in FAMILIAS or estado not in ESTADOS:
        raise ValueError("Família ou estado inválido.")
    if not isfinite(escala) or not .75 <= escala <= 2.0:
        raise ValueError("Escala fora do intervalo de 0,75 a 2,0.")
    w,h = round(64*escala), round(36*escala)
    k = 2
    img = Image.new("RGBA",(w*k,h*k))
    pix = img.load()
    alpha = estado != "disabled"
    vidro = familia == "vidro"
    base = _rgb("#154956" if vidro else "#283A4D")
    bottom = _rgb("#102B3A" if vidro else "#142337")
    top = _rgb("#356778" if vidro else "#4B6278")
    rim = _rgb("#81DDE8" if vidro else "#92A9C0")
    if estado == "active":
        base,top = _mix(base,_rgb("#45A4B5"),.16),_mix(top,_rgb("#86D6DE"),.16)
    elif estado == "pressed":
        base,top = _mix(base,bottom,.44),_mix(top,bottom,.48)
    elif estado == "disabled":
        base,top,bottom = _rgb("#273449"),_rgb("#354255"),_rgb("#202B3D")
        rim = _rgb("#4A5C71")
    dy = 1 if estado == "pressed" else 0
    for iy in range(h*k):
        y=iy/(k*escala)
        for ix in range(w*k):
            x=ix/(k*escala)
            d=_sdf(x,y,2.5,2.+dy,61.5,31.+dy,8)
            if d>0:
                if foco and alpha and .55<d<2.05:
                    pix[ix,iy] = (101,224,246,255)
                else:
                    ds=_sdf(x,y-1.8,2.5,2.+dy,61.5,31.+dy,8)
                    a=round((44 if estado=="pressed" else 82)*exp(-max(0,ds)**2/4.0))
                    pix[ix,iy]=(0,5,15,a if ds<5 else 0)
                continue
            t=min(1,max(0,(y-2-dy)/29))
            def smooth(v):
                v=min(1,max(0,v));return v*v*(3-2*v)
            if t<.32:
                c=_mix(top,base,smooth(t/.32))
            elif t<=.78:
                c=base
            else:
                c=_mix(base,bottom,smooth((t-.78)/.22))
            # Reflexo superior suave. O trecho central tem cor constante para
            # uma expansão de nove partes sem emendas ou estrias.
            sheen=exp(-((t-.11)/.07)**2)*(.055 if vidro else .013) if t<.32 else 0
            if not alpha:sheen=0
            c=tuple(max(0,v+sheen) for v in c)
            # Bevel / reflexo de contorno aumenta em ângulo rasante.
            edge=exp(-(-d/.95)**2)
            # A transição superior/inferior é contínua; não cria uma divisão reta.
            rasante=smooth((.8-t)/.6)
            c=_mix(c,rim,edge*rasante*(.85 if alpha else .42))
            c=_mix(c,_rgb("#071322"),edge*(1-rasante)*.60)
            pix[ix,iy]=tuple(_srgb(v) for v in c)+(255,)
    return img.resize((w,h),Image.Resampling.LANCZOS)


class CamadaN10:
    """Piloto opt-in. Registra apenas os botões selecionados, sem substituir ttk.Button."""

    def __init__(self, root):
        self.root=root
        self.style=ttk.Style(root)
        self.widgets=WeakKeyDictionary()
        self.images={}
        self.available=False
        self.enabled=False
        self.error=None
        try:
            self._instalar()
            self.available=True
        except (TclError,ValueError) as exc:
            self.error=str(exc)

    def _instalar(self):
        escala=min(2.0,max(.75,float(self.root.tk.call("tk","scaling"))/(4/3)))
        borda=(round(12*escala),round(15*escala),round(12*escala),round(11*escala))
        for familia in FAMILIAS:
            nome=CLASSES[familia]
            elemento=nome.split(".")[0]+".material"
            for estado in ESTADOS:
                for foco in (False,True):
                    if estado=="disabled" and foco:continue
                    self.images[familia,estado,foco]=ImageTk.PhotoImage(material(familia,estado,foco,escala),master=self.root)
            def im(estado,foco=False):return self.images[familia,estado,foco]
            # A ordem aplica disabled antes de foco/hover. Comandos e bindtags são de ttk.
            self.style.element_create(elemento,"image",im("normal"),
                ("disabled",im("disabled")),("pressed","focus",im("pressed",True)),
                ("pressed",im("pressed")),("active","focus",im("active",True)),
                ("active",im("active")),("focus",im("normal",True)),
                # O recorte NÃO vira padding/min-size da caixa de conteúdo.
                # Conserva o tamanho original do botão (texto + padding ttk).
                border=borda,padding=(1,1,1,1),width=1,height=1,sticky="nswe")
            self.style.layout(nome,[(elemento,{"sticky":"nswe","children":[
                ("Button.padding",{"sticky":"nswe","children":[("Button.label",{"sticky":"nswe"})]})]})])
            self.style.configure(nome,foreground=FG,padding=(9,6))
            self.style.map(nome,foreground=[("disabled",FG_DISABLED),("!disabled",FG)])

    def registrar(self, botao, familia="metal"):
        if familia not in FAMILIAS:raise ValueError("Família inválida.")
        if botao not in self.widgets:
            self.widgets[botao]=(str(botao.cget("style")),familia)
        if self.available and self.enabled:
            botao.configure(style=CLASSES[familia])
        return botao

    def ativar(self, ativo):
        self.enabled=bool(ativo and self.available)
        for botao,(original,familia) in list(self.widgets.items()):
            if botao.winfo_exists():
                botao.configure(style=CLASSES[familia] if self.enabled else original)
        return self.enabled
