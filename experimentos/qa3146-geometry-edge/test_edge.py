"""Exact QA3145 and archived QA3146 UI in actual Edge. Loopback fixture server; no product API claim."""
import base64, hashlib, io, json, os, platform, shutil, tempfile, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
OUT=HERE/'proof-output'; OUT.mkdir(exist_ok=False)
S=HERE/'source'
sha=lambda b:hashlib.sha256(b).hexdigest()
pins=json.loads((S/'pins.json').read_text())
assert len(pins)==10
for name,h in pins.items(): assert sha((S/name).read_bytes())==h, name
# Exact QA3144 build receipt assets; no later product source substituted.
assert {n:pins['assets/'+n] for n in ('icone.svg','fixture.png','reference.png','artifact.png')} == {
    'icone.svg':'8a33b2ac99fb078476e3740100dc45c8b64c5cca0cd780ff74297ff4a68ad2ed',
    'fixture.png':'4ce5bd5f5810c94a5f2e831ffe29212aba81e251092ae64963b366a3da9a7757',
    'reference.png':'adaf8ff5d3f0680b8f314478c37d09808c5bd05807e3bf0167c0baa90c383d20',
    'artifact.png':'62cfaff16974e9889d187fc6fea3055b7a02ed4e95442864e9768174c1096511'}
SIZES=[(320,720),(360,780),(380,844),(390,844),(430,932),(800,390),(801,900),(1440,900)]
def image(name,w,h):
 p=OUT/name; im=Image.new('RGB',(w,h),(45,170,60));ImageDraw.Draw(im).rectangle((0,0,w//2-1,h-1),fill=(180,28,40));im.save(p);return p
large=image('landscape.png',1000,500); small=image('split.png',188,132); portrait=image('portrait.png',200,600)
def dat(p):return 'data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()
def dec(v):return Image.open(io.BytesIO(base64.b64decode(v.split(',',1)[1]))).convert('RGBA')
def pix(im):return sha(im.convert('RGBA').tobytes())
def save_project(page):
 with page.expect_download() as d: page.locator('#project').click()
 return json.loads(Path(d.value.path()).read_text(encoding='utf8'))
def export_png(page):
 with page.expect_download() as d:page.locator('#export').click()
 with Image.open(d.value.path()) as im:return (im.size,pix(im))
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path=='/api/status':
   self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'{"token":"synthetic-test-only"}')
  else:super().do_GET()
 def do_POST(self):
  self.server.posts+=1
  self.send_error(501,'Fixture only. No processing.')
def open_server(folder,arm):
 for p in (S/arm).iterdir(): shutil.copyfile(p,folder/p.name)
 for p in (S/'assets').iterdir(): shutil.copyfile(p,folder/p.name)
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(folder)));server.posts=0
 threading.Thread(target=server.serve_forever,daemon=True).start()
 return server,'http://127.0.0.1:'+str(server.server_port)
def make_page(browser,url,w,h):
 ctx=browser.new_context(viewport={'width':w,'height':h},accept_downloads=True,device_scale_factor=1)
 errors=[];blocked=[]
 ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else (blocked.append(r.request.url),r.abort())[1])
 page=ctx.new_page();page.set_default_timeout(12000);page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url+'/');page.wait_for_selector('.compare')
 return ctx,page,errors,blocked
def wait_metric(page,sel,w,h,candidate,mask=False):
 page.locator(sel+' img').first.evaluate('i=>i.decode()')
 expr="""([s,w,h,candidate,mask])=>{let p=document.querySelector(s),i=p?.querySelector('img'),c=p?.querySelector('canvas');
 return i?.naturalWidth===w&&i?.naturalHeight===h&&(!candidate||(p.style.width&&p.style.height&&c.width===w&&c.height===h&&(!mask||typeof c.onpointerdown==='function')))}"""
 page.wait_for_function(expr,arg=[sel,w,h,candidate,mask])
def geo(page,sel):
 return page.locator(sel).evaluate("""p=>{const d=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};let i=p.querySelector('img'),c=p.querySelector('canvas'),v=p.parentElement;
 return {plane:d(p),image:d(i),fit:getComputedStyle(i).objectFit,native:[i.naturalWidth,i.naturalHeight],canvas:[c.width,c.height],view:[v.clientWidth,v.clientHeight],scroll:[v.scrollWidth,v.scrollHeight],inline:[p.style.width,p.style.height],before:!!p.querySelector('.before'),unaligned:p.classList.contains('unaligned')}}""")
def exact_ratio(g):
 return abs(g['image']['w']*g['native'][1]-g['image']['h']*g['native'][0])<=max(g['native'])*0.12
def fit_size(g):
 w,h=g['native']; s=min(g['view'][0]/w,g['view'][1]/h)
 return abs(g['plane']['w']-w*s)<1 and abs(g['plane']['h']-h*s)<1
def import_file(page,p):
 page.locator('#file').set_input_files(str(p));page.wait_for_function("()=>document.querySelector('#message').textContent.includes('Imagem importada')")
def expect_zoom(p):
 p.wait_for_function("()=>document.querySelector('[data-action=actual]')?.getAttribute('aria-pressed')==='true'&&document.querySelector('.compare,.editcanvas')?.style.width==='1000px'")
def native_at(page,sel,fx,fy):
 box=page.locator(sel).bounding_box();assert box and box['width']>0
 x=box['x']+box['width']*fx;y=box['y']+box['height']*fy
 hit=page.evaluate("([x,y])=>document.elementFromPoint(x,y)?.tagName",[x,y])
 assert hit=='CANVAS',(hit,box,fx,fy)
 return x,y
def exact_mask(j):
 try:
  m=dec(j['mask']);a=m.getchannel('A');return m.size==(188,132) and a.crop((0,0,94,132)).getextrema()==(130,130) and a.crop((94,0,188,132)).getextrema()==(0,0)
 except Exception:return False
rows=[]
def record(row):
 rows.append(row);(OUT/'partial.json').write_text(json.dumps(rows,indent=2),encoding='utf8');print(row['arm'],row['case'],row.get('width'),row['gates'],flush=True)
with sync_playwright() as pw:
 edge=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe';assert edge.is_file()
 browser=pw.chromium.launch(executable_path=str(edge),headless=True,args=['--disable-gpu','--disable-background-networking','--disable-sync','--no-first-run','--disable-component-update'])
 version=browser.version
 for arm in ['original','candidate']:
  cand=arm=='candidate'
  with tempfile.TemporaryDirectory(prefix='foton-geometry-') as dirname:
   server,url=open_server(Path(dirname),arm)
   try:
    for w,h in SIZES:
     ctx,p,errors,blocked=make_page(browser,url,w,h)
     try:
      import_file(p,large);wait_metric(p,'.compare',1000,500,cand);g=geo(p,'.compare')
      checks={'comparison_proportional':exact_ratio(g),'no_js_errors':not errors}
      data={'comparison_fit':g}
      if cand:
       checks['fit_uniform']=fit_size(g)
       p.locator('[data-action=actual]').click();expect_zoom(p);actual=geo(p,'.compare');data['comparison_100']=actual
       checks['actual_native_size']=abs(actual['plane']['w']-1000)<1 and abs(actual['plane']['h']-500)<1
       checks['scroll_extent']=actual['scroll'][0]>=max(1000,actual['view'][0]) and actual['scroll'][1]>=max(500,actual['view'][1])
       p.locator('[data-action=compare]').click();expect_zoom(p);checks['zoom_persists']=p.locator('[data-action=actual]').get_attribute('aria-pressed')=='true'
       p.locator('[data-action=fit]').click();p.wait_for_function("()=>document.querySelector('[data-action=fit]').getAttribute('aria-pressed')==='true'")
       p.locator('.divider-handle').press('ArrowRight');checks['keyboard_split']=p.locator('.divider-handle').get_attribute('aria-valuenow')=='51'
      p.locator('[data-mode=edit]').click();import_file(p,small);wait_metric(p,'.editcanvas',188,132,cand,cand);g2=geo(p,'.editcanvas');data['edit_fit']=g2
      checks['edit_proportional']=exact_ratio(g2);checks['mask_native_size']=g2['canvas']==[188,132]
      if cand:
       p.get_by_role('button',name='Varinha').click();wait_metric(p,'.editcanvas',188,132,True,True)
       p.locator('.editcanvas canvas').scroll_into_view_if_needed()
       x,y=native_at(p,'.editcanvas canvas',.25,.5);p.mouse.click(x,y);j=save_project(p)
       checks['wand_pixel_exact']=exact_mask(j);checks['original_and_export_unchanged']=pix(dec(j['original']))==pix(Image.open(small)) and export_png(p)==((188,132),pix(Image.open(small)))
       data['mask_sha']=sha(base64.b64decode(j['mask'].split(',',1)[1])) if j['mask'] else None
      checks['no_js_errors']=not errors;checks['no_external']=not blocked
      if w in (320,390,801,1440):p.screenshot(path=str(OUT/f'{arm}-{w}-edit.png'),full_page=True)
      record({'arm':arm,'case':'fit-zoom-mask','width':w,'height':h,'gates':checks,'measurements':data,'errors':errors})
     finally:ctx.close()
    if cand:
     for w,h in [(390,844),(1440,900)]:
      ctx,p,errors,blocked=make_page(browser,url,w,h)
      try:
       import_file(p,portrait);wait_metric(p,'.compare',200,600,True);g=geo(p,'.compare')
       q={'portrait_fit_uniform':fit_size(g) and exact_ratio(g)}
       # Real click outside canvas in a genuine letterbox, not on a button.
       p.locator('[data-mode=edit]').click();wait_metric(p,'.editcanvas',200,600,True,True)
       p.get_by_role('button',name='Varinha').click();wait_metric(p,'.editcanvas',200,600,True,True)
       p.locator('.editcanvas canvas').scroll_into_view_if_needed();x,y=native_at(p,'.editcanvas canvas',.25,.5);p.mouse.click(x,y);j=save_project(p);assert j['mask']
       p.locator('.editcanvas-viewport').scroll_into_view_if_needed()
       gap=p.locator('.editcanvas-viewport').evaluate("""v=>{let r=v.getBoundingClientRect(),c=v.querySelector('canvas').getBoundingClientRect();for(let y=r.top+4;y<r.bottom-4;y+=5)for(let x=r.left+4;x<r.right-4;x+=5)if((x<c.left||x>=c.right||y<c.top||y>=c.bottom)&&document.elementFromPoint(x,y)===v)return [x,y];return null}""")
       assert gap is not None
       p.mouse.click(*gap);after=save_project(p);q['padding_click_no_mutation']=after['mask']==j['mask']
       p.locator('#projectFile').set_input_files({'name':'roundtrip.json','mimeType':'application/json','buffer':json.dumps(j).encode()})
       wait_metric(p,'.editcanvas',200,600,True,True)
       # Wait until restored bitmap's exact alpha is visible on native canvas.
       p.wait_for_function("()=>document.querySelector('.editcanvas canvas').getContext('2d').getImageData(25,300,1,1).data[3]===130")
       q['mask_project_roundtrip']=save_project(p)['mask']==j['mask']
       # Distinct dimensions; no compare or divider, result export unchanged.
       mismatch={**j,'original':dat(small),'result':dat(portrait),'reference':dat(small),'mask':None,'mode':'clone'}
       p.locator('#projectFile').set_input_files({'name':'mismatch.json','mimeType':'application/json','buffer':json.dumps(mismatch).encode()})
       p.wait_for_selector('.compare.unaligned')
       q['mismatch_compare_disabled']=not p.locator('.compare .before').is_visible() and not p.locator('.divider-handle').is_visible()
       q['mismatch_result_proportional']=exact_ratio(geo(p,'.compare'))
       q['mismatch_export_unchanged']=export_png(p)==((200,600),pix(Image.open(portrait)))
       p.screenshot(path=str(OUT/f'candidate-{w}-mismatch.png'),full_page=True)
       mismatch['mode']='edit'
       p.locator('#projectFile').set_input_files({'name':'mismatch-edit.json','mimeType':'application/json','buffer':json.dumps(mismatch).encode()})
       p.wait_for_function("()=>document.querySelector('#message').textContent.includes('Máscara desabilitada')")
       p.locator('.editcanvas canvas').scroll_into_view_if_needed();x,y=native_at(p,'.editcanvas canvas',.3,.5);p.mouse.click(x,y)
       z=save_project(p);q['mismatch_pointer_rejected']=z['mask'] is None and z['result']==mismatch['result'] and z['original']==mismatch['original']
       q['no_js_errors']=not errors;q['no_external']=not blocked
       record({'arm':arm,'case':'portrait-padding-mismatch','width':w,'height':h,'gates':q,'gap':gap,'errors':errors})
      finally:ctx.close()
   finally:server.shutdown();server.server_close();assert server.posts==0,'No fixture processing permitted'
 browser.close()
summary={a:{'pass':sum(sum(r['gates'].values()) for r in rows if r['arm']==a),'total':sum(len(r['gates']) for r in rows if r['arm']==a)} for a in ['original','candidate']}
result={'browser':version,'os':platform.platform(),'pins':pins,'rows':rows,'summary':summary,'scope':'Real Edge GUI and actual project/PNG downloads, exact QA3145 vs archived QA3146 UI overlay. Loopback synthetic status server only; no product processing/backend/EXE, no physical PC.'}
(OUT/'proof.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print('PROOF',json.dumps(summary),flush=True)
assert len(rows)==18
assert any(not r['gates']['comparison_proportional'] for r in rows if r['arm']=='original')
assert all(all(r['gates'].values()) for r in rows if r['arm']=='candidate')
