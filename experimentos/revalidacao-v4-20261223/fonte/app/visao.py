"""Adaptadores opcionais de visão clássica: OpenCV e scikit-image."""
import importlib
from PIL import Image, ImageChops
from .effects import MAX_PIXELS

def disponibilidade():
    result={}
    for name in ("numpy","cv2","skimage"):
        try:
            module=importlib.import_module(name)
            result[name]={"disponivel":True,"versao":module.__version__}
        except (ImportError,OSError) as exc:
            result[name]={"disponivel":False,"motivo":str(exc)}
    result["skimage"]["fallback_disponivel"]=all(result[n]["disponivel"] for n in ("numpy","cv2"))
    return result

def _deps():
    try:
        import numpy as np
        import cv2
    except (ImportError,OSError) as exc:
        raise RuntimeError("NumPy e OpenCV necessarios para habilitar a bancada.") from exc
    try:
        from skimage.metrics import structural_similarity
        from skimage.color import rgb2lab,deltaE_ciede2000
        return np,cv2,structural_similarity,rgb2lab,deltaE_ciede2000,"scikit-image"
    except (ImportError,OSError):
        from .visao_fallback import ssim_rgb8,rgb2lab_d65,delta_e_2000
        return np,cv2,ssim_rgb8,rgb2lab_d65,delta_e_2000,"NumPy/OpenCV fallback"


def _opaca(im):
    if im.width*im.height>MAX_PIXELS:raise ValueError("Imagem acima de 20 MP.")
    im=im.convert("RGBA")
    if im.getchannel("A").getextrema()!=(255,255):
        raise ValueError("Operação óptica atual exige imagem opaca; transparências não são descartadas silenciosamente.")
    return im.convert("RGB")

def _amostra(im):
    im=im.copy();im.thumbnail((1024,1024),Image.Resampling.LANCZOS);return im

def comparar(original,alvo):
    """Métricas em par alinhado opaco; RGB assumido sRGB, sem conversão ICC."""
    a,b=_opaca(original),_opaca(alvo)
    if a.size!=b.size:raise ValueError("Dimensões diferentes. Alinhe o par antes.")
    a,b=_amostra(a),_amostra(b)
    if min(a.size)<7:raise ValueError("Amostra inferior à janela SSIM de 7 pixels.")
    np,cv2,ssim,lab,de,motor=_deps()
    x,y=np.asarray(a),np.asarray(b)
    score=ssim(x,y,data_range=255,channel_axis=-1,win_size=7)
    d=de(lab(x),lab(y))
    gx,gy=(cv2.cvtColor(z,cv2.COLOR_RGB2GRAY) for z in (x,y))
    ex,ey=(cv2.Canny(z,50,150)>0 for z in (gx,gy))
    union=int(np.count_nonzero(ex|ey))
    return {"ssim":float(score),"delta_e_2000_medio":float(d.mean()),
            "delta_e_2000_p95":float(np.percentile(d,95)),
            "iou_bordas":float(np.count_nonzero(ex&ey)/union) if union else None,
            "amostra":list(a.size),"motor":motor,"premissa":"par alinhado, opaco, RGB presumido sRGB; amostra até 1024px"}

def analisar(im):
    np,cv2,*_=_deps()
    a=np.asarray(_amostra(_opaca(im)))
    gray=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    edges=cv2.Canny(gray,50,150)
    lap=cv2.Laplacian(gray,cv2.CV_64F)
    return {"variancia_laplaciano":float(lap.var()),"fracao_bordas":float((edges>0).mean()),
            "amostra":[a.shape[1],a.shape[0]]},Image.fromarray(edges)

def realce_local(im,limite=2.0):
    if type(limite) not in (int,float) or not 0.1<=limite<=8:raise ValueError("Limite CLAHE inválido.")
    np,cv2,*_=_deps();a=np.asarray(_opaca(im))
    lab=cv2.cvtColor(a,cv2.COLOR_RGB2LAB)
    l,aa,bb=cv2.split(lab)
    l=cv2.createCLAHE(clipLimit=float(limite),tileGridSize=(8,8)).apply(l)
    out=cv2.cvtColor(cv2.merge((l,aa,bb)),cv2.COLOR_LAB2RGB)
    return Image.fromarray(out).convert("RGBA")

def reduzir_ruido(im,forca=30):
    if type(forca) is not int or not 1<=forca<=100:raise ValueError("Força inválida.")
    np,cv2,*_=_deps();a=np.asarray(_opaca(im))
    out=cv2.bilateralFilter(a,7,float(forca),float(forca))
    return Image.fromarray(out).convert("RGBA")
