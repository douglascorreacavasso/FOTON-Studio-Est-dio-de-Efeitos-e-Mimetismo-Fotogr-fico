"""FOTON V4 QA packaging contract; no image processing, network or installation."""
import hashlib,json,re
from pathlib import Path

VERSION='4.0.0-qa.314.1'
EXE='FotonStudioV4QA314.exe'
APP_ID='4387B9A1-6D2B-4D7F-AFF0-31491FB80BA1'
SOURCE_COMMIT='064e5c0a713e95a29875364ef281c51104ce3e21'
SOURCE_MANIFEST_SHA='ad0048e8679bf5e81ef037df2c8d66c0e5ece6faef980bc331f4bec9c17620bf'
GENERATOR_SHA='e0a4128d1436e3a68235c3066e97291bc1b5a7cf309b3d7dfbabb90d4cb5b94b'
PROFILE='cv2-fallback-qa314-local'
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
def assets(root):
 return {rel:{'sha256':sha(p),'bytes':p.stat().st_size} for rel in ASSETS for p in [file(root,rel)] if p.stat().st_size>0}
def bundle_record(root):
 a=assets(root)
 if set(a)!=set(ASSETS):raise ValueError('Asset vazio/ausente')
 return {'schema':'foton.v4.qa-bundle/1','version':VERSION,'profile':PROFILE,'application_id':APP_ID,'source_commit':SOURCE_COMMIT,'source_manifest_sha256':SOURCE_MANIFEST_SHA,'fixture_generator_sha256':GENERATOR_SHA,'dependencies':IMPORT_VERSIONS,'assets':a,'production':False}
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
