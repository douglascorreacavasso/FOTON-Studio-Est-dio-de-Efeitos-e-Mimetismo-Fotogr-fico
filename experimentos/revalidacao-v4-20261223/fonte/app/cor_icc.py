"""Transformações ICC via LittleCMS/Pillow. RGB 8 bits, alpha preservado."""
import io
from pathlib import Path
from PIL import Image,ImageCms,ImageOps
from .effects import MAX_PIXELS

def srgb():
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()

def perfil_p3(path):
    p=Path(path)
    if p.stat().st_size>4_000_000:raise ValueError("Perfil muito grande.")
    data=p.read_bytes()
    profile=ImageCms.ImageCmsProfile(io.BytesIO(data))
    if "p3" not in ImageCms.getProfileName(profile).lower():raise ValueError("Selecione um perfil Display P3 identificado.")
    return data

def converter(im,destino,origem=None):
    if im.mode not in ("RGB","RGBA"):raise ValueError("A conversão atual exige RGB/RGBA.")
    origem=origem or im.info.get("icc_profile") or srgb()
    if len(origem)>4_000_000 or len(destino)>4_000_000:raise ValueError("Perfil muito grande.")
    rgb=ImageCms.profileToProfile(im.convert("RGB"),ImageCms.ImageCmsProfile(io.BytesIO(origem)),ImageCms.ImageCmsProfile(io.BytesIO(destino)),outputMode="RGB",renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
    if im.mode=="RGBA":rgb.putalpha(im.getchannel("A"))
    rgb.info["icc_profile"]=destino
    return rgb

def abrir_srgb(path):
    with Image.open(path) as a:
        if a.width*a.height>MAX_PIXELS:raise ValueError("Canvas acima de 20 MP. Use prévia grande.")
        a=ImageOps.exif_transpose(a)
        if a.mode not in ("RGB","RGBA","L","LA","P"):raise ValueError("Modo não suportado no editor ICC inicial.")
        perfil=a.info.get("icc_profile")
        if perfil and a.mode not in ("RGB","RGBA"):raise ValueError("Perfil não RGB exige conversor especializado.")
        out=converter(a.convert("RGBA"),srgb(),perfil)
        return out,"ICC embutido convertido" if perfil else "Sem ICC: sRGB presumido"

def exportar(im,path,perfil=None):
    from .fotografia import _exclusivo
    if Path(path).suffix.lower()!=".png":raise ValueError("Escolha PNG.")
    perfil=perfil or srgb()
    out=converter(im,perfil)
    buf=io.BytesIO();out.save(buf,format="PNG",icc_profile=perfil)
    _exclusivo(path,buf.getvalue())
