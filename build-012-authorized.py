import pathlib,json,hashlib,psutil,os,subprocess,sys,zipfile,shutil,struct,io,re,time
from PIL import Image
R=pathlib.Path(__file__).parent;O=R/'RELEASE-012';P=O/'dist'/'FotonStudio';V=R/'build-venv312'/'Scripts'/'python.exe';W=R/'wheelhouse312'
assert '--build-authorized' in sys.argv and len(sys.argv)==2
assert not O.exists() and V.is_file() and (R/'PROOF-FOTON-RUNTIME-SOURCE.json').is_file()
assert psutil.virtual_memory().available>=10.5*2**30 and psutil.cpu_percent(1)<55
proc=psutil.Process();proc.cpu_affinity(proc.cpu_affinity()[:1]);proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
O.mkdir();env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONUTF8':'1','FOTON_EXIGIR_VISAO':'1'}
# Wheel provenance/metadata/licences; resolved dependency lock retained for reproducible offline environment.
lic=O/'licenses';lic.mkdir()
wheel={}
for w in sorted(W.glob('*.whl')):
 with zipfile.ZipFile(w) as z:
  meta=next((n for n in z.namelist() if n.endswith('.dist-info/METADATA')),None);assert meta
  text=z.read(meta).decode('utf8',errors='replace');lic_entries=[n for n in z.namelist() if '.dist-info/licenses/' in n and not n.endswith('/') or n.rsplit('/',1)[-1].lower().startswith(('license','copying','notice')) and '.dist-info/' in n and not n.endswith('/')]
  folder=lic/w.name.split('-')[0];folder.mkdir(exist_ok=True)
  for i,n in enumerate(lic_entries):
   (folder/f'{i:03d}-{pathlib.PurePosixPath(n).name}').write_bytes(z.read(n))
  (folder/'METADATA-license.txt').write_text('\n'.join(x for x in text.splitlines() if x.startswith(('Name:','Version:','License:','License-Expression:','License-File:','Classifier: License'))),encoding='utf8')
  wheel[w.name]={'sha256':sha(w),'bytes':w.stat().st_size,'license_files':len(lic_entries)}
(O/'WHEEL-MANIFEST.json').write_text(json.dumps({'official_registry':'https://pypi.org/simple','wheel_sha256':wheel,'lock_sha256':sha(R/'requirements-build-lock.txt')},indent=2),encoding='utf8')
version=O/'version-info.txt';version.write_text("""VSVersionInfo(ffi=FixedFileInfo(filevers=(0,12,0,0),prodvers=(0,12,0,0),mask=0x3f,flags=0x0,OS=0x40004,fileType=0x1,subtype=0x0,date=(0,0)),kids=[StringFileInfo([StringTable('040904B0',[StringStruct('CompanyName','Douglas Correa Cavasso'),StringStruct('FileDescription','FOTON Studio'),StringStruct('FileVersion','0.12.0.0'),StringStruct('InternalName','FotonStudio'),StringStruct('OriginalFilename','FotonStudio.exe'),StringStruct('ProductName','FOTON Studio'),StringStruct('ProductVersion','0.12.0.0')])]),VarFileInfo([VarStruct('Translation',[1033,1200])])])""",encoding='utf8')
def run(cmd,log,timeout=600):
 assert psutil.virtual_memory().available>=10.5*2**30 and psutil.cpu_percent(.7)<55,'guard before stage'
 with log.open('xb') as f:
  p=subprocess.Popen([str(x) for x in cmd],cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
  start=time.time()
  try:
   while p.poll() is None:
    if psutil.virtual_memory().available<10.5*2**30:
     # Guard only stops this candidate child tree; no unrelated processes.
     parent=psutil.Process(p.pid)
     for ch in parent.children(recursive=True):
      try:ch.terminate()
      except psutil.NoSuchProcess:pass
     parent.terminate();raise RuntimeError('build paused on RAM guard; candidate not promoted')
    if time.time()-start>timeout:p.terminate();raise RuntimeError('stage timeout')
    time.sleep(2)
   assert p.returncode==0,(str(log),p.returncode)
  finally:
   if p.poll() is None:p.terminate()
cmd=[V,'-m','PyInstaller','--noconfirm','--clean','--onedir','--contents-directory','.','--windowed','--name','FotonStudio','--distpath',O/'dist','--workpath',O/'work','--specpath',O/'spec','--paths',R,'--icon',R/'identidade_visual'/'app.ico','--version-file',version,'--collect-all','skimage','--add-data',str(R/'identidade_visual')+';identidade_visual','--add-data',str(R/'app'/'cain-r19')+';app/cain-r19','--add-data',str(R/'app'/'cain_runner.cjs')+';app','--add-data',str(R/'app'/'cain-r24')+';app/cain-r24',R/'foton_launcher.py']
run(cmd,O/'PYINSTALLER.log',timeout=900)
assert (P/'FotonStudio.exe').is_file()
shutil.copytree(lic,P/'THIRD_PARTY_LICENSES');shutil.copyfile(O/'WHEEL-MANIFEST.json',P/'THIRD_PARTY_LICENSES'/'WHEEL-MANIFEST.json')
(P/'versao.txt').write_text('0.12.0\n',encoding='utf8')
assert sha(P/'identidade_visual'/'app.ico')==sha(R/'identidade_visual'/'app.ico')
for p in (R/'app'/'cain-r19').rglob('*.js'):assert sha(p)==sha(P/'app'/'cain-r19'/p.relative_to(R/'app'/'cain-r19'))
assert sha(P/'app'/'cain_runner.cjs')==sha(R/'app'/'cain_runner.cjs')
# Actual frozen runtime QA uses output file outside payload; all 5 optics and real CAIN proposals.
env['FOTON_DADOS']=str(O/'QA-RUNTIME-DADOS')
run([P/'FotonStudio.exe','--qa-runtime-file',O/'PROOF-FOTON-FROZEN-RUNTIME.json'],O/'RUNTIME-QA.log',timeout=90)
qa=json.loads((O/'PROOF-FOTON-FROZEN-RUNTIME.json').read_text(encoding='utf8'));assert qa['ok'] and all(qa['five_optical_tests'].values()) and qa['cain_proposals']>=2 and qa['original_unchanged']
run([P/'FotonStudio.exe','--smoke-file',O/'PROOF-FOTON-FROZEN-SMOKE.json'],O/'SMOKE.log',timeout=90)
# Use existing installer generator, standard AppId/profile. Runtime already packaged; no pip calls here.
run([V,R/'ferramentas_instalador'/'gerar_iss.py','--projeto',R,'--payload',P,'--repo','douglascorreacavasso/FOTON-Studio-Est-dio-de-Efeitos-e-Mimetismo-Fotogr-fico','--saida',O/'installer','--iss',O/'FotonStudio011.iss'],O/'GENERATE-ISS.log')
iss=O/'FotonStudio011.iss';s=iss.read_text(encoding='utf-8-sig')
# Don't close any running application silently. Root must preconfirm no FOTON process. Preserve previous task choices.
s=s.replace('CloseApplications=yes','CloseApplications=no');iss.write_text(s,encoding='utf-8-sig')
iscc=pathlib.Path(os.environ['LOCALAPPDATA'])/'Programs/Inno Setup 6/ISCC.exe';run([iscc,iss],O/'ISCC.log',timeout=600)
setups=list((O/'installer').glob('*.exe'));assert len(setups)==1;setup=setups[0]
files={str(x.relative_to(P)).replace('\\','/'):sha(x) for x in P.rglob('*') if x.is_file()};actual={}
for line in (O/'ISCC.log').read_text(encoding='utf-8-sig',errors='replace').splitlines():
 m=re.match(r'\s*Compressing:\s+(.+?)(?:\s+\(\d+ bytes\))?$',line)
 if m:
  x=pathlib.Path(m.group(1).strip())
  if x.is_relative_to(P) and x.is_file():actual[str(x.relative_to(P)).replace('\\','/')]=sha(x)
assert actual==files,(len(actual),len(files),set(files)-set(actual))
# Compare actual Windows icon resource pixels against installed original .ico.
sys.path.append(str(R/'build-venv312'/'Lib'/'site-packages'));import pefile
official=Image.open(R/'identidade_visual'/'app.ico')
def iconcheck(path):
 pe=pefile.PE(str(path));resources={}
 for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
  for r in t.directory.entries:
   for l in r.directory.entries:
    d=l.data.struct;resources[(t.id,r.id,l.id)]=pe.get_data(d.OffsetToData,d.Size)
 groups=[]
 for (typ,group,lang),raw in resources.items():
  if typ!=14:continue
  n=struct.unpack_from('<H',raw,4)[0];sizes=[];ok=True
  for i in range(n):
   w,h,c,z,planes,bpp,sz,rid=struct.unpack_from('<BBBBHHIH',raw,6+i*14);items=[v for (t,r,l),v in resources.items() if t==3 and r==rid];assert items
   ix=Image.open(io.BytesIO(struct.pack('<HHH',0,1,1)+struct.pack('<BBBBHHII',w,h,c,z,planes,bpp,sz,22)+items[0]));size=ix.size;sizes.append(size);ok&=size in official.ico.sizes() and ix.convert('RGBA').tobytes()==official.ico.getimage(size).convert('RGBA').tobytes()
  if ok:groups.append(sizes)
 assert any(set(x)==official.ico.sizes() for x in groups),(path,groups)
 return {'sha':sha(path),'sizes_exact':sorted([list(x) for x in official.ico.sizes()])}
icons={'exe':iconcheck(P/'FotonStudio.exe'),'setup':iconcheck(setup)}
proof={'schema':'foton-012-real-release-candidate','version':'0.12.0','full_source_build':True,'python':'3.12','installer':str(setup),'installer_sha':sha(setup),'installer_bytes':setup.stat().st_size,'payload_files':len(files),'files':files,'icons':icons,'packaged_runtime_qa':qa,'wheel_manifest_sha':sha(O/'WHEEL-MANIFEST.json'),'official_registry':'PyPI','no_live_db_payload':True,'setup_not_run':True,'node_runtime_dependency':'local v24.17.0 tested; absence gracefully abstains'}
(O/'PROOF-FOTON-012-INSTALLER.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps({k:v for k,v in proof.items() if k!='files'},ensure_ascii=True),flush=True)
