"""Operadores clássicos permitidos. A rede não executa código aprendido."""
import math
from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageChops, ImageStat

MAX_PIXELS=20_000_000
OPERADORES={
 "brilho":(0.5,1.8,ImageEnhance.Brightness),
 "contraste":(0.5,1.8,ImageEnhance.Contrast),
 "saturacao":(0.0,2.0,ImageEnhance.Color),
 "nitidez":(0.0,2.0,ImageEnhance.Sharpness),
}

def abrir(path):
    with Image.open(path) as im:
        if im.width*im.height>MAX_PIXELS:
            raise ValueError("Imagem acima de 20 megapixels.")
        return ImageOps.exif_transpose(im).convert("RGBA")

def aplicar(im, receita):
    if not isinstance(receita,list) or len(receita)>8:
        raise ValueError("Receita deve conter até oito operações.")
    out=im.convert("RGBA")
    for etapa in receita:
        if not isinstance(etapa,dict) or set(etapa)!={"op","valor"}:
            raise ValueError("Operação inválida.")
        op,v=etapa["op"],etapa["valor"]
        if not isinstance(op,str) or op not in OPERADORES or type(v) not in (float,int):
            raise ValueError("Operador ou valor inválido.")
        lo,hi,fn=OPERADORES[op]
        if not lo<=v<=hi or not math.isfinite(v):
            raise ValueError("Parâmetro fora dos limites.")
        alpha=out.getchannel("A")
        out=fn(out.convert("RGB")).enhance(v).convert("RGBA")
        out.putalpha(alpha)
    return out

def erro(a,b):
    if a.size!=b.size:
        raise ValueError("Referências devem ter as mesmas dimensões e estar alinhadas.")
    return sum(ImageStat.Stat(ImageChops.difference(a.convert("RGB"),b.convert("RGB"))).mean)/3/255

def calibrar(original, alvo):
    if original.size!=alvo.size:
        raise ValueError("Use um par alinhado de mesma dimensão.")
    if original.getchannel("A").tobytes()!=alvo.getchannel("A").tobytes():
        raise ValueError("A calibração inicial não aprende mudanças de transparência.")
    a,b=original.copy(),alvo.copy()
    a.thumbnail((256,256));b.thumbnail((256,256))
    baseline=erro(a,b)
    candidatos=[[]]
    for op,values in {"brilho":[.6,.8,1.15,1.3,1.5,1.8],
                      "contraste":[.6,.8,1.2,1.4,1.6,1.8],
                      "saturacao":[0,.5,.8,1.2,1.5,2],
                      "nitidez":[0,.5,1.3,1.6,2]}.items():
        candidatos.extend([[{"op":op,"valor":v}] for v in values])
    scores=[(erro(aplicar(a,r),b),r) for r in candidatos]
    scores.sort(key=lambda x:x[0]+.001*len(x[1]))
    # Combina os quatro melhores operadores com todos os candidatos de um passo.
    extras=[r+s for _,r in scores[:4] if r for s in candidatos[1:] if r[0]["op"]!=s[0]["op"]]
    scores.extend((erro(aplicar(a,r),b),r) for r in extras)
    best,receita=min(scores,key=lambda x:x[0]+.001*len(x[1]))
    full=erro(aplicar(original,receita),alvo)
    full_base=erro(original,alvo)
    return {"receita":receita,"erro_base":full_base,"erro_final":full,
            "candidatos":len(scores),"melhorou":bool(receita and full+0.002<full_base),
            "validacao":"ajuste_no_par_de_calibracao; nao demonstra generalizacao"}
