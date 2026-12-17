"""Mimetismo de cor em pares já alinhados, com OpenCV LAB e máscara.
Receita simples de transferência de cor; não reconstrói geometria/textura.
"""
import argparse,json
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

def lab(im):
    rgb=np.asarray(im.convert("RGB"),dtype=np.float32)/255.0
    return cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB)
def valid_mask(size,mask):
    if mask is None:return np.ones((size[1],size[0]),dtype=bool)
    if mask.size!=size:raise ValueError("Máscara incompatível")
    m=np.asarray(mask.convert("L"))>=128
    if m.sum()<16:raise ValueError("Região pequena")
    return m
def calibrar(original,referencia,mascara=None):
    if original.size!=referencia.size or original.width*original.height>20_000_000:raise ValueError("Par alinhado e até 20 MP")
    a,b=lab(original),lab(referencia);m=valid_mask(original.size,mascara)
    ma,mb=a[m].mean(axis=0),b[m].mean(axis=0);sa,sb=a[m].std(axis=0),b[m].std(axis=0)
    escala=np.clip(np.where(sa>0.1,sb/np.maximum(sa,0.1),1.0),0.25,4.0)
    bias=mb-ma*escala
    return {"schema":"FotonColorRecipe/3","metodo":"LAB mean/std","escala":escala.tolist(),"bias":bias.tolist(),"limite":"Par já alinhado; cor global/seleção, não efeito espacial completo."}
def aplicar(im,receita,mascara=None,forca=1.0):
    if receita.get("schema")!="FotonColorRecipe/3" or not 0<=forca<=1:raise ValueError("Receita/força inválida")
    a=lab(im);scale=np.asarray(receita["escala"],dtype=np.float32);bias=np.asarray(receita["bias"],dtype=np.float32)
    if scale.shape!=(3,) or bias.shape!=(3,) or not np.isfinite(scale).all() or not np.isfinite(bias).all() or (scale<.25).any() or (scale>4).any() or (np.abs(bias)>1024).any():raise ValueError("Parâmetros inválidos")
    b=a+(a*scale+bias-a)*forca;b[:,:,0]=np.clip(b[:,:,0],0,100);b[:,:,1:]=np.clip(b[:,:,1:],-127,127)
    rgb=np.round(np.clip(cv2.cvtColor(b.astype(np.float32),cv2.COLOR_LAB2RGB),0,1)*255).astype(np.uint8)
    original=im.convert("RGBA");r=Image.fromarray(rgb).convert("RGBA");r.putalpha(original.getchannel("A"))
    if mascara is not None:
        if mascara.size!=im.size:raise ValueError("Máscara incompatível")
        r=Image.composite(r,original,mascara.convert("L"))
    return original.copy() if forca==0 else r
def avaliar(original,referencia,receita,mascara=None):
    if original.size!=referencia.size:raise ValueError("Dimensões diferentes")
    m=valid_mask(original.size,mascara);b=lab(referencia)
    def erro(im):return float(np.linalg.norm((lab(im)-b)[m],axis=1).mean())
    antes=erro(original);depois=erro(aplicar(original,receita,mascara))
    return {"delta_e76_medio_antes":antes,"delta_e76_medio_depois":depois,"melhorou":depois<antes,"aviso":"Métrica de cor, não prova de equivalência visual total."}
def abrir(p):
    with Image.open(p) as im:
        if im.width*im.height>20_000_000:raise ValueError("Limite 20 MP")
        return im.convert("RGBA")
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    c=s.add_parser("calibrar");c.add_argument("original");c.add_argument("referencia");c.add_argument("receita",type=Path)
    a=s.add_parser("aplicar");a.add_argument("original");a.add_argument("receita",type=Path);a.add_argument("destino",type=Path);a.add_argument("--mascara")
    x=p.parse_args()
    if x.cmd=="calibrar":
        orig,ref=abrir(x.original),abrir(x.referencia);r=calibrar(orig,ref)
        with x.receita.open("x",encoding="utf-8") as f:json.dump(r,f,indent=2)
        print(json.dumps(avaliar(orig,ref,r)))
    else:
        r=json.loads(x.receita.read_text(encoding="utf-8"));im=aplicar(abrir(x.original),r,abrir(x.mascara).convert("L") if x.mascara else None)
        if x.destino.suffix.lower()!=".png":raise ValueError("Saída PNG")
        with x.destino.open("xb") as f:im.save(f,format="PNG")
if __name__=="__main__":main()
