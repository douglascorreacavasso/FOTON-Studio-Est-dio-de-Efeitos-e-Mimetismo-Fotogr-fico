"""Candidate-specific pure build/preflight; no dependency installs, CI, setup execution, updater."""
import argparse,importlib,importlib.metadata,importlib.util,json,os,platform,shutil,subprocess,sys
from pathlib import Path
from packaging_contract import *

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
def deps():
 out={}
 for mod,want in DIST_VERSIONS.items():
  try:seen=importlib.metadata.version(mod)
  except importlib.metadata.PackageNotFoundError:seen=None
  out[mod]={'expected':want,'actual':seen,'exact':seen==want}
 return out
def inspect(source,manifest,generator,overlay,overlay_manifest,prior_assets=None):
 rows=verify_source(source,manifest,generator)
 verify_overlay(source,overlay,overlay_manifest)
 if prior_assets is not None:verify_reused_assets(prior_assets)
 return {'schema':'foton.v4.qa-packaging-preflight/1','source_commit':SOURCE_COMMIT,'source_verified':len(rows),'overlay_commit':OVERLAY_COMMIT,'overlay_manifest_sha256':OVERLAY_MANIFEST_SHA,'overlay_verified':len(OVERLAY_FILES),'prior_assets_verified':len(REUSED_ASSETS) if prior_assets is not None else 0,'ready_assets':prior_assets is not None,'platform':sys.platform,'architecture':platform.machine(),'python':platform.python_version(),'windows_x64_python314':sys.platform=='win32' and platform.machine().lower() in ('amd64','x86_64') and sys.version_info[:3]==(3,14,3) and sys.maxsize>2**32,'dependencies':deps(),'build_performed':False}
def run(args,cwd,timeout):
 subprocess.run([str(v) for v in args],cwd=cwd,timeout=timeout,check=True,shell=False)
def stage_source(src,manifest,generator,overlay,overlay_manifest,prior_assets,stage):
 rows=verify_source(src,manifest,generator)
 verify_overlay(src,overlay,overlay_manifest)
 verify_reused_assets(prior_assets)
 stage.mkdir(parents=False,exist_ok=False)
 for row in rows:
  p=stage/row['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file(src,row['path']),p)
  if sha(p)!=row['sha256']:raise ValueError('Cópia base divergente')
 for rel,row in OVERLAY_FILES.items():
  p=stage/rel;shutil.copyfile(file(overlay,row['replacement']),p);check_record(p,row['new'])
 for rel,row in REUSED_ASSETS.items():
  p=stage/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file(prior_assets,rel),p);check_record(p,row)
 for f in ('launcher.py','packaging_contract.py'):shutil.copyfile(HERE/f,stage/f)
 record=bundle_record(stage)
 (stage/'bundle-manifest.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
 verify_bundle(stage,record)
 return record
def inno_text(template,payload,icon,output):
 s=Path(template).read_text(encoding='utf8')
 for name,path in (('PAYLOAD',payload),('ICON',icon),('OUTPUT',output)):
  value=str(Path(path).resolve())
  if any(c in value for c in ('"','\r','\n','{','}')):raise ValueError('Caminho de empacotamento inválido')
  token='@'+name+'@'
  if s.count(token)!=1:raise ValueError('Template inválido')
  s=s.replace(token,value)
 if re.search(r'@[A-Z]+@',s):raise ValueError('Template incompleto')
 return s
def build(args):
 report=inspect(args.source,args.manifest,args.generator,args.overlay,args.overlay_manifest,args.prior_assets)
 if not report['windows_x64_python314']:raise RuntimeError('Build requer Windows x64 e CPython 3.14.3 por escolha de perfil reproduzível.')
 if not all(v['exact'] for v in report['dependencies'].values()):raise RuntimeError('Dependências diretas exatas ausentes. Nenhuma instalação automática.')
 if args.prior_assets is None:raise ValueError('Ativos QA314.1 comprovados obrigatórios; sem regeneração')
 # Validate effective imports, not merely duplicate distribution metadata.
 for name,want in {**IMPORT_VERSIONS,'PyInstaller':'6.22.3','packaging':'26.3'}.items():
  mod=importlib.import_module(name)
  if getattr(mod,'__version__',None)!=want:raise RuntimeError('Effective import mismatch: '+name)
 from packaging.requirements import Requirement
 for dist in DIST_VERSIONS:
  for raw in importlib.metadata.requires(dist) or []:
   q=Requirement(raw)
   if (not q.marker or q.marker.evaluate({'extra':''})) and importlib.metadata.version(q.name) not in q.specifier:raise RuntimeError('Transitive mismatch: '+q.name)
 if args.output is None or not args.output.is_absolute() or args.output.exists() or not args.output.parent.is_dir():raise ValueError('Output novo e absoluto obrigatório')
 if args.iscc is None or not args.iscc.is_absolute() or not re.fullmatch(r'[0-9a-f]{64}',args.iscc_sha256 or '') or sha(args.iscc)!=args.iscc_sha256 or pe_machine(args.iscc) not in ('x86','x64'):raise ValueError('ISCC local previamente validado e SHA256 obrigatório')
 stage=args.output/'stage';args.output.mkdir(parents=False,exist_ok=False)
 record=stage_source(args.source,args.manifest,args.generator,args.overlay,args.overlay_manifest,args.prior_assets,stage)
 # PyInstaller Windows onedir only, no shell; exclude optional unhomologated backends.
 dist=args.output/'dist';work=args.output/'work'
 cmd=[sys.executable,'-m','PyInstaller','--clean','--noconfirm','--onedir','--console','--name',Path(EXE).stem,'--distpath',dist,'--workpath',work,'--specpath',args.output,'--icon',stage/'identidade_visual/app.ico','--add-data',str(stage/'app/studio_web')+os.pathsep+'app/studio_web','--add-data',str(stage/'identidade_visual')+os.pathsep+'identidade_visual','--add-data',str(stage/'bundle-manifest.json')+os.pathsep+'.','--hidden-import','cv2','--exclude-module','skimage','--exclude-module','pyvips','--exclude-module','PySide6',stage/'launcher.py']
 run(cmd,stage,900)
 payload=dist/Path(EXE).stem;exe=payload/EXE
 if pe_machine(exe)!='x64':raise RuntimeError('Binário de aplicativo não é Windows x64')
 p=subprocess.run([str(exe),'--self-check'],cwd=payload,capture_output=True,text=True,timeout=60,check=True,shell=False)
 selfcheck=json.loads(p.stdout)
 if selfcheck.get('schema')!='foton.v4.qa-selfcheck/1' or selfcheck.get('ok') is not True or selfcheck.get('version')!=VERSION or selfcheck.get('dependencies')!=IMPORT_VERSIONS or selfcheck.get('assets')!=len(ASSETS) or selfcheck.get('skimage_optional_available') is not False:raise RuntimeError('Self-check real do executável não cumpriu contrato')
 out=args.output/'setup';out.mkdir();iss=args.output/'FotonStudioV4QA314.iss';iss.write_text(inno_text(HERE/'setup.iss.template',payload,stage/'identidade_visual/app.ico',out),encoding='utf-8-sig')
 run([args.iscc,iss],args.output,900)
 setup=out/'FotonStudioV4QA314-4.0.0-qa.314.2-Setup.exe';machine=pe_machine(setup)
 environment=sorted((d.metadata['Name'],d.version) for d in importlib.metadata.distributions() if d.metadata['Name'])
 receipt={'schema':'foton.v4.qa-windows-build/1','version':VERSION,'source_commit':SOURCE_COMMIT,'overlay_commit':OVERLAY_COMMIT,'overlay_manifest_sha256':OVERLAY_MANIFEST_SHA,'prior_package_commit':PRIOR_PACKAGE_COMMIT,'app_id':APP_ID,'profile':PROFILE,'platform':report,'selfcheck':selfcheck,'bundle':record,'app_exe':{'sha256':sha(exe),'bytes':exe.stat().st_size,'machine':'x64'},'setup':{'sha256':sha(setup),'bytes':setup.stat().st_size,'machine':machine},'iscc_sha256':args.iscc_sha256,'build_environment':environment,'installer_executed':False,'production':False}
 (args.output/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
 return receipt
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['inspect','build'])
 p.add_argument('--source',type=Path,default=BASE/'fonte');p.add_argument('--manifest',type=Path,default=BASE/'manifesto-fonte.json');p.add_argument('--generator',type=Path,default=BASE/'qa-fixtures-r1/gerar_fixtures_qa.py')
 p.add_argument('--overlay',type=Path,default=BASE/'visual-divider-source-r1/candidate');p.add_argument('--overlay-manifest',type=Path,default=HERE/'overlay-manifest.json');p.add_argument('--prior-assets',type=Path)
 p.add_argument('--output',type=Path);p.add_argument('--iscc',type=Path);p.add_argument('--iscc-sha256')
 a=p.parse_args()
 try:print(json.dumps(inspect(a.source,a.manifest,a.generator,a.overlay,a.overlay_manifest,a.prior_assets) if a.mode=='inspect' else build(a),indent=2));return 0
 except (ValueError,RuntimeError,ImportError,KeyError,TypeError,OSError,subprocess.SubprocessError) as e:print(json.dumps({'ok':False,'state':'blocked_or_failed','reason':str(e)}));return 2
if __name__=='__main__':raise SystemExit(main())
