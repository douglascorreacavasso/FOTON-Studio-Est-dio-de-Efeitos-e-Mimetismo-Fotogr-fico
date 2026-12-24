"""Prévia de arquivos grandes; não substitui o canvas de edição 20 MP."""
import io
from PIL import Image,ImageOps

def previa(path,max_side=1600,motor="auto"):
    if type(max_side) is not int or not 64<=max_side<=4096 or motor not in ("auto","vips","pillow"):
        raise ValueError("Parâmetros de prévia inválidos.")
    with Image.open(path) as src:
        if src.width*src.height>80_000_000:raise ValueError("Limite de 80 MP para prévia.")
        perfil=src.info.get("icc_profile")
        # CMYK, paletas e modos incomuns permanecem no caminho Pillow.
        rgb=src.mode in ("RGB","RGBA")
        if motor!="pillow" and rgb:
            try:
                import pyvips
            except (ImportError,OSError):
                if motor=="vips":raise RuntimeError("libvips indisponível")
            else:
                try:
                    im=pyvips.Image.thumbnail(str(path),max_side,height=max_side,size="down")
                    if im.bands not in (1,2,3,4):raise ValueError("Bandas não suportadas")
                    with Image.open(io.BytesIO(im.write_to_buffer(".png"))) as out:
                        result=out.convert("RGBA")
                    if perfil:result.info["icc_profile"]=perfil
                    return result,"vips"
                except Exception:
                    if motor=="vips":raise
        if motor=="vips":raise ValueError("Formato não suportado por este adaptador")
        if perfil and not rgb:raise ValueError("Perfil não RGB exige conversão especializada.")
        result=ImageOps.exif_transpose(src).convert("RGBA")
        result.thumbnail((max_side,max_side),Image.Resampling.LANCZOS)
        if perfil:result.info["icc_profile"]=perfil
        return result,"pillow"
