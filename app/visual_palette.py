"""MOTRIZ local palette diagnostics, opaque pixels only; read-only photo preview."""
from collections import Counter
from . import motriz_harmonia, motriz_estilo
from .effects import MAX_PIXELS
from PIL import Image
PROFILES=('livre','neon_futuro','luxo_real','natureza','pastel','retro','glitch')

def extract(im):
    if im.width*im.height>MAX_PIXELS:
        raise ValueError('Imagem grande demais')
    # No resampling across transparent edges; bounded uniform sample.
    nx=min(im.width,32768,max(1,int((32768*im.width/im.height)**0.5)))
    ny=min(im.height,max(1,32768//nx))
    rgba=im if im.mode=='RGBA' else im.convert('RGBA')
    pix=rgba.load()
    samples=[pix[x,y][:3] for y in ((2*i+1)*im.height//(2*ny) for i in range(ny))
             for x in ((2*j+1)*im.width//(2*nx) for j in range(nx)) if pix[x,y][3]==255]
    if not samples:
        raise ValueError('Nenhum pixel opaco na amostra')
    sample=Image.new('RGB',(len(samples),1))
    sample.putdata(samples)
    q=sample.quantize(colors=min(8,len(set(samples))),method=Image.Quantize.MEDIANCUT)
    palette=q.getpalette()
    counts=Counter(q.getdata())
    out=[{'cor':'#'+''.join(f'{n:02X}' for n in palette[3*i:3*i+3]),
          'peso':v/len(samples)} for i,v in sorted(counts.items(),key=lambda p:(-p[1],p[0]))]
    return out,len(samples),[nx,ny]

def analyze(im,estilo='livre'):
    if estilo not in PROFILES:raise ValueError('Perfil inválido')
    cols,n,grid=extract(im)
    colors=[c['cor'] for c in cols]
    # Image dominant colour is only a hypothetical graphic-design background, not
    # evidence of actual text or regions in the photograph.
    r=motriz_harmonia.executar({'dados':{'cores':cols,'fundo':colors[0]}})
    if 'resultado' not in r:raise ValueError(r.get('erro','motor'))
    plane=r['resultado']
    cands=[{'id':'amostra_da_imagem','cores':colors,'fundo':colors[0]}]
    for v in plane['variantes']:
        cands.append({'id':v['modo'],'cores':v['cores'],'fundo':v['papeis']['fundo']})
    e=motriz_estilo.executar({'dados':{'estilo':estilo,'candidatos':cands,'exigir_texto':False}})
    if 'resultado' not in e:raise ValueError(e.get('erro','motor'))
    return {'schema':'foton.motriz-paleta/v1','amostra_opaca':n,'grade_amostra':grid,
            'paleta':cols,'harmonia':plane,'direcao':e['resultado'],
            'premissa':'sRGB presumido; paleta aproximada, apenas pixels opacos; fundo hipotético; variantes de paleta, não de pixels; contraste não certifica texto na fotografia; sem alteração ou aprendizado.'}
