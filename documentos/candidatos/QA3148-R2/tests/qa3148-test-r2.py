import os,sys,time,subprocess,hashlib,json,io,base64,re,socket,math
from pathlib import Path
import psutil
from PIL import Image,ImageDraw,ImageCms,ImageChops
from playwright.sync_api import sync_playwright
r=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
hashfile=lambda p:sha(p.read_bytes())
assert hashfile(r/'app/studio_web/studio.js') in ('8dd46a8e542df7f42f2009be8459e8a9cf0e205aeef4579b9c89fb470331dbfd',os.environ.get('FOTON_CANDIDATE_JS',''))
snap=lambda folder:{str(p.relative_to(folder)):hashfile(p) for p in sorted(folder.rglob('*')) if p.is_file()}
before=snap(r/'app');out=r/'proof-optics-batch-r2-retry';out.mkdir(exist_ok=False)
assert psutil.virtual_memory().available/2**30>=10
proc=psutil.Process();proc.cpu_affinity(proc.cpu_affinity()[-1:]);proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
started=time.monotonic();minram=99
def floor():
 global minram
 minram=min(minram,psutil.virtual_memory().available/2**30)
 if minram<8 or time.monotonic()-started>100:raise RuntimeError('resource guard')
def make(name,size,kind,alpha=False):
 im=Image.new('RGBA' if alpha else 'RGB',size,(25+kind*30,65,105,100) if alpha else (25+kind*30,65,105));d=ImageDraw.Draw(im);w,h=size
 d.rectangle((5,7,w//2,h-10),fill=(210,40+kind*20,35,200) if alpha else (210,40+kind*20,35))
 d.ellipse((w//2,8,w-8,h-5),fill=(40,190,95,200) if alpha else (40,190,95))
 p=out/name;im.save(p);return p
src=make('source.png',(128,96),1);ref=make('reference.png',(128,96),2);alt=make('alternate.png',(97,85),3);invalid=make('alpha-invalid.png',(92,80),4,True)
icc=out/'srgb.icc';icc.write_bytes(ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
input_hashes={p.name:hashfile(p) for p in [src,ref,alt,invalid,icc]}
C={};D={};responses=[];errors=[];blocked=[];downloads=[];captures={};result={}
def check(n,ok,detail=None):C[n]=bool(ok);D[n]=detail
def decode(data):return Image.open(io.BytesIO(base64.b64decode(data.split(',',1)[1]))).convert('RGBA')
def pixels(data):return sha(decode(data).tobytes())
def data_sha(data):return sha(data.encode())
env={k:v for k,v in os.environ.items()if k.lower() in {'systemroot','windir','path','localappdata','appdata','userprofile','programfiles','programfiles(x86)','programw6432','pathext','comspec','homedrive','homepath','programdata','systemdrive','username','computername','processor_architecture','number_of_processors','os'}}
env.update({'TEMP':str(out),'TMP':str(out),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1','OPENCV_FOR_THREADS_NUM':'1'})
si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
port=None;failure=None;child=None
with (out/'server-private.log').open('xb') as log:
 try:
  child=subprocess.Popen([sys.executable,'-m','app.studio','--no-browser'],cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT,startupinfo=si,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  psutil.Process(child.pid).cpu_affinity(proc.cpu_affinity())
  while not port:
   floor();m=re.search(rb'http://127\.0\.0\.1:(\d+)',(out/'server-private.log').read_bytes())
   if child.poll() is not None:raise RuntimeError('server exit')
   if m:port=int(m.group(1))
   else:time.sleep(.1)
  url='http://127.0.0.1:'+str(port)
  with sync_playwright() as pw:
   ctx=pw.chromium.launch_persistent_context(str(out/'own-edge'),executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True,chromium_sandbox=True,viewport={'width':1440,'height':900},accept_downloads=True,args=['--disable-gpu','--disable-background-networking','--disable-sync','--no-first-run','--disable-default-apps','--disable-component-update','--no-default-browser-check'])
   try:
    ctx.route('**/*',lambda rr:rr.continue_() if rr.request.url.startswith(url+'/') else (blocked.append(1),rr.abort())[1])
    page=ctx.pages[0];page.set_default_timeout(10000)
    page.on('pageerror',lambda e:errors.append(type(e).__name__))
    page.on('download',lambda e:downloads.append(e))
    page.on('response',lambda e: responses.append((e.status,e.url.endswith('/api/process'))) if '/api/process' in e.url else None)
    page.goto(url);page.wait_for_selector('#message');page.wait_for_selector('.compare')
    def msg(s):page.wait_for_function('(s)=>document.querySelector("#message").textContent.includes(s)',arg=s);floor()
    def capture(name):
     p=out/(name+'.png');page.screenshot(path=str(p),animations='disabled');captures[name]=hashfile(p)
    def project(name):
     with page.expect_download() as ev:page.locator('#project').click()
     p=out/name;ev.value.save_as(p);return p,json.loads(p.read_text(encoding='utf8'))
    def analyze(aligned):
     page.locator('#aligned').set_checked(aligned)
     with page.expect_response(lambda e:e.url.endswith('/api/process')) as ev:page.locator('[data-action=optic]').click()
     resp=ev.value;j=resp.json();msg('conclu')
     return resp.status,j
    page.locator('#reference').set_input_files(alt);msg('Refer')
    page.locator('[data-mode=optic]').click()
    check('new_reference_needs_explicit_alignment',not page.locator('#aligned').is_checked())
    page.locator('#file').set_input_files(src);msg('Imagem importada')
    page.locator('#reference').set_input_files(ref);msg('Refer')
    page.locator('[data-mode=optic]').click()
    # Primary aligned genuine native processing.
    code,j=analyze(True);metrics=j.get('metrics',{});im=decode(j['image']);edges=decode(j['edges'])
    check('aligned_http_finite_metrics',code==200 and -1<=metrics.get('ssim',-99)<=1 and 0<=metrics.get('delta_e_2000_medio',-1)<=100 and bool(metrics.get('motor')),metrics)
    check('aligned_native_edges_histogram',[im.size,edges.size]==[(128,96),(128,96)] and len(j['hist'])==3 and all(len(x)==256 and sum(x)==128*96 for x in j['hist']) and edges.convert('L').getextrema()==(0,255),{'hist_sums':[sum(x) for x in j['hist']],'edge_extrema':edges.convert('L').getextrema()})
    check('output_changed_original',sha(im.tobytes())!=sha(Image.open(src).convert('RGBA').tobytes()))
    check('aligned_checkbox_preserved',page.locator('#aligned').is_checked(),page.locator('#aligned').is_checked())
    check('metrics_ui_correspond',f"{metrics['ssim']:.4f}" in page.locator('#metrics').inner_text(),page.locator('#metrics').inner_text())
    beforeproj,job=project('aligned-project.json')
    check('project_records_original_ref_result',pixels(job['original'])==sha(Image.open(src).convert('RGBA').tobytes()) and pixels(job['reference'])==sha(Image.open(ref).convert('RGBA').tobytes()) and pixels(job['result'])==sha(im.tobytes()) and job['mode']=='optic')
    capture('aligned-optics')
    # Batch through file chooser with transparent rejection, preserve visible project.
    d0=len(downloads);r0=len(responses);page.locator('#batch').set_input_files([src,alt,invalid]);msg('Lote conclu')
    # Download count can lag UI; wait for expected outputs, not arbitrary larger count.
    until=time.monotonic()+5
    while len(downloads)<d0+2 and time.monotonic()<until:page.wait_for_timeout(50)
    bds=downloads[d0:];files=[]
    for i,d in enumerate(bds):
     p=out/('batch-'+str(i)+'-'+d.suggested_filename);d.save_as(p);bim=Image.open(p)
     files.append({'name':d.suggested_filename,'size':list(bim.size),'sha256':hashfile(p)})
    D['batch_files']=files
    check('batch_two_good_one_rejected',len(bds)==2 and sorted(x['size'] for x in files)==[[97,85],[128,96]] and '2/3' in page.locator('#message').inner_text() and [x[0] for x in responses[r0:]]==[200,200,400],responses[r0:])
    _,after=project('postbatch-project.json');check('batch_project_unchanged',after==job)
    # Fresh new original must not retain old edge map/histogram for wrong image.
    page.locator('#file').set_input_files(alt);msg('Imagem importada')
    check('new_import_no_stale_edge',page.locator('figure').last.locator('img').count()==0,page.locator('figure').last.inner_text())
    # Deliberately mismatched reference, no aligned claim.
    code,j2=analyze(False);check('unaligned_no_metrics',code==200 and 'metrics' not in j2 and decode(j2['image']).size==(97,85),page.locator('#metrics').inner_text())
    # Restore old project within an already-used context; stale second analysis should be absent, not displayed as first.
    page.locator('#projectFile').set_input_files(beforeproj);msg('Projeto restaurado')
    _,reopened=project('reopened-project.json')
    keys=['original','reference','result','mask','params','history','recipe','mode'];check('reopen_exact_pixels_and_params',all(reopened[k]==job[k] for k in keys))
    edge=page.locator('figure').last.locator('img')
    check('reopen_no_unrelated_edge',edge.count()==0 or pixels(edge.get_attribute('src'))==sha(edges.tobytes()),{'current_edges':edge.count()})
    capture('project-reopen')
    # ICC rejects synthetic sRGB as P3, never fabricates conversion.
    d0=len(downloads);page.locator('#profileFile').set_input_files(icc);msg('Display P3')
    check('icc_wrong_profile_rejected',len(downloads)==d0 and responses[-1][0]==400,page.locator('#message').inner_text())
   finally:ctx.close()
 except Exception as e:failure=type(e).__name__;D['exception']=str(e)[:200]
 finally:
  if child is not None and child.poll() is None:child.terminate();child.wait(timeout=10)
  if port:
   with socket.socket() as s:s.settimeout(.5);check('owned_port_closed',s.connect_ex(('127.0.0.1',port))!=0)
  check('source_assets_unchanged',snap(r/'app')==before)
  check('input_hashes_unchanged',all(hashfile(out/n)==h for n,h in input_hashes.items()))
  check('no_page_errors',not errors,errors)
  result={'schema':'foton.qa3148.optics-batch-native/1','asset_js_sha256':before['studio_web\\studio.js'],'backend_sha256':before['studio.py'],'checks':C,'details':D,'captures':captures,'passed':sum(C.values()),'total':len(C),'failure_type':failure,'http_process_statuses':[x[0] for x in responses],'input_hashes':input_hashes,'external_attempts_blocked':len(blocked),'minimum_available_ram_gib':minram,'elapsed_s':time.monotonic()-started,'native_entry':'python -m app.studio --no-browser, actual isolated loopback UI','no_install_or_gpu':True}
  (out/'proof-sanitized.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(result,ensure_ascii=False))
