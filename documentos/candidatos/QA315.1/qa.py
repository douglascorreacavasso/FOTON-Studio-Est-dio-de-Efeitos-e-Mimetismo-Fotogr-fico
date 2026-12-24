import os,sys,time,subprocess,hashlib,json,io,base64,re,socket
from pathlib import Path
import psutil,numpy as np
from PIL import Image,ImageCms,ImageDraw
from playwright.sync_api import sync_playwright
r=Path(__file__).resolve().parent;out=r/'qa-integrated-exe';out.mkdir(exist_ok=False)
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
    # Responsive matrix: actual candidate 4 modules � 6 widths, measure and verify primary controls can receive clicks after scrolling.
    for w,h in [(320,720),(390,844),(800,390),(801,900),(1024,768),(1440,900)]:
     page.set_viewport_size({'width':w,'height':h})
     for model,a in [('clone','style'),('edit','edit'),('clean','clean'),('optic','optic')]:
      mode(model);page.evaluate('()=>window.scrollTo(0,0)');page.wait_for_timeout(40)
      dims=page.evaluate("()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,nav:document.querySelectorAll('nav button').length,header:[...document.querySelectorAll('header button')].map(e=>({width:e.getBoundingClientRect().width,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right})),view:document.querySelector('#view').getBoundingClientRect().width})")
      button=page.locator('[data-action='+a+']');button.scroll_into_view_if_needed();box=button.bounding_box()
      hit=button.evaluate("(e)=>{let r=e.getBoundingClientRect();return r.width>0&&r.height>0&&r.left>=-1&&r.right<=innerWidth+1&&r.top>=-1&&r.bottom<=innerHeight+1&&e.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))}")
      check('layout_'+str(w)+'_'+model,dims['scrollWidth']<=w+1 and dims['nav']==4 and len(dims['header'])==5 and all(x['left']>=-1 and x['right']<=w+1 and x['width']>0 for x in dims['header']) and dims['view']>0 and hit,{'geom':dims,'primary':box,'hit':hit})
    # Color gates in compiled app, fresh dense RGB+alpha palette.
    page.set_viewport_size({'width':1440,'height':900});mode('clone');page.locator('#file').set_input_files(color);msg('Imagem importada')
    before=project('pre-p3')
    def send(p):
     n=len(events);k=len(downloads);page.locator('#profileFile').set_input_files(p)
     deadline=time.monotonic()+8
     while len(events)==n and time.monotonic()<deadline:page.wait_for_timeout(50)
     if len(events)==n:raise RuntimeError('ICC response missing')
     if events[n]==200:
      while len(downloads)==k and time.monotonic()<deadline:page.wait_for_timeout(50)
     else:page.wait_for_timeout(150)
     floor();return events[n],downloads[k:]
    status,dl=send(p3);check('p3_valid_http_download',status==200 and len(dl)==1,status)
    if status==200 and len(dl)==1:
     dst=out/'converted-private-local.png';dl[0].save_as(dst)
     with Image.open(dst) as o:
      actual=np.asarray(o.convert('RGBA'),dtype=np.int16);check('p3_dimensions_icc_alpha',o.size==pi.size and o.info.get('icc_profile')==p3.read_bytes() and np.array_equal(actual[:,:,3],palette[:,:,3]))
     direct=ImageCms.profileToProfile(pi.convert('RGB'),ImageCms.createProfile('sRGB'),ImageCms.getOpenProfile(str(p3)),outputMode='RGB',renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
     check('p3_lcms_exact',np.array_equal(actual[:,:,:3],np.asarray(direct,dtype=np.int16)))
     rgb=palette[:,:,:3].astype(float)/255
     lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
     ms=np.array([[.4123907993,.3575843394,.1804807884],[.2126390059,.7151686788,.0721923154],[.0193308187,.1191947798,.9505321522]])
     mp=np.array([[.4865709486,.2656676932,.1982172852],[.2289745641,.6917385218,.0792869141],[0,.0451133819,1.043944369]])
     l=np.clip(lin@ms.T@np.linalg.inv(mp).T,0,1);expected=np.rint(255*np.where(l<=.0031308,12.92*l,1.055*l**(1/2.4)-.055))
     err=float(np.max(abs(actual[:,:,:3]-expected)));check('p3_independent_matrix',err<=2,{'max_levels':err,'pixels':23*19})
    for n,p in [('gamma',gamma),('pq',pq),('srgb',srgb),('malformed',bad),('oversize',oversize)]:
     status,dl=send(p);check('p3_reject_'+n,status==400 and not dl,status)
    check('p3_session_preserved',project('post-p3')==before)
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

