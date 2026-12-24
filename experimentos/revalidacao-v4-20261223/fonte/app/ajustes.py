"""Documento de ajustes raster versionado; histórico por cursor, base imutável."""
import hashlib,io,json,zipfile,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
from .effects import aplicar,MAX_PIXELS
from . import cor_icc
MAX_OPS=64
MAX_ARCHIVE=200_000_000

def laco(size,pontos):
    if len(pontos)<3:raise ValueError("Laço exige três pontos.")
    m=Image.new("L",size);ImageDraw.Draw(m).polygon([tuple(p) for p in pontos],fill=255);return m

def varinha(im,x,y,tolerancia):
    if type(tolerancia) is not int or not 0<=tolerancia<=255 or not 0<=x<im.width or not 0<=y<im.height:raise ValueError("Varinha inválida.")
    # Flood fill contíguo em distância RGB máxima ao ponto inicial.
    rgb=im.convert("RGB");r,g,b=rgb.getpixel((x,y))
    mask=Image.new("L",rgb.size,255)
    for ch,v in zip(rgb.split(),(r,g,b)):
        mask=ImageChops.multiply(mask,ch.point([255 if abs(i-v)<=tolerancia else 0 for i in range(256)]))
    ImageDraw.floodfill(mask,(x,y),128)
    return mask.point([255 if i==128 else 0 for i in range(256)])

def pincel(im,pontos,cor,raio,opacidade,dureza,pressao,mascara=None):
    if type(raio) is not int or not (1<=raio<=200 and 0<=opacidade<=1 and 0<=dureza<=1 and 0<=pressao<=1):raise ValueError("Pincel inválido.")
    if not isinstance(cor,(list,tuple)) or len(cor)!=3 or any(type(v) is not int or not 0<=v<=255 for v in cor):raise ValueError("Cor inválida.")
    r=max(1,round(raio*pressao));m=Image.new("L",im.size)
    # Cada segmento usa carimbos espaçados, com borda radial.
    stamp=Image.new("L",(2*r+1,2*r+1))
    stamp.putdata([round(255*opacidade*pressao*max(0,min(1,(r-math.hypot(x-r,y-r))/max(1,r*(1-dureza))))) for y in range(2*r+1) for x in range(2*r+1)])
    coords=[]
    for i,(x,y) in enumerate(pontos):
        if i:
            a,b=pontos[i-1];n=max(1,math.ceil(math.hypot(x-a,y-b)/max(1,r/3)))
            coords.extend((round(a+(x-a)*j/n),round(b+(y-b)*j/n)) for j in range(1,n+1))
        else:coords.append((x,y))
        if len(coords)>20000:raise ValueError("Traço muito longo.")
    for x,y in coords:
        box=(max(0,x-r),max(0,y-r),min(im.width,x+r+1),min(im.height,y+r+1))
        if box[0]>=box[2] or box[1]>=box[3]:continue
        part=stamp.crop((box[0]-x+r,box[1]-y+r,box[2]-x+r,box[3]-y+r))
        m.paste(ImageChops.lighter(m.crop(box),part),box[:2])
    if mascara is not None:m=ImageChops.multiply(m,mascara)
    layer=Image.new("RGBA",im.size,tuple(cor)+(255,));layer.putalpha(m)
    return Image.alpha_composite(im,layer)

def _points(points,size,minimum):
    if not isinstance(points,list) or not minimum<=len(points)<=2048 or any(not isinstance(p,list) or len(p)!=2 or any(type(v) is not int for v in p) or not (0<=p[0]<size[0] and 0<=p[1]<size[1]) for p in points):raise ValueError("Pontos inválidos.")

class Documento:
    def __init__(self,base):
        if base.width*base.height>MAX_PIXELS:raise ValueError("Canvas acima de 20 MP.")
        self.base=base.convert("RGBA");self.ops=[];self.cursor=0
    def _step(self,im,op):
        if not isinstance(op,dict):raise ValueError("Operação inválida.")
        sel=op.get("selecao")
        m=None
        if sel is not None:
            if sel["tipo"]=="laco":_points(sel["pontos"],im.size,3);m=laco(im.size,sel["pontos"])
            elif sel["tipo"]=="varinha":m=varinha(im,sel["x"],sel["y"],sel["tolerancia"])
            else:raise ValueError("Seleção inválida.")
        if op.get("tipo")=="ajuste":
            out=aplicar(im,op["receita"])
            return Image.composite(out,im,m) if m is not None else out
        if op.get("tipo")=="pincel":
            _points(op["pontos"],im.size,1)
            return pincel(im,op["pontos"],op["cor"],op["raio"],op["opacidade"],op["dureza"],op["pressao"],m)
        raise ValueError("Operador desconhecido.")
    def render(self):
        im=self.base.copy()
        for op in self.ops[:self.cursor]:im=self._step(im,op)
        im.info["icc_profile"]=cor_icc.srgb()
        return im
    def adicionar(self,op):
        if self.cursor>=MAX_OPS:raise ValueError("Limite de 64 operações.")
        op=json.loads(json.dumps(op,allow_nan=False))
        self._step(self.render(),op)
        self.ops=self.ops[:self.cursor]+[op];self.cursor+=1
    def desfazer(self):self.cursor=max(0,self.cursor-1)
    def refazer(self):self.cursor=min(len(self.ops),self.cursor+1)
    def hash(self):return hashlib.sha256(self.render().tobytes()).hexdigest()
    def salvar(self,path):
        if Path(path).suffix.lower()!=".foton":raise ValueError("Use .foton")
        from .fotografia import _exclusivo
        buf=io.BytesIO();png=io.BytesIO();self.base.save(png,format="PNG")
        manifest=json.dumps({"formato":"foton-ajustes","versao":1,"ops":self.ops,"cursor":self.cursor},allow_nan=False)
        if len(manifest.encode())>2_000_000:raise ValueError("Histórico grande.")
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
            z.writestr("base.png",png.getvalue());z.writestr("manifest.json",manifest)
        _exclusivo(path,buf.getvalue())
    @classmethod
    def abrir(cls,path):
        if Path(path).stat().st_size>MAX_ARCHIVE:raise ValueError("Projeto muito grande.")
        with zipfile.ZipFile(path) as z:
            if sorted(z.namelist())!=["base.png","manifest.json"] or z.getinfo("manifest.json").file_size>2_000_000 or z.getinfo("base.png").file_size>100_000_000:raise ValueError("Estrutura inválida.")
            m=json.loads(z.read("manifest.json"))
            if m.get("formato")!="foton-ajustes" or m.get("versao")!=1:raise ValueError("Formato incompatível.")
            if not isinstance(m.get("ops"),list) or len(m["ops"])>MAX_OPS or type(m.get("cursor")) is not int or not 0<=m["cursor"]<=len(m["ops"]):raise ValueError("Histórico inválido.")
            with Image.open(io.BytesIO(z.read("base.png")),formats=["PNG"]) as im:
                if im.width*im.height>MAX_PIXELS:raise ValueError("Canvas grande.")
                doc=cls(im)
            for op in m["ops"]:doc.adicionar(op)
            doc.cursor=m["cursor"];return doc
