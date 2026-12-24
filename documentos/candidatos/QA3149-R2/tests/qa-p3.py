from pathlib import Path
import os,sys,time,subprocess,hashlib,json,io,base64,re,socket,struct
import numpy as np,psutil
from PIL import Image,ImageCms,ImageDraw
from playwright.sync_api import sync_playwright
r=Path(__file__).resolve().parent;out=r/'proof-p3';out.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
hashfile=lambda p:sha(p.read_bytes())
snap=lambda path:{str(p.relative_to(path)):hashfile(p) for p in path.rglob('*') if p.is_file()}
before=snap(r/'app')
assert before['studio_web\\studio.js']=='14c6ede2d6df3e85da1ca780c942f80275f1a9a2106d71149d083d74a5bffd27'
if 'FOTON_BACKEND_SHA' in os.environ:assert before['studio.py']==os.environ['FOTON_BACKEND_SHA']
else:assert before['studio.py']=='298d99ddcc363f2dc6ee05607bc97ec59bfe38fefb97a4a3ae06cb9a9615cf60'
adobe=Path(r'C:\Program Files (x86)\Common Files\Adobe\Color\Profiles')
p3=adobe/'Recommended/image-P3.icc';gamma=adobe/'DCIP3_D65.icc';pq=adobe/'HDR_P3_D65_ST2084.icc';srgb=Path(r'C:\Windows\System32\spool\drivers\color\sRGB Color Space Profile.icm')
assert hashfile(p3)=='033dcba0e8609e96a2de6a992210b77ef85d1c7d534cb5aab977ed87d7beb4d2'
profile_before={p.name:hashfile(p) for p in [p3,gamma,pq,srgb]}
C={};D={};errors=[];blocks=[];downloads=[];events=[];failure=None;port=None;child=None
def check(n,b,d=None):C[n]=bool(b);D[n]=d
# Independent ICC tag inspection: inverse chromatic adaptation reveals actual D65 primaries.
def p3_shape(raw):
 u32=lambda x,i:struct.unpack_from('>I',x,i)[0]
 fix=lambda x,i:struct.unpack_from('>i',x,i)[0]/65536
 ts={raw[132+i*12:136+i*12].decode():(u32(raw,136+i*12),u32(raw,140+i*12)) for i in range(u32(raw,128))}
 def tag(k):o,n=ts[k];return raw[o:o+n]
 def fixed(b):return [fix(b,i) for i in range(8,len(b),4)]
 mat=np.column_stack([fixed(tag(k)) for k in ['rXYZ','gXYZ','bXYZ']]);chad=np.array(fixed(tag('chad'))).reshape(3,3)
 d65=np.linalg.solve(chad,mat);cols=d65/d65.sum(axis=0);white=d65.sum(axis=1);white/=white.sum()
 trc=tag('rTRC');assert trc[:4]==b'para' and struct.unpack_from('>H',trc,8)[0]==3 and trc==tag('gTRC')==tag('bTRC')
 coeff=np.array([fix(trc,i) for i in range(12,len(trc),4)])
 expect=np.array([[.68,.265,.15],[.32,.69,.06]])
 return {'primaries_xy':cols[:2].tolist(),'white_xy':white[:2].tolist(),'trc':coeff.tolist(),'max_primary_error':float(np.max(abs(cols[:2]-expect))),'max_trc_error':float(np.max(abs(coeff-[2.4,1/1.055,.055/1.055,1/12.92,.04045]))),'max_white_error':float(np.max(abs(white[:2]-[.3127,.3290])))}
meta=p3_shape(p3.read_bytes());check('installed_p3_colorimetry_srgb_trc',meta['max_primary_error']<.001 and meta['max_white_error']<.001 and meta['max_trc_error']<.0001,meta)
for profile in [p3,gamma,pq,srgb]:
 prof=ImageCms.getOpenProfile(str(profile));D['profile_'+profile.name]={'name':ImageCms.getProfileName(prof).strip(),'copyright':ImageCms.getProfileCopyright(prof).strip(),'sha256':hashfile(profile)}
# Authored synthetic RGB patch palette including varied alpha; no real photos.
palette=[(0,0,0,255),(255,255,255,255),(255,0,0,255),(0,255,0,255),(0,0,255,255),(128,128,128,128),(255,128,0,200),(12,35,240,0),(35,190,140,100),(64,128,192,255),(240,211,17,255),(170,52,130,50)]
im=Image.new('RGBA',(48,36));draw=ImageDraw.Draw(im)
for i,col in enumerate(palette):
 x=(i%4)*12;y=(i//4)*12;draw.rectangle((x,y,x+11,y+11),fill=col)
src=out/'synthetic-srgb.png';im.save(src,icc_profile=srgb.read_bytes());src_hash=hashfile(src)
bad=out/'not-a-profile.icc';bad.write_bytes(b'not an ICC profile. Synthetic malformed input.');bad_hash=hashfile(bad)
large=out/'oversize-not-profile.icc';large.write_bytes(b'INVALID'+bytes(3_999_997));large_hash=hashfile(large)
assert psutil.virtual_memory().available/2**30>=10
proc=psutil.Process();proc.cpu_affinity(proc.cpu_affinity()[-1:]);proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
start=time.monotonic();minram=99
def floor():
 global minram
 minram=min(minram,psutil.virtual_memory().available/2**30)
 if minram<8 or time.monotonic()-start>100:raise RuntimeError('resource guard')
env={k:v for k,v in os.environ.items()if k.lower() in {'systemroot','windir','path','localappdata','appdata','userprofile','programfiles','programfiles(x86)','programw6432','pathext','comspec','homedrive','homepath','programdata','systemdrive','username','computername','processor_architecture','number_of_processors','os'}}
env.update({'TEMP':str(out),'TMP':str(out),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'})
si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
with (out/'server.log').open('xb') as log:
 try:
  child=subprocess.Popen([sys.executable,'-m','app.studio','--no-browser'],cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT,startupinfo=si,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  psutil.Process(child.pid).cpu_affinity(proc.cpu_affinity())
  while port is None:
   floor();m=re.search(rb'http://127\.0\.0\.1:(\d+)',(out/'server.log').read_bytes())
   if child.poll() is not None:raise RuntimeError('server exit')
   if m:port=int(m.group(1))
   else:time.sleep(.1)
  url='http://127.0.0.1:'+str(port)
  with sync_playwright() as pw:
   ctx=pw.chromium.launch_persistent_context(str(out/'own-edge'),executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True,chromium_sandbox=True,viewport={'width':1440,'height':900},accept_downloads=True,args=['--disable-gpu','--disable-background-networking','--disable-sync','--no-first-run','--disable-default-apps','--disable-component-update','--no-default-browser-check'])
   try:
    ctx.route('**/*',lambda rr:rr.continue_() if rr.request.url.startswith(url+'/') else (blocks.append(1),rr.abort())[1])
    page=ctx.pages[0];page.set_default_timeout(10000)
    page.on('pageerror',lambda e:errors.append(type(e).__name__))
    page.on('download',lambda d:downloads.append(d))
    page.on('response',lambda e:events.append(e.status) if e.url.endswith('/api/process') else None)
    page.on('requestfailed',lambda e:events.append('failed') if e.url.endswith('/api/process') else None)
    page.goto(url);page.wait_for_selector('.compare')
    page.locator('#file').set_input_files(src);page.wait_for_function("document.querySelector('#message').textContent.includes('Imagem importada')")
    def project(name):
     with page.expect_download() as ev:page.locator('#project').click()
     f=out/name;ev.value.save_as(f);return f,json.loads(f.read_text(encoding='utf8'))
    _,initial=project('before-project.json')
    def send(path):
     n=len(events);k=len(downloads);page.locator('#profileFile').set_input_files(path)
     until=time.monotonic()+8
     while len(events)==n and time.monotonic()<until:page.wait_for_timeout(50)
     if len(events)==n:raise RuntimeError('no native response')
     if events[n]==200:
      while len(downloads)==k and time.monotonic()<until:page.wait_for_timeout(50)
     else:page.wait_for_timeout(150)
     floor();return events[n],downloads[k:]
    status,dl=send(p3);check('valid_p3_http_download',status==200 and len(dl)==1,status)
    if status!=200 or len(dl)!=1:raise RuntimeError('valid P3 did not convert')
    png=out/'valid-local-p3.png';dl[0].save_as(png)
    with Image.open(png) as o:
     o.load();actual=np.asarray(o.convert('RGBA'),dtype=np.int16);icc=o.info.get('icc_profile')
     check('valid_output_profile_exact_dimensions_alpha',icc==p3.read_bytes() and o.size==im.size and np.array_equal(actual[:,:,3],np.asarray(im)[:,:,3]),{'output_icc_sha256':sha(icc or b''),'output_size':o.size,'alpha_exact':np.array_equal(actual[:,:,3],np.asarray(im)[:,:,3])})
    # Reference local trusted direct LittleCMS transform (not FOTON code), plus independent analytical standard primaries/matrices.
    prof_in=ImageCms.getOpenProfile(str(srgb));prof_dst=ImageCms.getOpenProfile(str(p3));standard=ImageCms.createProfile('sRGB')
    ref=ImageCms.profileToProfile(im.convert('RGB'),prof_in,standard,outputMode='RGB',renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
    ref=ImageCms.profileToProfile(ref,standard,prof_dst,outputMode='RGB',renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
    err=np.abs(actual[:,:,:3]-np.asarray(ref,dtype=np.int16))
    check('lcms_reference_exact',int(err.max())==0,{'max_channel_error':int(err.max()),'mean_error':float(err.mean())})
    rgb=np.asarray(im.convert('RGB'),dtype=float)/255
    linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    M_s=np.array([[.4123907993,.3575843394,.1804807884],[.2126390059,.7151686788,.0721923154],[.0193308187,.1191947798,.9505321522]])
    M_p=np.array([[.4865709486,.2656676932,.1982172852],[.2289745641,.6917385218,.0792869141],[0,.0451133819,1.043944369]])
    target=np.clip(linear@M_s.T@np.linalg.inv(M_p).T,0,1)
    ref_math=np.rint(255*np.where(target<=.0031308,12.92*target,1.055*target**(1/2.4)-.055)).astype(np.int16)
    err2=np.abs(actual[:,:,:3]-ref_math)
    check('independent_matrix_reference_within_2_levels',int(err2.max())<=2,{'max_channel_error':int(err2.max()),'mean_error':float(err2.mean()),'samples_actual':[actual[(i//4)*12,(i%4)*12,:3].tolist() for i in range(len(palette))],'samples_math':[ref_math[(i//4)*12,(i%4)*12].tolist() for i in range(len(palette))]})
    # Real installed non-Display-P3 profiles must not be accepted merely due to P3 name.
    for label,path in [('gamma26',gamma),('pq',pq),('malformed',bad),('srgb',srgb),('oversized',large)]:
     status,dl=send(path);check('reject_'+label,status==400 and len(dl)==0,{'status':status,'download_count':len(dl),'message':page.locator('#message').inner_text()})
    _,after=project('after-project.json')
    check('original_and_preview_project_unchanged',initial==after and hashfile(src)==src_hash and hashfile(bad)==bad_hash and hashfile(large)==large_hash)
   finally:ctx.close()
 except Exception as exc:failure=type(exc).__name__;D['exception']=str(exc)[:240]
 finally:
  if child is not None and child.poll() is None:child.terminate();child.wait(timeout=10)
  if port:
   with socket.socket() as s:s.settimeout(.5);check('owned_port_closed',s.connect_ex(('127.0.0.1',port))!=0)
check('installed_profiles_unchanged',{p.name:hashfile(p) for p in [p3,gamma,pq,srgb]}==profile_before)
check('source_assets_unchanged',snap(r/'app')==before);check('no_page_errors',not errors,errors)
result={'schema':'foton.qa3149.p3-native-icc/1','source_hashes':before,'checks':C,'details':D,'passed':sum(C.values()),'total':len(C),'failure':failure,'external_attempts_blocked':len(blocks),'minimum_ram_gib':minram,'elapsed_s':time.monotonic()-start,'profile_note':'Locally installed Adobe image P3 ICC verified colorimetric Display P3 equivalents (not Apple profile). No redistribution of ICC bytes or embedded-profile PNG. Source installed Windows sRGB. Local actual FOTON entrypoint + synthetic palette; trusted LittleCMS direct comparison and independent standard primary matrix math.'}
(out/'proof-sanitized.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(result,ensure_ascii=False))
