"""Composição raster normal, não destrutiva."""
from dataclasses import dataclass,replace
from PIL import Image,ImageChops
from .effects import MAX_PIXELS

@dataclass(frozen=True)
class Camada:
    nome:str
    imagem:Image.Image
    x:int=0
    y:int=0
    opacidade:int=100
    visivel:bool=True
    mascara:Image.Image|None=None

class Projeto:
    def __init__(self,base):
        if base.width*base.height>MAX_PIXELS:raise ValueError("Imagem muito grande.")
        self.tamanho=base.size
        self.camadas=[Camada("Base",base.convert("RGBA"))]
    def adicionar(self,nome,im):
        if len(self.camadas)>=16 or sum(c.imagem.width*c.imagem.height for c in self.camadas)+im.width*im.height>40_000_000:
            raise ValueError("Limite de 16 camadas e 40 milhões de pixels somados.")
        self.camadas.append(Camada(str(nome)[:120],im.convert("RGBA")))
        return len(self.camadas)-1
    def indice(self,i):
        if type(i) is not int or not 0<=i<len(self.camadas):raise ValueError("Selecione uma camada.")
    def editar(self,i,**kwargs):
        self.indice(i)
        if set(kwargs)-{"x","y","opacidade","visivel","mascara"}:raise ValueError("Propriedade inválida.")
        c=replace(self.camadas[i],**kwargs)
        if any(type(v) is not int or abs(v)>100000 for v in (c.x,c.y)) or type(c.opacidade) is not int or not 0<=c.opacidade<=100 or type(c.visivel) is not bool:raise ValueError("Propriedade fora dos limites.")
        if c.mascara is not None:
            if not isinstance(c.mascara,Image.Image) or c.mascara.size!=c.imagem.size:raise ValueError("Máscara precisa ter as dimensões da camada.")
            if "mascara" in kwargs:c=replace(c,mascara=c.mascara.convert("L"))
        self.camadas[i]=c
    def mover(self,i,delta):
        self.indice(i)
        if delta not in (-1,1):raise ValueError("Movimento inválido.")
        j=i+delta
        if not 0<=j<len(self.camadas):return i
        self.camadas[i],self.camadas[j]=self.camadas[j],self.camadas[i]
        return j
    def remover(self,i):
        self.indice(i)
        if len(self.camadas)==1:raise ValueError("Preserve uma camada.")
        del self.camadas[i]
    def renderizar(self):
        out=Image.new("RGBA",self.tamanho)
        for c in self.camadas:
            if not c.visivel or not c.opacidade:continue
            l,t,r,b=max(0,c.x),max(0,c.y),min(out.width,c.x+c.imagem.width),min(out.height,c.y+c.imagem.height)
            if l>=r or t>=b:continue
            box=(l-c.x,t-c.y,r-c.x,b-c.y)
            im=c.imagem.crop(box);alpha=im.getchannel("A")
            if c.mascara is not None:alpha=ImageChops.multiply(alpha,c.mascara.crop(box))
            if c.opacidade!=100:alpha=alpha.point([(v*c.opacidade+50)//100 for v in range(256)])
            im.putalpha(alpha);out.alpha_composite(im,(l,t))
        return out
    def resumo(self):
        return {"camadas":len(self.camadas),"visiveis":sum(c.visivel for c in self.camadas),"mascaras":sum(c.mascara is not None for c in self.camadas)}
