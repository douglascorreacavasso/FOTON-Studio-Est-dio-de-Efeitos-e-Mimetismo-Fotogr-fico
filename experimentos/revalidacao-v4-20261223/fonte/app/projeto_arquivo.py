"""Persistência de composições raster. Arquivos locais, sem extração ZIP."""
import io
import json
import zipfile
from pathlib import Path
from PIL import Image
from .camadas import Projeto
from .effects import MAX_PIXELS

MAX_ZIP = 400_000_000
MAX_ENTRY = 170_000_000

def _png(im):
    b=io.BytesIO()
    im.save(b,format="PNG")
    return b.getvalue()

def salvar_projeto(p, destino):
    destino=Path(destino)
    if destino.suffix.lower()!=".foton": raise ValueError("Use a extensão .foton.")
    manifest={"formato":"foton-raster","versao":1,"tamanho":list(p.tamanho),"camadas":[]}
    # Criação exclusiva: nunca sobrescreve arquivo existente.
    f=destino.open("xb")
    try:
        with f, zipfile.ZipFile(f,"w",compression=zipfile.ZIP_STORED) as z:
            for i,c in enumerate(p.camadas):
                d={"nome":c.nome,"x":c.x,"y":c.y,"opacidade":c.opacidade,"visivel":c.visivel,"mascara":c.mascara is not None}
                manifest["camadas"].append(d)
                z.writestr(f"camadas/{i}.png",_png(c.imagem))
                if c.mascara is not None: z.writestr(f"mascaras/{i}.png",_png(c.mascara))
            z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False))
        if destino.stat().st_size>MAX_ZIP: raise ValueError("Projeto excede o limite de tamanho.")
    except BaseException:
        destino.unlink(missing_ok=True)
        raise

def abrir_projeto(origem):
    origem=Path(origem)
    if origem.suffix.lower()!=".foton" or origem.stat().st_size>MAX_ZIP:
        raise ValueError("Arquivo de projeto inválido ou muito grande.")
    with zipfile.ZipFile(origem) as z:
        infos=z.infolist()
        names=[i.filename for i in infos]
        if len(names)>33 or len(names)!=len(set(names)) or sum(i.file_size for i in infos)>MAX_ZIP or any(i.file_size>MAX_ENTRY for i in infos):
            raise ValueError("Limites ou estrutura de projeto inválidos.")
        if z.getinfo("manifest.json").file_size>65536: raise ValueError("Manifesto muito grande.")
        m=json.loads(z.read("manifest.json"))
        if not isinstance(m,dict) or m.get("formato")!="foton-raster" or type(m.get("versao")) is not int or m["versao"]!=1:
            raise ValueError("Formato ou versão incompatível.")
        size=m.get("tamanho")
        if not isinstance(size,list) or len(size)!=2 or any(type(n) is not int or n<=0 for n in size) or size[0]*size[1]>MAX_PIXELS:
            raise ValueError("Dimensões inválidas.")
        layers=m.get("camadas")
        if not isinstance(layers,list) or not 1<=len(layers)<=16: raise ValueError("Quantidade inválida de camadas.")
        expected={"manifest.json"}
        total=0
        def read_png(name,mode,dimensions=None):
            nonlocal total
            expected.add(name)
            with Image.open(io.BytesIO(z.read(name)),formats=["PNG"]) as im:
                pixels=im.width*im.height
                if pixels>40_000_000 or (dimensions is not None and im.size!=dimensions): raise ValueError("Dimensões de camada/máscara inválidas.")
                if mode=="RGBA":
                    total+=pixels
                    if total>40_000_000: raise ValueError("Limite de pixels somados.")
                return im.convert(mode)
        p=None
        for i,d in enumerate(layers):
            if not isinstance(d,dict) or set(d)!={"nome","x","y","opacidade","visivel","mascara"} or not isinstance(d["nome"],str) or len(d["nome"])>120 or type(d["mascara"]) is not bool:
                raise ValueError("Metadados inválidos.")
            im=read_png(f"camadas/{i}.png","RGBA")
            if p is None:
                p=Projeto(Image.new("RGBA",tuple(size)))
                p.camadas.clear()
            idx=p.adicionar(d["nome"],im)
            mask=read_png(f"mascaras/{i}.png","L",im.size) if d["mascara"] else None
            p.editar(idx,x=d["x"],y=d["y"],opacidade=d["opacidade"],visivel=d["visivel"],mascara=mask)
        if set(names)!=expected: raise ValueError("Entradas inesperadas no projeto.")
        return p
