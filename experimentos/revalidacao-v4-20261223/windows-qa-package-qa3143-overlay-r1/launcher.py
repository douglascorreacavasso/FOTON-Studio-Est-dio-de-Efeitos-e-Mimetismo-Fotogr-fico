"""Dedicated FOTON V4 QA console launcher. Explicit lifecycle, local HTTP only."""
import argparse,importlib,json,sys,webbrowser
from pathlib import Path
from http.server import ThreadingHTTPServer
from packaging_contract import IMPORT_VERSIONS,verify_bundle,VERSION,PROFILE

def bundle_root():
 return Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
def check(root):
 record=json.loads((root/'bundle-manifest.json').read_text(encoding='utf8'))
 verify_bundle(root,record)
 versions={}
 for name,want in IMPORT_VERSIONS.items():
  m=importlib.import_module(name);version=getattr(m,'__version__',None)
  if version!=want:raise RuntimeError('Dependência divergente: '+name)
  versions[name]=version
 from app import studio
 if studio.WEB.resolve()!=(root/'app/studio_web').resolve():raise RuntimeError('Assets fora do bundle candidato')
 return studio,{'schema':'foton.v4.qa-selfcheck/1','ok':True,'version':VERSION,'profile':PROFILE,'assets':len(record['assets']),'dependencies':versions,'skimage_optional_available':studio.visao.disponibilidade()['skimage']['disponivel'],'loopback_only':True,'image_tests_run':False}
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--self-check',action='store_true');parser.add_argument('--no-browser',action='store_true')
 a=parser.parse_args()
 try:studio,result=check(bundle_root())
 except (ValueError,RuntimeError,ImportError,OSError,KeyError,TypeError) as e:
  print(json.dumps({'schema':'foton.v4.qa-selfcheck/1','ok':False,'reason':type(e).__name__}));return 2
 if a.self_check:print(json.dumps(result));return 0
 with ThreadingHTTPServer(('127.0.0.1',0),studio.Handler) as server:
  url=f'http://127.0.0.1:{server.server_port}/'
  print('FOTON Studio V4 QA — '+url+' — Ctrl+C para desligar.',flush=True)
  if not a.no_browser:webbrowser.open(url)
  try:server.serve_forever()
  except KeyboardInterrupt:pass
 return 0
if __name__=='__main__':raise SystemExit(main())
