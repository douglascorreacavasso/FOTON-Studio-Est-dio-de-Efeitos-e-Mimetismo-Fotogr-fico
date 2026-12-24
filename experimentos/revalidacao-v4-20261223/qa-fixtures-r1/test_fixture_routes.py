#!/usr/bin/env python3
"""Fresh fixture and actual loopback backend smoke; no browser or old QA replay."""
import argparse,base64,hashlib,io,json,os,re,sys,tempfile,threading,time,urllib.request,urllib.error
from pathlib import Path
# Single CPU on Linux cloud; keep the program unmodified and do not install dependencies.
if hasattr(os,'sched_getaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
from PIL import Image
import numpy as np
from gerar_fixtures_qa import materialize,NAMES,W,H,sha
checks=[]
def ck(n,v):assert v,n;checks.append(n)
def copy_pinned(source,manifest,dest):
    items=json.loads(manifest.read_text(encoding='utf8'))['source'];assert len(items)==33
    for it in items:
        name=it['path']
        assert re.fullmatch(r'(?:app|tests|ferramentas)/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.(?:py|js|html|css|svg)',name)
        p=source/name;assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(source.resolve())
        data=p.read_bytes();assert sha(data)==it['sha256'],name
        out=dest/name;out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f:f.write(data)
    return len(items)
def req(opener,url,method='GET',payload=None,headers=None):
    data=json.dumps(payload).encode() if payload is not None else None
    h={'Content-Type':'application/json'} if data is not None else {}
    h.update(headers or {})
    try:
        with opener.open(urllib.request.Request(url,data=data,headers=h,method=method),timeout=5) as res:
            return res.status,res.headers.get('Content-Type'),res.read(2_000_000)
    except urllib.error.HTTPError as e:return e.code,e.headers.get('Content-Type'),b''
def main():
    a=argparse.ArgumentParser();a.add_argument('--source',type=Path,required=True);a.add_argument('--manifest',type=Path,required=True);a.add_argument('--preview-dir',type=Path);args=a.parse_args()
    start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='foton-v4-fixture-r1-') as td:
        stage=Path(td)/'source';second=Path(td)/'second';stage.mkdir();second.mkdir()
        ck('33 exact source hashes, no media inputs',copy_pinned(args.source,args.manifest,stage)==33 and copy_pinned(args.source,args.manifest,second)==33)
        first=materialize(stage);again=materialize(second)
        ck('new generator deterministic in same runtime',first==again and first['old_fixture_reconstructed'] is False)
        web=stage/'app'/'studio_web'
        before={n:sha((web/n).read_bytes()) for n in NAMES}
        try:materialize(stage);raise AssertionError('Existing assets overwritten')
        except FileExistsError:pass
        ck('generator refuses overwrite and preserves exact bytes',before=={n:sha((web/n).read_bytes()) for n in NAMES})
        arrays={}
        for n in NAMES:
            with Image.open(web/n) as im:
                ck('synthetic RGB chart '+n,im.size==(W,H) and im.mode=='RGB' and 'new synthetic QA chart' in im.info.get('Description',''))
                arrays[n]=np.asarray(im).astype(float)
        ck('three distinct assets',len(set(before.values()))==3)
        delta=arrays['artifact.png']-arrays['fixture.png'];spectrum=abs(np.fft.rfft(delta[0,:,0]));peak=int(np.argmax(spectrum[1:])+1)
        ck('authored interference exactly 12 horizontal cycles',peak==12 and delta.max()<=18 and delta.min()>=-18)
        if args.preview_dir:
            target=args.preview_dir.resolve();assert not target.exists();target.mkdir(parents=True)
            for n in NAMES:
                with (target/n).open('xb') as f:f.write((web/n).read_bytes())
        # Original V4 server module, not a simulation or mocked dependency.
        sys.path.insert(0,str(stage))
        from app import studio
        from http.server import ThreadingHTTPServer
        ck('actual V4 backend imports',studio.WEB.resolve()==web.resolve())
        server=ThreadingHTTPServer(('127.0.0.1',0),studio.Handler)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));url=f'http://127.0.0.1:{server.server_port}'
        routes={}
        try:
            for name in ('/','/index.html','/style.css','/studio.js','/icone.svg',*(f'/{n}' for n in NAMES)):
                code,ctype,body=req(opener,url+name);local=web/('index.html' if name=='/' else name[1:]);ck('HTTP real '+name,code==200 and sha(body)==sha(local.read_bytes()));routes[name]={'status':code,'sha256':sha(body),'bytes':len(body),'content_type':ctype}
            ck('unlisted route denied',req(opener,url+'/outside-qa.txt')[0]==404)
            ck('wrong host rejected',req(opener,url+'/',headers={'Host':'invalid.local'})[0]==403)
            code,ctype,body=req(opener,url+'/api/status');status=json.loads(body);token=status.get('token');ck('actual status and ephemeral token present',code==200 and isinstance(token,str) and len(token)>10)
            engine={n:{'available':x.get('disponivel'),'version':x.get('versao')} for n,x in status['engine'].items()}
            engine['skimage']['fallback_available']=status['engine']['skimage'].get('fallback_disponivel')
            src='data:image/png;base64,'+base64.b64encode((web/'fixture.png').read_bytes()).decode('ascii')
            payload={'action':'edit','image':src,'params':{'exposure':.25}}
            ck('missing token rejected before processing',req(opener,url+'/api/process',method='POST',payload=payload)[0]==403)
            code,ct,body=req(opener,url+'/api/process',method='POST',payload=payload,headers={'X-Foton-Token':token});ck('actual basic edit endpoint accepted new chart',code==200)
            j=json.loads(body);out=base64.b64decode(j['image'].split(',',1)[1])
            with Image.open(io.BytesIO(out)) as im:
                ck('decoded output dimensions preserved and pixels changed',im.size==(W,H) and not np.array_equal(np.asarray(im.convert('RGB')),arrays['fixture.png'].astype('uint8')))
            smoke={'action':'edit exposure .25, distinct new fixture','output_sha256':sha(out),'output_bytes':len(out),'width':W,'height':H}
        finally:
            server.shutdown();server.server_close();worker.join(timeout=5)
            ck('owned server closed',not worker.is_alive())
    report={'checks':checks,'passed':len(checks),'generator':first,'routes':routes,'backend_availability':engine,'smoke':smoke,'wall_seconds':round(time.monotonic()-start,6),'cpu_affinity':len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,'scope':'Fresh authored synthetic charts; actual V4 local route and one basic edit smoke; no browser/UI, P3, FFT, optics, native scikit-image or installer test; no photographs, no external calls.'}
    print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
