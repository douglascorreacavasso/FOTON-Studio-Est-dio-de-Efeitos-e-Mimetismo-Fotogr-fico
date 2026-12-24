"""FOTON V4 QA packaging contract; no image processing, network or installation."""
import hashlib,json,re
from pathlib import Path

VERSION='4.0.0-qa.315.1'
EXE='FotonStudioV4QA315.exe'
APP_ID='2BC5BE21-75EE-479F-9DDA-315000202624'
PROFILE='cv2-fallback-qa314-local'
EXPECTED_ASSETS={'app/studio_web/index.html': {'sha256': '3baa4c912d7f19402fa21626d4dc3ea419105a63bdbadbf68f90e5b059723c4f', 'bytes': 1695}, 'app/studio_web/style.css': {'sha256': '28a3a64c9f2c4bb01d596bfe421b986c72185e20658695dfd988a1cd925072f5', 'bytes': 9956}, 'app/studio_web/studio.js': {'sha256': '14c6ede2d6df3e85da1ca780c942f80275f1a9a2106d71149d083d74a5bffd27', 'bytes': 22641}, 'app/studio_web/icone.svg': {'sha256': '8a33b2ac99fb078476e3740100dc45c8b64c5cca0cd780ff74297ff4a68ad2ed', 'bytes': 604}, 'app/studio_web/fixture.png': {'sha256': '4ce5bd5f5810c94a5f2e831ffe29212aba81e251092ae64963b366a3da9a7757', 'bytes': 6113}, 'app/studio_web/reference.png': {'sha256': 'adaf8ff5d3f0680b8f314478c37d09808c5bd05807e3bf0167c0baa90c383d20', 'bytes': 7575}, 'app/studio_web/artifact.png': {'sha256': '62cfaff16974e9889d187fc6fea3055b7a02ed4e95442864e9768174c1096511', 'bytes': 9427}, 'identidade_visual/logo.png': {'sha256': '05e91b3d5cb611c9e414a146e319d6d9fa211260bed0ab4d068cae2c8b6c2f0a', 'bytes': 17454}, 'identidade_visual/app.ico': {'sha256': 'e9608de9b4e6947aaf0974625a3b51057d401d029ac4233a38061d3b5aa5c6e0', 'bytes': 38997}}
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
 if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):raise ValueError('Arquivo pinado ausente/inv�lido: '+rel)
 return p
def assets(root):
 return {rel:{'sha256':sha(p),'bytes':p.stat().st_size} for rel in ASSETS for p in [file(root,rel)] if p.stat().st_size>0}
ASSEMBLY_LINEAGE={'base_source_commit': '064e5c0a713e95a29875364ef281c51104ce3e21', 'base_source_manifest_sha256': 'ad0048e8679bf5e81ef037df2c8d66c0e5ece6faef980bc331f4bec9c17620bf', 'historical_qa3145_overlay_commit': '3fdd30955b016e23b736e219041bd1bd6ce67939', 'historical_qa3145_overlay_manifest_sha256': 'c5478f5be9ca7009f0cd276970cb488d93d677571a602675155d83a5967e7827', 'previous_packaging_commit': '897fd88d5b25dcefcb3a471dd6d46d8faaa5a9fa', 'fixture_generator_sha256': 'e0a4128d1436e3a68235c3066e97291bc1b5a7cf309b3d7dfbabb90d4cb5b94b', 'archives': {'FOTON-QA3147-RAIO-CANDIDATA-EXPERIMENTAL-20261224.zip': 'c935172f8d2f1fcf4733955446fe6c19ffc5f6ad3786b4807c14cc0182bd889e', 'FOTON-QA3148-R2-OPTICA-LOTE-CANDIDATA.zip': '10385eebe454fbe7cf2d3ed385485607da756b023d6541b67a712e66654c5c45', 'FOTON-QA3149-R2-P3-CANDIDATA.zip': '92b953888b26d7240fafff8fe83ad6398157bb3d4da1c1df2267b9dccd55f340'}, 'aditive_commits': ['72fd269eb425bb9a5a3d18357ab1934445d100a4', '5405754ed4ff264b0eb6ce50e4da62a9a96ea4cb'], 'patches': [{'file': 'app/studio_web/studio.js', 'before_sha': '8dd46a8e542df7f42f2009be8459e8a9cf0e205aeef4579b9c89fb470331dbfd', 'after_sha': '14c6ede2d6df3e85da1ca780c942f80275f1a9a2106d71149d083d74a5bffd27', 'patch_sha': '61ef0fb2ad822bbbbb36b710a283564270dda481903ffea81f4f609bf2fbc27c', 'byte_exact': True}, {'file': 'app/cor_icc.py', 'before_sha': 'd4312b8ea6bbfba1a486a51b0facffc507ee049228644a0a5682513d08b01939', 'after_sha': '6f42ac3571c75bd8b90aa71c5557fd7ee605c6129d42c3cf155b07c0e6aae522', 'patch_sha': '8c42fe3aa9a82c204c660de2548eb8e96e18439d90bd340cd88e4085f82f4326', 'byte_exact': True}, {'file': 'app/studio.py', 'before_sha': '298d99ddcc363f2dc6ee05607bc97ec59bfe38fefb97a4a3ae06cb9a9615cf60', 'after_sha': 'de894cc9cfd328e08733fa16cd416940a0be73e746fa4f39370068622fc4c5a0', 'patch_sha': '1dac8ce6b9ce5ddd7efff51f4b6c7cc6fe46e956454e5bc062a50f02ff389e64', 'byte_exact': True}], 'app_source_pins': {'app/__init__.py': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'app/__main__.py': '768192dad708a2c7b1e6ed8d352740d96ba9b186aedcb4d8c7cb080260a0b6ea', 'app/ajustes.py': 'f58c87cdd70ff2e5ebd6a10cb1487e7d072f9cfeac81f4f5ac85a8b28e35acde', 'app/camadas.py': '4b4daf425ae989a39dba88d4fc6b422d1bf87f57778896aeed4019e608998d94', 'app/cor_icc.py': '6f42ac3571c75bd8b90aa71c5557fd7ee605c6129d42c3cf155b07c0e6aae522', 'app/effects.py': '45a02f389fe3c4b27ce1ef7e5b270cfdb67199712525739fc8250f72537ebb66', 'app/fotografia.py': 'd8a1bef55de4fa1d4bd44c06823e4b71579735c0ed1ffa465b0ba419e0336a00', 'app/graph.py': '26d6de15b2f0931ecdb4a6ff0bc0f10076ce45386395e2b42be56f792f82359b', 'app/imagens_grandes.py': 'fb4870f4c55c7493ce097193ea6d4ebf09d77db80493e5e72584bc11feded3e9', 'app/mesa_ajustes.py': '63fe8453e691ab0a7d2419e60d517adb706b8aa6aa71607dabdc731ebc79cbc6', 'app/mesa_camadas.py': '83409243a5bb63fec106a80e0aaa4aa5ca6da58252e1d00ccef51ea18e827298', 'app/mesa_fotografia.py': '41b957f0c58d5f84b4771e68a7d715f737bbf91c24392efad422aab85eb36552', 'app/mesa_visao.py': '0426edb74efa36198a99da7113bda37462a7f284e6e32e599f685e2cb07cf58a', 'app/projeto_arquivo.py': '889fdf7a90b66c790d0de94635c62265756c3cd946a1a5d4ac238d1e348bad6f', 'app/studio.py': 'de894cc9cfd328e08733fa16cd416940a0be73e746fa4f39370068622fc4c5a0', 'app/tema.py': '4cbc373268c0606d9efcbc43e1436638942ab6f6a59df6c37da33630578d9808', 'app/visao.py': 'edf4a9a2f572e14655850c198a38aad32802f5ba0616e5844b9ac53a4a6c29e9', 'app/visao_fallback.py': 'fe75da7981bcd0c74929fd1a5a3bebc5105838f4ab2ac1a3b230c41edea261c9'}, 'asset_pins': {'app/studio_web/index.html': {'sha256': '3baa4c912d7f19402fa21626d4dc3ea419105a63bdbadbf68f90e5b059723c4f', 'bytes': 1695}, 'app/studio_web/style.css': {'sha256': '28a3a64c9f2c4bb01d596bfe421b986c72185e20658695dfd988a1cd925072f5', 'bytes': 9956}, 'app/studio_web/studio.js': {'sha256': '14c6ede2d6df3e85da1ca780c942f80275f1a9a2106d71149d083d74a5bffd27', 'bytes': 22641}, 'app/studio_web/icone.svg': {'sha256': '8a33b2ac99fb078476e3740100dc45c8b64c5cca0cd780ff74297ff4a68ad2ed', 'bytes': 604}, 'app/studio_web/fixture.png': {'sha256': '4ce5bd5f5810c94a5f2e831ffe29212aba81e251092ae64963b366a3da9a7757', 'bytes': 6113}, 'app/studio_web/reference.png': {'sha256': 'adaf8ff5d3f0680b8f314478c37d09808c5bd05807e3bf0167c0baa90c383d20', 'bytes': 7575}, 'app/studio_web/artifact.png': {'sha256': '62cfaff16974e9889d187fc6fea3055b7a02ed4e95442864e9768174c1096511', 'bytes': 9427}, 'identidade_visual/logo.png': {'sha256': '05e91b3d5cb611c9e414a146e319d6d9fa211260bed0ab4d068cae2c8b6c2f0a', 'bytes': 17454}, 'identidade_visual/app.ico': {'sha256': 'e9608de9b4e6947aaf0974625a3b51057d401d029ac4233a38061d3b5aa5c6e0', 'bytes': 38997}}}
ASSEMBLY_LINEAGE_SHA256='3a98951e51a7d642aadfba5dfe19e2ebff0e2054b24a80c1d13fe8ae63ee682b'
def bundle_record(root):
 a=assets(root)
 if a!=EXPECTED_ASSETS:raise ValueError('Asset divergente QA315.1')
 canon=json.dumps(ASSEMBLY_LINEAGE,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
 if hashlib.sha256(canon).hexdigest()!=ASSEMBLY_LINEAGE_SHA256:raise ValueError('Lineage invalid')
 return {'schema':'foton.v4.qa-bundle/2','version':VERSION,'profile':PROFILE,'application_id':APP_ID,'assembly_lineage':ASSEMBLY_LINEAGE,'assembly_lineage_sha256':ASSEMBLY_LINEAGE_SHA256,'dependencies':IMPORT_VERSIONS,'assets':a,'production':False}
def verify_bundle(root,record):
 expected=bundle_record(root)
 if record!=expected:raise ValueError('Manifesto/bytes do bundle divergentes')
 return expected
def pe_machine(path):
 # Structural PE check on actual compiler output, not execution nor signature verification.
 p=Path(path)
 if not p.is_file() or p.is_symlink() or p.stat().st_size<65536:raise ValueError('Execut�vel ausente/pequeno')
 with p.open('rb') as f:
  if f.read(2)!=b'MZ':raise ValueError('N�o � execut�vel PE')
  f.seek(0x3c);off=int.from_bytes(f.read(4),'little')
  if off<64 or off>min(p.stat().st_size-26,16*1024*1024):raise ValueError('Cabe�alho PE inv�lido')
  f.seek(off)
  if f.read(4)!=b'PE\0\0':raise ValueError('Assinatura PE inv�lida')
  machine=int.from_bytes(f.read(2),'little')
  f.seek(off+24);magic=int.from_bytes(f.read(2),'little')
  if (machine,magic) not in ((0x8664,0x20b),(0x14c,0x10b)):raise ValueError('Arquitetura PE incompat�vel')
 return {0x8664:'x64',0x14c:'x86'}[machine]
