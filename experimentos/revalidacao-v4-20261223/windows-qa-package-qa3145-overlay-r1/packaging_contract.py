"""FOTON V4 QA packaging contract; no image processing, network or installation."""
import hashlib,json,re
from pathlib import Path

VERSION='4.0.0-qa.314.5'
EXE='FotonStudioV4QA314.exe'
APP_ID='4387B9A1-6D2B-4D7F-AFF0-31491FB80BA1'
SOURCE_COMMIT='064e5c0a713e95a29875364ef281c51104ce3e21'
SOURCE_MANIFEST_SHA='ad0048e8679bf5e81ef037df2c8d66c0e5ece6faef980bc331f4bec9c17620bf'
GENERATOR_SHA='e0a4128d1436e3a68235c3066e97291bc1b5a7cf309b3d7dfbabb90d4cb5b94b'
PROFILE='cv2-fallback-qa314-local'
OVERLAY_COMMIT='3fdd30955b016e23b736e219041bd1bd6ce67939'
OVERLAY_MANIFEST_SHA='c5478f5be9ca7009f0cd276970cb488d93d677571a602675155d83a5967e7827'
PRIOR_PACKAGE_COMMIT='897fd88d5b25dcefcb3a471dd6d46d8faaa5a9fa'
EXPECTED_ASSETS={'app/studio_web/index.html': {'sha256': '3baa4c912d7f19402fa21626d4dc3ea419105a63bdbadbf68f90e5b059723c4f', 'bytes': 1695}, 'app/studio_web/style.css': {'sha256': '2d49c55bbe505ce0d1ca03db79f9440c1ed0c51ed0d74970067e23d20e2d0dca', 'bytes': 9386}, 'app/studio_web/studio.js': {'sha256': 'e11aa9b2f1a48988d3a498591a7c01b72fd6fa3ac83cf8049c1822da9d64b8b1', 'bytes': 18561}, 'app/studio_web/icone.svg': {'sha256': '8a33b2ac99fb078476e3740100dc45c8b64c5cca0cd780ff74297ff4a68ad2ed', 'bytes': 604}, 'app/studio_web/fixture.png': {'sha256': '4ce5bd5f5810c94a5f2e831ffe29212aba81e251092ae64963b366a3da9a7757', 'bytes': 6113}, 'app/studio_web/reference.png': {'sha256': 'adaf8ff5d3f0680b8f314478c37d09808c5bd05807e3bf0167c0baa90c383d20', 'bytes': 7575}, 'app/studio_web/artifact.png': {'sha256': '62cfaff16974e9889d187fc6fea3055b7a02ed4e95442864e9768174c1096511', 'bytes': 9427}, 'identidade_visual/logo.png': {'sha256': '05e91b3d5cb611c9e414a146e319d6d9fa211260bed0ab4d068cae2c8b6c2f0a', 'bytes': 17454}, 'identidade_visual/app.ico': {'sha256': 'e9608de9b4e6947aaf0974625a3b51057d401d029ac4233a38061d3b5aa5c6e0', 'bytes': 38997}}
OVERLAY_FILES={'app/studio_web/index.html': {'replacement': 'index.html', 'old': {'sha256': '8c39a9753b10d36592184226f984a38c492f78349ab64612402629e9a5513109', 'bytes': 1478}, 'new': {'sha256': '3baa4c912d7f19402fa21626d4dc3ea419105a63bdbadbf68f90e5b059723c4f', 'bytes': 1695}}, 'app/studio_web/studio.js': {'replacement': 'studio.js', 'old': {'sha256': '41756d649b3cc25b66a005d3dbfa43d802b4f048b3f40a9cb8b61c23d008852f', 'bytes': 16709}, 'new': {'sha256': 'e11aa9b2f1a48988d3a498591a7c01b72fd6fa3ac83cf8049c1822da9d64b8b1', 'bytes': 18561}}, 'app/studio_web/style.css': {'replacement': 'style.css', 'old': {'sha256': '835f2930c3d026ba14ba9119e4c2b05f466b40edb1b98e4a67a0d36bd7268ae1', 'bytes': 8646}, 'new': {'sha256': '2d49c55bbe505ce0d1ca03db79f9440c1ed0c51ed0d74970067e23d20e2d0dca', 'bytes': 9386}}}
REUSED_ASSETS={'app/studio_web/fixture.png': {'sha256': '4ce5bd5f5810c94a5f2e831ffe29212aba81e251092ae64963b366a3da9a7757', 'bytes': 6113}, 'app/studio_web/reference.png': {'sha256': 'adaf8ff5d3f0680b8f314478c37d09808c5bd05807e3bf0167c0baa90c383d20', 'bytes': 7575}, 'app/studio_web/artifact.png': {'sha256': '62cfaff16974e9889d187fc6fea3055b7a02ed4e95442864e9768174c1096511', 'bytes': 9427}, 'identidade_visual/logo.png': {'sha256': '05e91b3d5cb611c9e414a146e319d6d9fa211260bed0ab4d068cae2c8b6c2f0a', 'bytes': 17454}, 'identidade_visual/app.ico': {'sha256': 'e9608de9b4e6947aaf0974625a3b51057d401d029ac4233a38061d3b5aa5c6e0', 'bytes': 38997}}

DIST_VERSIONS={'Pillow':'12.3.0','numpy':'2.5.5','opencv-python-headless':'4.14.0.94','pyinstaller':'6.22.3','pyinstaller-hooks-contrib':'2026.11','altgraph':'0.17.5','pefile':'2024.8.26','pywin32-ctypes':'0.2.3','packaging':'26.3','setuptools':'84.2.1'}
IMPORT_VERSIONS={'PIL':'12.3.0','numpy':'2.5.5','cv2':'4.14.0'}
WEB=('index.html','style.css','studio.js','icone.svg','fixture.png','reference.png','artifact.png')
ASSETS=tuple('app/studio_web/'+n for n in WEB)+('identidade_visual/logo.png','identidade_visual/app.ico')
FIXTURE_RECEIPTS={
 'fixture.png':'7b819b3ad8474272e8a5d7a5011c23bdbac7f6ef03ad3ff9a0ce2afd5f37a6b0',
 'reference.png':'c3b6c80754fccbdb0868a0ebfbbe130b9e87e885f88633c1b8b62ed3121f9aa1',
 'artifact.png':'390cdcb859cca5092508e50fcca75ce95b772eda34f177b8e61429502dc89998'}
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def file(root,rel):
 root=Path(root).resolve();p=root/rel
 if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):raise ValueError('Arquivo pinado ausente/inválido: '+rel)
 return p
def verify_source(source,manifest,generator):
 if sha(manifest)!=SOURCE_MANIFEST_SHA or sha(generator)!=GENERATOR_SHA:raise ValueError('Manifesto/gerador não coincide com candidato pinado')
 m=json.loads(Path(manifest).read_text(encoding='utf8'))
 if m.get('schema')!='foton.v4.source-only-reconciliation/1' or m.get('file_count')!=33 or len(m.get('source',[]))!=33:raise ValueError('Manifesto de fonte inválido')
 rows=m['source'];seen=set()
 for row in rows:
  rel=row['path']
  if not re.fullmatch(r'(app|ferramentas|tests)/[A-Za-z0-9_./-]+',rel) or '..' in Path(rel).parts or rel in seen:raise ValueError('Caminho de fonte inválido')
  seen.add(rel);p=file(source,rel)
  if sha(p)!=row['sha256']:raise ValueError('Fonte alterada: '+rel)
 return rows
def check_record(p,expected):
 if p.stat().st_size!=expected['bytes'] or sha(p)!=expected['sha256']:raise ValueError('Asset bytes/hash divergente')
def verify_overlay(source,overlay,manifest):
 if sha(manifest)!=OVERLAY_MANIFEST_SHA:raise ValueError('Manifesto overlay alterado')
 m=json.loads(Path(manifest).read_bytes())
 if (m.get('schema')!='foton.v4.qa3145.overlay/1' or m.get('version')!=VERSION or m.get('application_id')!=APP_ID or
     m.get('base_source_commit')!=SOURCE_COMMIT or m.get('base_manifest_sha256')!=SOURCE_MANIFEST_SHA or m.get('generator_sha256')!=GENERATOR_SHA or
     m.get('overlay_commit')!=OVERLAY_COMMIT or m.get('prior_package_commit')!=PRIOR_PACKAGE_COMMIT or
     m.get('replace')!=OVERLAY_FILES or m.get('reuse_assets')!=REUSED_ASSETS or m.get('final_assets')!=EXPECTED_ASSETS):raise ValueError('Contrato overlay incompatível')
 for rel,row in OVERLAY_FILES.items():
  check_record(file(source,rel),row['old'])
  check_record(file(overlay,row['replacement']),row['new'])
 return m
def verify_reused_assets(root):
 for rel,row in REUSED_ASSETS.items():check_record(file(root,rel),row)
 return REUSED_ASSETS
def assets(root):
 return {rel:{'sha256':sha(p),'bytes':p.stat().st_size} for rel in ASSETS for p in [file(root,rel)] if p.stat().st_size>0}
def bundle_record(root):
 a=assets(root)
 if a!=EXPECTED_ASSETS:raise ValueError('Asset ausente ou divergente do manifesto QA314.5')
 return {'schema':'foton.v4.qa-bundle/1','version':VERSION,'profile':PROFILE,'application_id':APP_ID,'source_commit':SOURCE_COMMIT,'source_manifest_sha256':SOURCE_MANIFEST_SHA,'overlay_commit':OVERLAY_COMMIT,'overlay_manifest_sha256':OVERLAY_MANIFEST_SHA,'prior_package_commit':PRIOR_PACKAGE_COMMIT,'fixture_generator_sha256':GENERATOR_SHA,'dependencies':IMPORT_VERSIONS,'assets':a,'production':False}
def verify_bundle(root,record):
 expected=bundle_record(root)
 if record!=expected:raise ValueError('Manifesto/bytes do bundle divergentes')
 return expected
def verify_prior_assets(path):
 return {n:{'sha256':sha(file(path,n)),'matches_prior_receipt':sha(file(path,n))==h} for n,h in FIXTURE_RECEIPTS.items()}
def pe_machine(path):
 # Structural PE check on actual compiler output, not execution nor signature verification.
 p=Path(path)
 if not p.is_file() or p.is_symlink() or p.stat().st_size<65536:raise ValueError('Executável ausente/pequeno')
 with p.open('rb') as f:
  if f.read(2)!=b'MZ':raise ValueError('Não é executável PE')
  f.seek(0x3c);off=int.from_bytes(f.read(4),'little')
  if off<64 or off>min(p.stat().st_size-26,16*1024*1024):raise ValueError('Cabeçalho PE inválido')
  f.seek(off)
  if f.read(4)!=b'PE\0\0':raise ValueError('Assinatura PE inválida')
  machine=int.from_bytes(f.read(2),'little')
  f.seek(off+24);magic=int.from_bytes(f.read(2),'little')
  if (machine,magic) not in ((0x8664,0x20b),(0x14c,0x10b)):raise ValueError('Arquitetura PE incompatível')
 return {0x8664:'x64',0x14c:'x86'}[machine]
