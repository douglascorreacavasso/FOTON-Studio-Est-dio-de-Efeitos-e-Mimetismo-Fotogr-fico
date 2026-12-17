"""Efeitos locais por máscara e lote. Originais intactos; saída PNG."""
import argparse, json
from pathlib import Path
from PIL import Image, ImageOps, ImageFilter, ImageEnhance

def aplicar(im, receita, mascara=None):
    original=im.convert("RGBA"); rgb=original.convert("RGB"); alpha=original.getchannel("A")
    for etapa in receita:
        op=etapa["op"]; v=etapa.get("valor",1)
        if op=="gaussiano": rgb=rgb.filter(ImageFilter.GaussianBlur(max(0,min(50,float(v)))))
        elif op=="mediana": rgb=rgb.filter(ImageFilter.MedianFilter(3))
        elif op=="nitidez": rgb=ImageEnhance.Sharpness(rgb).enhance(max(0,min(5,float(v))))
        elif op=="autocontraste": rgb=ImageOps.autocontrast(rgb,cutoff=max(0,min(20,float(v))))
        elif op=="equalizar": rgb=ImageOps.equalize(rgb)
        elif op=="cinza": rgb=ImageOps.grayscale(rgb).convert("RGB")
        elif op=="duotone": rgb=ImageOps.colorize(ImageOps.grayscale(rgb),etapa.get("sombra","#172554"),etapa.get("luz","#fef3c7"))
        elif op=="negativo": rgb=ImageOps.invert(rgb)
        elif op=="posterizar": rgb=ImageOps.posterize(rgb,max(1,min(8,int(v))))
        elif op=="solarizar": rgb=ImageOps.solarize(rgb,max(0,min(255,int(v))))
        elif op=="relevo": rgb=rgb.filter(ImageFilter.EMBOSS)
        elif op=="bordas": rgb=rgb.filter(ImageFilter.FIND_EDGES)
        else: raise ValueError("Operador desconhecido: "+op)
    resultado=rgb.convert("RGBA"); resultado.putalpha(alpha)
    if mascara is not None:
        if mascara.size!=original.size: raise ValueError("Máscara e foto devem ter dimensões iguais")
        resultado=Image.composite(resultado,original,mascara.convert("L"))
    return resultado

def lote(arquivos, receita, pasta, mascara=None):
    pasta=Path(pasta); pasta.mkdir(parents=True,exist_ok=True); saidas=[]
    for arq in map(Path,arquivos):
        destino=pasta/(arq.stem+"_foton.png")
        if destino.resolve()==arq.resolve() or destino.exists(): raise FileExistsError(str(destino))
        with Image.open(arq) as im:
            if im.width*im.height>20_000_000: raise ValueError("Imagem acima de 20 MP")
            r=aplicar(im,receita,mascara)
        with destino.open("xb") as f: r.save(f,format="PNG")
        saidas.append(str(destino))
    return saidas

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("receita",type=Path);p.add_argument("destino");p.add_argument("fotos",nargs="+");p.add_argument("--mascara",type=Path)
    a=p.parse_args(); receita=json.loads(a.receita.read_text(encoding="utf-8"))
    if a.mascara:
        with Image.open(a.mascara) as m: print(json.dumps(lote(a.fotos,receita,a.destino,m.copy()),ensure_ascii=False))
    else: print(json.dumps(lote(a.fotos,receita,a.destino),ensure_ascii=False))
if __name__=="__main__": main()
