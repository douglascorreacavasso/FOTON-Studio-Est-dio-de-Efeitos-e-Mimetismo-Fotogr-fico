"""Transformações ICC via LittleCMS/Pillow. RGB 8 bits, alpha preservado."""
import io,struct,math
from pathlib import Path
from PIL import Image,ImageCms,ImageOps
from .effects import MAX_PIXELS

def srgb():
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()

def _display_p3_tags(data):
    # Conservative matrix/TRC Display P3 subset; reject complex/LUT, malformed,
    # incompatible gamma/PQ, and mislabeled profiles rather than guessing.
    def require(ok):
        if not ok:raise ValueError('Perfil Display P3 incompatível: requer RGB/XYZ D65 P3 e curva sRGB.')
    require(isinstance(data,bytes) and 132<=len(data)<=4_000_000)
    u32=lambda b,i:struct.unpack_from('>I',b,i)[0]
    fix=lambda b,i:struct.unpack_from('>i',b,i)[0]/65536
    require(u32(data,0)==len(data) and data[12:24]==b'mntrRGB XYZ ' and data[36:40]==b'acsp')
    count=u32(data,128);require(1<=count<=128 and 132+12*count<=len(data))
    tags={}
    for i in range(count):
        k=data[132+i*12:136+i*12];o,n=u32(data,136+i*12),u32(data,140+i*12)
        require(k not in tags and o>=132+count*12 and o%4==0 and n>=8 and o+n<=len(data))
        tags[k]=data[o:o+n]
    require(not any(k[:3] in (b'A2B',b'B2A',b'D2B',b'B2D') for k in tags))
    needed=[b'rXYZ',b'gXYZ',b'bXYZ',b'wtpt',b'chad',b'rTRC',b'gTRC',b'bTRC']
    require(all(k in tags for k in needed))
    def xyz(k):
        b=tags[k];require(b[:4]==b'XYZ ' and len(b)==20)
        return [fix(b,i) for i in (8,12,16)]
    cols=[xyz(k) for k in (b'rXYZ',b'gXYZ',b'bXYZ')]
    target=[[.5151,.2412,-.00105],[.2920,.6922,.0419],[.1571,.0666,.7841]]
    require(all(abs(a-b)<.002 for col,ref in zip(cols,target) for a,b in zip(col,ref)))
    white=xyz(b'wtpt')
    require(all(abs(a-b)<.002 for a,b in zip(white,[.9642,1.0,.8249])))
    require(all(abs(sum(col[i] for col in cols)-white[i])<.003 for i in range(3)))
    b=tags[b'chad'];require(b[:4]==b'sf32' and len(b)==44)
    chad=[[fix(b,8+4*(3*i+j)) for j in range(3)] for i in range(3)]
    def solve(mat,vec):
        a=[row[:]+[v] for row,v in zip(mat,vec)]
        for j in range(3):
            i=max(range(j,3),key=lambda i:abs(a[i][j]));require(abs(a[i][j])>1e-8)
            a[i],a[j]=a[j],a[i];d=a[j][j];a[j]=[v/d for v in a[j]]
            for k in range(3):
                if k==j:continue
                d=a[k][j];a[k]=[v-d*w for v,w in zip(a[k],a[j])]
        return [row[-1] for row in a]
    def chroma(v):
        t=sum(v);require(t>0)
        return [v[0]/t,v[1]/t]
    d65=[solve(chad,col) for col in cols]
    for v,xy in zip(d65,[[.68,.32],[.265,.69],[.15,.06]]):
        require(all(abs(a-b)<.001 for a,b in zip(chroma(v),xy)))
    require(all(abs(a-b)<.001 for a,b in zip(chroma([sum(col[i] for col in d65) for i in range(3)]),[.3127,.3290])))
    def curve(b):
        if b[:4]==b'para':
            require(len(b)>=12);kind=struct.unpack_from('>H',b,8)[0];require(kind in (3,4))
            require(len(b)==(32 if kind==3 else 40))
            p=[fix(b,i) for i in range(12,len(b),4)]
            g,a,z,c,d=p[:5];e,f=p[5:] if kind==4 else (0.,0.)
            require(g>0 and a>0 and c>=0 and 0<=d<=1 and a*d+z>=0)
            return lambda x:(a*x+z)**g+e if x>=d else c*x+f
        require(b[:4]==b'curv' and len(b)>=12)
        n=u32(b,8);require(2<=n<=8192 and 12+2*n<=len(b)<=12+2*n+3)
        vals=struct.unpack_from('>'+str(n)+'H',b,12)
        require(all(a<=z for a,z in zip(vals,vals[1:])))
        def interp(x):
            t=x*(n-1);i=min(n-2,int(t));return (vals[i]+(t-i)*(vals[i+1]-vals[i]))/65535
        return interp
    for k in (b'rTRC',b'gTRC',b'bTRC'):
        f=curve(tags[k])
        for x in [i/1024 for i in range(1025)]+[.04045,.04044,.04046]:
            y=f(x);ref=x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
            require(math.isfinite(y) and abs(y-ref)<.001)
    return data

def validar_p3(data):
    try:
        # Reject malformed/oversized container before passing to LittleCMS.
        data=_display_p3_tags(data)
        ImageCms.ImageCmsProfile(io.BytesIO(data))
        return data
    except (OSError,TypeError,ValueError,struct.error,OverflowError,ZeroDivisionError,ImageCms.PyCMSError) as exc:
        raise ValueError('Perfil Display P3 válido requerido: matriz P3 D65 e curva sRGB; gamma/PQ ou perfil complexo incompatível.') from exc

def perfil_p3(path):
    p=Path(path)
    if p.stat().st_size>4_000_000:raise ValueError('Perfil muito grande.')
    return validar_p3(p.read_bytes())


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
