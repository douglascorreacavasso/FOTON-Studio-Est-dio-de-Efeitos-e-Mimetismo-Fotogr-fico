"""Bancada alternativa: somente loopback; nenhum arquivo pessoal persistido."""
import argparse, base64, io, json, secrets, webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image, ImageOps, ImageEnhance, ImageFilter, ImageDraw, ImageCms
from . import fotografia, visao, cor_icc
import numpy as np

WEB=Path(__file__).parent/'studio_web'
TOKEN=secrets.token_urlsafe(24)

def unpack(s):
    if not isinstance(s,str) or not s.startswith('data:image/') or len(s)>28_000_000: raise ValueError('Imagem inválida ou muito grande')
    with Image.open(io.BytesIO(base64.b64decode(s.split(',',1)[1],validate=True))) as f:
        if f.width*f.height>20_000_000: raise ValueError('Máximo 20 MP')
        f=ImageOps.exif_transpose(f)
        return cor_icc.converter(f.convert('RGBA'),cor_icc.srgb(),f.info.get('icc_profile'))

def pack(im,profile=None):
    buf=io.BytesIO();im.save(buf,'PNG',icc_profile=profile or cor_icc.srgb());return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()

def strength(p,k,default=0): return max(0,min(100,float(p.get(k,default))))/100

def effect(im,ref,p):
    color=int(strength(p,'color')*100);lut=fotografia.receita(fotografia.quantis(im,ref),color)
    out=fotografia.aplicar_lut(im,lut); rgb=out.convert('RGB'); a=im.getchannel('A')
    light=strength(p,'light'); mean=lambda x:np.asarray(x.convert('L')).mean()
    fac=max(.4,min(2,mean(ref)/max(1,mean(im))))
    rgb=ImageEnhance.Brightness(rgb).enhance(1+(fac-1)*light)
    contrast=max(.5,min(1.6,np.asarray(ref.convert('L')).std()/max(1,np.asarray(im.convert('L')).std())))
    rgb=ImageEnhance.Contrast(rgb).enhance(1+(contrast-1)*light)
    grain=strength(p,'grain'); bloom=strength(p,'bloom')
    if grain:
        residual=np.asarray(ref.convert('L'),dtype='float32')-np.asarray(ref.convert('L').filter(ImageFilter.GaussianBlur(1.3)),dtype='float32')
        noise=np.random.default_rng(42).normal(0,min(20,residual.std())*grain,(im.height,im.width,1));rgb=Image.fromarray(np.uint8(np.clip(np.asarray(rgb,dtype=float)+noise,0,255)))
    if bloom:
        bright=rgb.convert('L').point(lambda n:max(0,(n-170)*3)).filter(ImageFilter.GaussianBlur(12))
        rgb=Image.composite(Image.blend(rgb,Image.new('RGB',rgb.size,(255,240,222)),bloom*.32),rgb,bright)
    rgb.putalpha(a);return rgb,lut

def edit(im,p,mask=None):
    rgb=im.convert('RGB')
    values=[('exposure',lambda n:ImageEnhance.Brightness(rgb).enhance(2**n)),('contrast',lambda n:ImageEnhance.Contrast(rgb).enhance(1+n/100)),('sat',lambda n:ImageEnhance.Color(rgb).enhance(1+n/100)),('sharp',lambda n:ImageEnhance.Sharpness(rgb).enhance(1+n/100))]
    for key,fn in values: rgb=fn(max(-1,min(1,float(p.get(key,0)))) if key=='exposure' else max(-100,min(100,float(p.get(key,0)))))
    if mask is not None:rgb=Image.composite(rgb,im.convert('RGB'),mask.convert('L').resize(im.size))
    rgb.putalpha(im.getchannel('A'));return rgb

def process(d):
    action=d['action'];im=unpack(d['image']);p=d.get('params',{});out=im;ret={}
    if action=='style':out,ret['recipe']=effect(im,unpack(d['ref']),p)
    elif action=='edit':out=edit(im,p,unpack(d['mask']).getchannel('A') if d.get('mask') else None)
    elif action=='clean':
        if not d.get('authorized'):raise ValueError('Confirme autorização sobre a imagem.')
        mode=d.get('mode');import cv2
        if mode=='fft':
            if not d.get('fixture') or im.size!=Image.open(WEB/'artifact.png').size or not np.array_equal(np.asarray(im.convert('RGB')),np.asarray(Image.open(WEB/'artifact.png').convert('RGB'))):raise ValueError('FFT de marca somente na demonstração sintética do FOTON; use limpeza de artefatos próprios.')
            # Notch exclusivamente nas frequências da interferência sintética conhecida (12 ciclos X).
            a=np.asarray(im.convert('RGB'),dtype=float);f=np.fft.fft2(a,axes=(0,1));s=strength(p,'fft');f[:,[12,-12],:]*=(1-s);out=Image.fromarray(np.uint8(np.clip(np.fft.ifft2(f,axes=(0,1)).real,0,255))).convert('RGBA')
        elif mode=='inpaint':
            if not d.get('mask'):raise ValueError('Pinte a área própria a restaurar.')
            m=np.asarray(unpack(d['mask']).getchannel('A').resize(im.size));a=np.asarray(im.convert('RGB'));out=Image.fromarray(cv2.inpaint(a,np.uint8(m>0)*255,max(1,min(24,int(p.get('radius',8)))),cv2.INPAINT_TELEA)).convert('RGBA')
        elif mode=='noise':out=visao.reduzir_ruido(im,30)
        elif mode=='jpeg':out=im.filter(ImageFilter.MedianFilter(3))
        else:raise ValueError('Modo inválido')
        out.putalpha(im.getchannel('A'));out=Image.blend(out,ImageEnhance.Contrast(out).enhance(.9),strength(p,'defilter')*.2)
    elif action=='optics':
        ref=unpack(d['ref']);out=visao.realce_local(im,max(.1,min(8,float(p.get('clahe',2)))));out=visao.reduzir_ruido(out,max(1,int(strength(p,'noise')*100)));out=fotografia.aplicar_lut(out,fotografia.receita(fotografia.quantis(im,ref),int(strength(p,'lut')*100)));_,edges=visao.analisar(out);ret['edges']=pack(edges);ret['hist']=fotografia.histograma(out)
        if d.get('aligned') and ref.size==out.size:ret['metrics']=visao.comparar(ref,out)
    elif action=='p3':
        encoded=d['profile']
        if not isinstance(encoded,str) or len(encoded)>5_333_336:raise ValueError('Perfil Display P3 acima do limite de 4 MB.')
        profile=base64.b64decode(encoded,validate=True)
        cor_icc.validar_p3(profile)
        out=cor_icc.converter(im,profile);return {'image':pack(out,profile)}
    else:raise ValueError('Operação não disponível')
    ret['image']=pack(out);return ret

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**k):super().__init__(*a,directory=str(WEB),**k)
    def do_GET(self):
        if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}':self.send_error(403);return
        if self.path=='/api/status':self.reply({'token':TOKEN,'engine':visao.disponibilidade()});return
        if self.path not in ('/','/index.html','/style.css','/studio.js','/fixture.png','/reference.png','/artifact.png','/icone.svg'):self.send_error(404);return
        super().do_GET()
    def reply(self,data,status=200):
        b=json.dumps(data,allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_POST(self):
        if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}' or self.path!='/api/process' or self.headers.get('X-Foton-Token')!=TOKEN or self.headers.get('Origin') not in (None,f'http://127.0.0.1:{self.server.server_port}'):self.reply({'error':'Acesso negado'},403);return
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<80_000_000:raise ValueError('Requisição grande demais')
            self.reply(process(json.loads(self.rfile.read(size))))
        except (ValueError,KeyError,TypeError,RuntimeError,OSError) as e:self.reply({'error':str(e)},400)

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=0);p.add_argument('--no-browser',action='store_true');a=p.parse_args();server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler);url=f'http://127.0.0.1:{server.server_port}';print(url,flush=True)
    if not a.no_browser:webbrowser.open(url)
    server.serve_forever()
if __name__=='__main__':main()
