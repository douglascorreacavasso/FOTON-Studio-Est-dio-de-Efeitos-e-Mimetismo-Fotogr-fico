"""QA3146 native UI before/after tool state and layout. Loopback fixture only."""
import base64, hashlib, io, json, os, platform, shutil, tempfile, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
OUT=HERE/'proof-output'; OUT.mkdir(exist_ok=False)
S=HERE.parent/'qa3146-geometry-edge'/'source'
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
 for p in (S/'candidate').iterdir(): shutil.copyfile(p,folder/p.name)
 if arm=='fixed':
  for p in (HERE/'fixed').iterdir(): shutil.copyfile(p,folder/p.name)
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
fixed_pins={'studio.js':'79f9bf59e5886afae00a76a5b9319106480803a496b5fb9104dbb468726b8741','style.css':'b89394bab14cc6d778fb051944cdd5ccbe4ee18d7e5e294ad08f03688f03e3bd'}
for file,h in fixed_pins.items():assert sha((HERE/'fixed'/file).read_bytes())==h,file
rows=[]
def state(p,tool):
 return p.evaluate("""tool=>{const bs=[...document.querySelectorAll('.toolbar button')],active=bs.filter(b=>b.classList.contains('active')),pressed=bs.filter(b=>b.getAttribute('aria-pressed')==='true');
 return {active:active.map(b=>b.dataset.action),pressed:pressed.map(b=>b.dataset.action),status:document.querySelector('.status').textContent,colors:Object.fromEntries(bs.map(b=>[b.dataset.action,getComputedStyle(b).backgroundColor])),disabled:bs.map(b=>b.disabled),focus:document.activeElement?.dataset?.action||null,layerDisabled:document.querySelector('.layer[data-action=brush]').disabled}}""",tool)
def state_ok(s,tool):return s['active']==[tool] and s['pressed']==[tool] and f'Seleção: {tool}' in s['status'] and s['colors'][tool]!='rgba(0, 0, 0, 0)' and all(s['colors'][k]!=s['colors'][tool] for k in s['colors'] if k!=tool)
def layout(p):
 return p.evaluate("""()=>{const els=['.toolbar','.editcanvas-viewport','.editor-zoom','.status','#message'],out={};for(const sel of els){const e=document.querySelector(sel),r=e.getBoundingClientRect();out[sel]={top:r.top,bottom:r.bottom,left:r.left,right:r.right,width:r.width,height:r.height,display:getComputedStyle(e).display}};return out}""")
def clear_rows(box):
 a=[box[k] for k in ['.toolbar','.editcanvas-viewport','.editor-zoom','.status','#message'] if box[k]['display']!='none']
 return all(x['bottom']<=y['top']+.5 for x,y in zip(a,a[1:])) and all(x['height']>0 and x['width']>0 for x in a)
def record(row):
 rows.append(row);(OUT/'partial.json').write_text(json.dumps(rows,indent=2),encoding='utf8');print(row['arm'],row['width'],row['gates'],flush=True)
with sync_playwright() as pw:
 edge=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe';assert edge.is_file()
 browser=pw.chromium.launch(executable_path=str(edge),headless=True,args=['--disable-gpu','--disable-background-networking','--disable-sync','--no-first-run','--disable-component-update'])
 version=browser.version
 for arm in ['baseline','fixed']:
  with tempfile.TemporaryDirectory(prefix='foton-state-') as dirname:
   server,url=open_server(Path(dirname),arm)
   try:
    for w,h in [(320,720),(390,844),(800,390),(801,900),(1440,900)]:
     ctx,p,errors,blocked=make_page(browser,url,w,h)
     try:
      p.locator('[data-mode=edit]').click();import_file(p,small);wait_metric(p,'.editcanvas',188,132,True,True)
      first=state(p,'brush')
      p.get_by_role('button',name='Varinha').click();wait_metric(p,'.editcanvas',188,132,True,True)
      wand=state(p,'wand');boxes=layout(p)
      p.screenshot(path=str(OUT/f'{arm}-{w}-wand.png'),full_page=True)
      g={'brush_state':state_ok(first,'brush'),'wand_state':state_ok(wand,'wand'),'rows_nonoverlap':clear_rows(boxes),'actual_geometry':exact_ratio(geo(p,'.editcanvas')) and geo(p,'.editcanvas')['canvas']==[188,132]}
      p.locator('.editcanvas canvas').scroll_into_view_if_needed();x,y=native_at(p,'.editcanvas canvas',.25,.5);p.mouse.click(x,y);saved=save_project(p)
      g['wand_exact_mask']=exact_mask(saved)
      g['status_after_mask']=clear_rows(layout(p))
      p.get_by_role('button',name='Laço').focus();p.keyboard.press('Enter');wait_metric(p,'.editcanvas',188,132,True,True)
      lasso=state(p,'lasso');g['lasso_keyboard_state']=state_ok(lasso,'lasso');g['lasso_focus_preserved']=lasso['focus']=='lasso'
      p.get_by_role('button',name='Pincel').focus();p.keyboard.press('Space');wait_metric(p,'.editcanvas',188,132,True,True)
      brush=state(p,'brush');g['brush_keyboard_state']=state_ok(brush,'brush');g['brush_focus_preserved']=brush['focus']=='brush'
      g['selection_mask_preserved']=save_project(p)['mask']==saved['mask']
      p.locator('.editor-zoom [data-action=actual]').click();p.wait_for_function("()=>document.querySelector('[data-action=actual]')?.getAttribute('aria-pressed')==='true'")
      g['actual_native_size']=abs(geo(p,'.editcanvas')['plane']['w']-188)<1 and abs(geo(p,'.editcanvas')['plane']['h']-132)<1
      p.locator('.editor-zoom [data-action=fit]').click();wait_metric(p,'.editcanvas',188,132,True,True)
      g['state_persists_zoom']=state_ok(state(p,'brush'),'brush')
      mismatch={**saved,'original':dat(small),'result':dat(portrait),'reference':dat(small),'mask':None,'mode':'edit'}
      p.locator('#projectFile').set_input_files({'name':'mismatch.json','mimeType':'application/json','buffer':json.dumps(mismatch).encode()})
      p.wait_for_function("()=>document.querySelector('#message').textContent.includes('Máscara desabilitada')")
      after=state(p,'brush')
      g['disabled_declared']=all(after['disabled']) and after['layerDisabled'] and 'Máscara indisponível' in after['status']
      # Dispatch a real click using mouse on the disabled tool. Selection must remain brush.
      b=p.get_by_role('button',name='Varinha');b.scroll_into_view_if_needed();r=b.bounding_box();p.mouse.click(r['x']+r['width']/2,r['y']+r['height']/2)
      g['disabled_click_not_switch']= 'Seleção: brush' in state(p,'brush')['status']
      # Geometry remains non-interactive on mismatch.
      p.locator('.editcanvas canvas').scroll_into_view_if_needed();x,y=native_at(p,'.editcanvas canvas',.3,.5);p.mouse.click(x,y);z=save_project(p)
      g['mismatch_mask_rejected']=z['mask'] is None and z['original']==mismatch['original'] and z['result']==mismatch['result']
      p.locator('#file').set_input_files({'name':'recovered.png','mimeType':'image/png','buffer':small.read_bytes()});p.wait_for_function("()=>document.querySelector('#message').textContent.includes('Imagem importada localmente: recovered.png')");wait_metric(p,'.editcanvas',188,132,True,True)
      recovered=state(p,'brush')
      g['reenabled']=not any(recovered['disabled']) and not recovered['layerDisabled']
      g['final_original_and_export']=export_png(p)==((188,132),pix(Image.open(small)))
      g['no_js_errors']=not errors;g['no_external']=not blocked
      record({'arm':arm,'width':w,'height':h,'gates':g,'state':{'first':first,'wand':wand,'lasso':lasso,'brush':brush,'disabled':after,'recovered':recovered},'layout':boxes,'errors':errors})
     finally:ctx.close()
   finally:server.shutdown();server.server_close();assert server.posts==0
 browser.close()
summary={a:{'pass':sum(sum(r['gates'].values()) for r in rows if r['arm']==a),'total':sum(len(r['gates']) for r in rows if r['arm']==a)} for a in ['baseline','fixed']}
(OUT/'proof.json').write_text(json.dumps({'browser':version,'os':platform.platform(),'pins':pins,'fixed_pins':fixed_pins,'rows':rows,'summary':summary,'scope':'Real Edge UI against loopback fixture only, no product processing, source QA3146 archived.'},indent=2),encoding='utf8')
print('PROOF',summary,flush=True)
assert len(rows)==10
assert any(not r['gates']['wand_state'] for r in rows if r['arm']=='baseline')
assert any(not r['gates']['rows_nonoverlap'] for r in rows if r['arm']=='baseline')
assert all(all(r['gates'].values()) for r in rows if r['arm']=='fixed')
