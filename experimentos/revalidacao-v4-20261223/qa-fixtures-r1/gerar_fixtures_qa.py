#!/usr/bin/env python3
"""Generate NEW synthetic QA charts for the isolated FOTON V4 source.
No old fixture reconstruction, external files, photos or device ICC profiles.
"""
import argparse,hashlib,io,json,math,os
from pathlib import Path
from PIL import Image,ImageDraw,PngImagePlugin,__version__ as PIL_VERSION
W,H=320,240
PIN={
 'app/studio.py':'298d99ddcc363f2dc6ee05607bc97ec59bfe38fefb97a4a3ae06cb9a9615cf60',
 'app/studio_web/studio.js':'41756d649b3cc25b66a005d3dbfa43d802b4f048b3f40a9cb8b61c23d008852f',
 'app/studio_web/index.html':'8c39a9753b10d36592184226f984a38c492f78349ab64612402629e9a5513109',
 'app/studio_web/style.css':'835f2930c3d026ba14ba9119e4c2b05f466b40edb1b98e4a67a0d36bd7268ae1'}
NAMES=('fixture.png','reference.png','artifact.png')
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im,role):
    meta=PngImagePlugin.PngInfo()
    meta.add_text('Description','FOTON V4 new synthetic QA chart; '+role+'; no photographs or old fixture reproduction')
    buf=io.BytesIO();im.save(buf,format='PNG',pnginfo=meta,compress_level=9);return buf.getvalue()
def images():
    # Integer gradients and explicit geometric patches, strictly within a safe RGB range.
    b=bytearray()
    for y in range(H):
        for x in range(W):
            b.extend((32+(150*x)//(W-1),40+(130*y)//(H-1),42+(120*((x+y)%240))//239))
    im=Image.frombytes('RGB',(W,H),bytes(b));d=ImageDraw.Draw(im)
    d.rectangle((12,12,307,42),fill=(34,44,55),outline=(196,218,215),width=2)
    d.text((23,20),'FOTON QA SINTETICO NOVO',fill=(218,218,218))
    palette=[(200,70,60),(68,178,94),(61,110,200),(208,180,70),(64,184,186),(175,84,181)]
    for i,c in enumerate(palette):
        x=16+i*48;d.rectangle((x,60,x+39,100),fill=c,outline=(34,44,55),width=2)
    for j in range(4):
        for i in range(8):
            x=20+i*15;y=122+j*15;v=55 if (i+j)%2 else 195
            d.rectangle((x,y,x+14,y+14),fill=(v,v,v))
    d.ellipse((174,116,266,193),fill=(74,120,188),outline=(210,210,210),width=3)
    d.line((193,167,219,136,246,169),fill=(218,218,218),width=4)
    d.rectangle((12,211,307,228),fill=(40,50,60))
    d.text((19,213),'CHART GERADO - SEM FOTO',fill=(216,216,216))
    raw=im.tobytes();ref=bytearray();art=bytearray()
    for y in range(H):
        for x in range(W):
            i=(y*W+x)*3;r,g,b=raw[i:i+3]
            ref.extend((min(255,(r*9)//10+14),min(255,(g*11)//10+4),min(255,(b*8)//10+22)))
            # Known authored visual interference: 12 cycles across horizontal axis.
            offset=round(18*math.sin(2*math.pi*12*x/W))
            art.extend((r+offset,g+offset,b+offset))
    return {'fixture.png':png(im,'base geometric gradient'),'reference.png':png(Image.frombytes('RGB',(W,H),bytes(ref)),'aligned reference color transform'),'artifact.png':png(Image.frombytes('RGB',(W,H),bytes(art)),'known 12-cycle synthetic horizontal interference')}
def verify_source(source):
    p=Path(source).resolve(strict=True)
    if not p.is_dir():raise ValueError('Expected source directory')
    for rel,h in PIN.items():
        f=p/rel
        if f.is_symlink() or not f.is_file() or sha(f.read_bytes())!=h:raise ValueError('Pinned V4 source mismatch: '+rel)
    web=p/'app'/'studio_web'
    if web.is_symlink() or not web.is_dir() or web.resolve()!=web:raise ValueError('Invalid web directory')
    return web
def materialize(source):
    web=verify_source(source)
    for n in NAMES:
        if (web/n).exists() or (web/n).is_symlink():raise FileExistsError('Fixture already exists; no overwrite: '+n)
    data=images();created=[]
    try:
        for n in NAMES:
            f=web/n
            with f.open('xb') as out:
                created.append(f);out.write(data[n]);out.flush();os.fsync(out.fileno())
        for n in NAMES:
            if sha((web/n).read_bytes())!=sha(data[n]):raise RuntimeError('Fixture write mismatch')
    except BaseException:
        # Only paths this invocation created exclusively, never preexisting files.
        for f in created:f.unlink(missing_ok=True)
        raise
    return {'schema':'foton.synthetic-fixtures/1','width':W,'height':H,'mode':'RGB','pillow':PIL_VERSION,'files':{n:{'sha256':sha(data[n]),'bytes':len(data[n])} for n in NAMES},'new_authored_fixture':True,'old_fixture_reconstructed':False}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True,help='Fresh, isolated, pinned V4 source directory');a=p.parse_args()
    print(json.dumps(materialize(a.source),indent=2))
