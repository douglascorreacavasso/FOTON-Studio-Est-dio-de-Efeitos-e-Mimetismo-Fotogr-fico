import os,sys,json,hashlib,subprocess,time,psutil,importlib.metadata
from pathlib import Path
root=Path(__file__).resolve().parent;stage=root/'stage'
sys.path.insert(0,str(stage))
from packaging_contract import DIST_VERSIONS,IMPORT_VERSIONS,pe_machine
assert sys.version_info[:3]==(3,14,3)
for d,v in DIST_VERSIONS.items():assert importlib.metadata.version(d)==v,(d,importlib.metadata.version(d),v)
for d,v in IMPORT_VERSIONS.items():assert __import__(d).__version__==v
proc=psutil.Process();proc.cpu_affinity(proc.cpu_affinity()[-2:]);proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
assert psutil.virtual_memory().available/2**30>=10
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
installed=Path(os.environ['LOCALAPPDATA'])/'Programs/FotonStudio/FotonStudio.exe';oldhash=sha(installed)
prior=Path(os.environ['FOTON_PRIOR_EXE']);priorhash=sha(prior)
assert priorhash=='29e252e958a4d11dbd3a136974c7c9a335b61bec28ad19bbe42685d9f0dcaa9b'
for n in ('cache','temp','dist','work'): (root/n).mkdir(exist_ok=False)
env=os.environ.copy();env.update({'PYINSTALLER_CONFIG_DIR':str(root/'cache'),'TEMP':str(root/'temp'),'TMP':str(root/'temp'),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'})
cmd=[sys.executable,'-m','PyInstaller','--clean','--noconfirm','--onedir','--console','--name','FotonStudioV4QA315','--distpath',str(root/'dist'),'--workpath',str(root/'work'),'--specpath',str(root),'--icon',str(stage/'identidade_visual/app.ico'),'--add-data',str(stage/'app/studio_web')+os.pathsep+'app/studio_web','--add-data',str(stage/'identidade_visual')+os.pathsep+'identidade_visual','--add-data',str(stage/'bundle-manifest.json')+os.pathsep+'.','--hidden-import','cv2','--exclude-module','skimage','--exclude-module','pyvips','--exclude-module','PySide6',str(stage/'launcher.py')]
minimum=99;started=time.monotonic()
with (root/'build.log').open('xb') as f:
    p=subprocess.Popen(cmd,cwd=stage,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    try:
        while p.poll() is None:
            minimum=min(minimum,psutil.virtual_memory().available/2**30)
            if minimum<8 or time.monotonic()-started>420:raise RuntimeError('resource floor')
            time.sleep(1)
        assert p.returncode==0
    finally:
        if p.poll() is None:
            for x in psutil.Process(p.pid).children(recursive=True):
                try:x.terminate()
                except psutil.Error:pass
            p.terminate();p.wait(10)
exe=root/'dist/FotonStudioV4QA315/FotonStudioV4QA315.exe';assert pe_machine(exe)=='x64'
r=subprocess.run([str(exe),'--self-check'],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=35,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
check=json.loads(r.stdout);assert check['ok'] and check['version']=='4.0.0-qa.315.1' and check['assets']==9 and not check['skimage_optional_available'],check
assert sha(installed)==oldhash and sha(prior)==priorhash
proof={'schema':'foton.qa315.integrated-portable-build/1','exe_sha256':sha(exe),'size':exe.stat().st_size,'machine':'x64','selfcheck':check,'old_install_preserved':True,'prior_candidate_preserved':True,'minimum_ram_gib':minimum,'elapsed':time.monotonic()-started,'no_installer':True,'compiled_backend':{'studio.py':sha(stage/'app/studio.py'),'cor_icc.py':sha(stage/'app/cor_icc.py')}}
(root/'build-proof.json').write_text(json.dumps(proof,indent=2),'utf8');print(json.dumps(proof))

