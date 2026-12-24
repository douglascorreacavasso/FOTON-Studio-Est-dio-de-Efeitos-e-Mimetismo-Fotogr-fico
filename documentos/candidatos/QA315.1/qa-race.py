import os,sys,time,subprocess,hashlib,json,io,base64,re,socket
from pathlib import Path
import psutil,numpy as np
from PIL import Image,ImageCms,ImageDraw
from playwright.sync_api import sync_playwright
r=Path(__file__).resolve().parent;out=r/'qa-race-exe';out.mkdir(exist_ok=False)
exe=r/'dist/FotonStudioV4QA315/FotonStudioV4QA315.exe'
sha=lambda b:hashlib.sha256(b).hexdigest()
hashfile=lambda p:sha(p.read_bytes())
proof=json.loads((r/'build-proof.json').read_bytes());assert hashfile(exe)==proof['exe_sha256']
stage=r/'stage'; assets=json.loads((stage/'bundle-manifest.json').read_bytes())['assets']
for n,v in assets.items():assert hashfile(exe.parent/'_internal'/n)==v['sha256']
installed=Path(os.environ['LOCALAPPDATA'])/'Programs/FotonStudio/FotonStudio.exe'
old_inst=hashfile(installed)
C={};D={};errors=[];blocked=[];events=[];downloads=[];fail=None;port=None;child=None
check=lambda n,v,d=None:(C.__setitem__(n,bool(v)),D.__setitem__(n,d))
assert psutil.virtual_memory().available/2**30>=10
proc=psutil.Process();proc.cpu_affinity(proc.cpu_affinity()[-2:]);proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
started=time.monotonic();minram=99
def floor():
 global minram
 minram=min(minram,psutil.virtual_memory().available/2**30)
 if minram<8 or time.monotonic()-started>200:raise RuntimeError('resource guard')
# independent new fixture, no private photo and no original image generation for user.
im=Image.new('RGB',(144,108),'#345b89');d=ImageDraw.Draw(im);d.rectangle((5,9,47,78),fill='#e49c41');d.ellipse((70,20,135,94),fill='#35b7a0');src=out/'source.png';im.save(src)
ref=out/'ref.png';Image.fromarray(np.flip(np.asarray(im),axis=1).copy()).save(ref)
alt=out/'alt.png';Image.new('RGB',(101,83),(12,72,127)).save(alt)
palette=np.zeros((19,23,4),dtype=np.uint8);yy,xx=np.indices((19,23));palette[:,:,0]=(xx*17+yy*9)%256;palette[:,:,1]=(xx*7+yy*23)%256;palette[:,:,2]=(xx*29+yy*3)%256;palette[:,:,3]=(xx*11+yy*13)%256
pi=Image.fromarray(palette);color=out/'color.png';pi.save(color,icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
adobe=Path(r'C:\Program Files (x86)\Common Files\Adobe\Color\Profiles')
p3=adobe/'Recommended/image-P3.icc'; gamma=adobe/'DCIP3_D65.icc';pq=adobe/'HDR_P3_D65_ST2084.icc';srgb=Path(r'C:\Windows\System32\spool\drivers\color\sRGB Color Space Profile.icm')
assert hashfile(p3)=='033dcba0e8609e96a2de6a992210b77ef85d1c7d534cb5aab977ed87d7beb4d2'
bad=out/'invalid.icc';bad.write_bytes(b'malformed');oversize=out/'oversized.icc';oversize.write_bytes(b'\0'*4000001)
inputs={p:hashfile(p) for p in [src,ref,alt,color,p3,gamma,pq,srgb,bad,oversize]}
env=os.environ.copy();env.update({'TEMP':str(out),'TMP':str(out),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1','OPENCV_FOR_THREADS_NUM':'1'})
si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
def decode(s):return Image.open(io.BytesIO(base64.b64decode(s.split(',',1)[1]))).convert('RGBA')
with (out/'server.log').open('xb') as f:
 try:
  child=subprocess.Popen([str(exe),'--no-browser'],cwd=out,env=env,stdout=f,stderr=subprocess.STDOUT,startupinfo=si,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  psutil.Process(child.pid).cpu_affinity(proc.cpu_affinity())
  while not port:
   floor()
   if child.poll() is not None:raise RuntimeError('exe exited')
   m=re.search(rb'http://127\.0\.0\.1:(\d+)',(out/'server.log').read_bytes())
   if m:port=int(m[1]);break
   time.sleep(.1)
  url=f'http://127.0.0.1:{port}'
  with sync_playwright() as pw:
   ctx=pw.chromium.launch_persistent_context(str(out/'edge'),executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True,chromium_sandbox=True,viewport={'width':1440,'height':900},accept_downloads=True,args=['--disable-gpu','--disable-background-networking','--disable-sync','--no-first-run','--disable-default-apps','--disable-component-update','--no-default-browser-check'])
   try:
    ctx.route('**/*',lambda q:q.continue_() if q.request.url.startswith(url+'/') else (blocked.append(1),q.abort())[1])
    page=ctx.pages[0];page.set_default_timeout(8000)
    page.on('pageerror',lambda e:errors.append(str(e)[:100]));page.on('download',lambda d:downloads.append(d));page.on('response',lambda e:events.append(e.status) if e.url.endswith('/api/process') else None)
    page.goto(url);page.wait_for_selector('.compare')
    def msg(s):page.wait_for_function('(s)=>document.querySelector("#message").textContent.includes(s)',arg=s);floor()
    def mode(m):page.locator('[data-mode='+m+']').click();page.wait_for_selector('#inspector h2')
    def execute(a):
     with page.expect_response(lambda e:e.url.endswith('/api/process')) as ev:page.locator('[data-action='+a+']').click()
     response=ev.value;body=response.json()
     if response.status==200:msg('conclu')
     return response.status,body
    def project(n):
     with page.expect_download() as ev:page.locator('#project').click()
     p=out/(n+'.json');ev.value.save_as(p);return json.loads(p.read_bytes())
    page.locator('#file').set_input_files(src);msg('Imagem importada')
    page.locator('#reference').set_input_files(ref);msg('Refer')
    orig=sha(im.convert('RGBA').tobytes())
    for m,a in [('clone','style'),('edit','edit'),('clean','clean'),('optic','optic')]:
     mode(m)
     if m=='edit':page.locator('[data-key=exposure]').fill('0.5')
     if m=='clean':page.locator('[data-action=noise]').click();page.locator('#consent').check()
     if m=='optic':page.locator('#aligned').check()
     status,b=execute(a);j=project('module-'+m)
     check('module_'+m,status==200 and decode(b['image']).size==im.size and sha(decode(j['original']).tobytes())==orig and sha(decode(j['result']).tobytes())==sha(decode(b['image']).tobytes()),status)
     if m=='optic':check('optic_metrics_edges_hist',len(b['hist'])==3 and all(sum(h)==144*108 for h in b['hist']) and 'metrics' in b and b['metrics']['ssim']<=1 and page.locator('#metrics').inner_text().find('par alinhado')>=0)
    # Reference import invalidates previous alignment & plot.
    page.locator('#reference').set_input_files(alt);msg('Refer')
    check('new_reference_invalidates',not page.locator('#aligned').is_checked() and page.locator('#metrics').inner_text().find('aguardando')>=0 and page.locator('figure').last.locator('img').count()==0)
    status,b=execute('optic');check('different_dimensions_no_metrics',status==200 and 'metrics' not in b)
    # Batch produces independent files, retains session project.
    before=project('pre-batch');n=len(downloads);k=len(events)
    page.locator('#batch').set_input_files([src,alt]);msg('Lote conclu')
    check('batch_native_outputs',len(downloads)-n==2 and events[k:]==[200,200])
    check('batch_session_preserved',project('post-batch')==before)
    # Independent delayed response test: real backend runs, but browser release waits until user changes reference/mode.
    page.locator('#reference').set_input_files(ref);msg('Refer')
    page.locator('#aligned').check()
    held=[]; page.route('**/api/process',lambda q:held.append(q))
    page.locator('[data-action=optic]').click()
    page.wait_for_timeout(150);assert len(held)==1
    mode('clone');mode('optic')
    page.locator('#reference').set_input_files(alt);msg('Refer')
    # Browser route still holds old request; fetch real backend response for old pair, then release.
    rsp=held[0].fetch();body=rsp.json();check('old_pair_real_backend_metrics',rsp.status==200 and 'metrics' in body)
    held[0].fulfill(response=rsp);page.wait_for_timeout(300)
    check('delayed_old_pair_discarded',not page.locator('#aligned').is_checked() and page.locator('figure').last.locator('img').count()==0 and 'aguardando' in page.locator('#metrics').inner_text())
    page.unroute('**/api/process')
    status,body=execute('optic');check('new_pair_after_race_runs',status==200 and 'metrics' not in body)
   finally:ctx.close()
 except Exception as e:
  fail=type(e).__name__;D['exception']=str(e)[:300]
 finally:
  if child is not None and child.poll() is None:child.terminate();child.wait(timeout=10)
  if port:
   with socket.socket() as s:s.settimeout(.5);check('owned_port_closed',s.connect_ex(('127.0.0.1',port))!=0)
check('no_js_errors',not errors,errors);check('input_hashes_preserved',all(hashfile(p)==h for p,h in inputs.items()));check('installed_exe_preserved',hashfile(installed)==old_inst)
check('bundle_assets_preserved',all(hashfile(exe.parent/'_internal'/n)==v['sha256'] for n,v in assets.items()))
result={'schema':'foton.qa315.actual-exe-integration/1','exe_sha256':proof['exe_sha256'],'checks':C,'details':D,'passed':sum(C.values()),'total':len(C),'failure':fail,'minimum_ram_gib':minram,'elapsed_seconds':time.monotonic()-started,'external_attempts_blocked':len(blocked),'scope':'Actual compiled Windows EXE, real loopback Edge, no private photos, no physical mobile/monitor or artistic approval'}
(out/'proof.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps({'passed':result['passed'],'total':result['total'],'failure':fail,'failed':[k for k,v in C.items()if not v],'exception':D.get('exception')},ensure_ascii=False))

