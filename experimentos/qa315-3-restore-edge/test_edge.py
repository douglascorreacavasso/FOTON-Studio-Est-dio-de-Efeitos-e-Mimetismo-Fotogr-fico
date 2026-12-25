#!/usr/bin/env python3
"""QA315.3 in real Windows Edge: exact source, real local API, delayed delivery only."""
import base64, hashlib, io, json, os, platform, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
OUT=HERE/'proof-output'
OUT.mkdir(exist_ok=False)
S=HERE/'source'
expected=json.loads((S/'pins.json').read_text())
def sha(data):return hashlib.sha256(data).hexdigest()
for rel,h in expected.items():
    assert sha((S/rel).read_bytes())==h, rel
assert len(expected)==14
candidate=(S/'app/studio_web/studio.js').read_bytes()
baseline=candidate.replace(b"else if(a==='restore'||a==='original'){invalidateOptics();history",b"else if(a==='restore'||a==='original'){history").replace(b"else if(a==='undo'){invalidateOptics();result",b"else if(a==='undo'){result")
assert sha(baseline)=='f47d3f2d854a9237efb035df69cfb966c47a5f10bbcaba5a68dcc8a18d41a1bf'
assert sha(candidate)=='f77091146790a0d4a2c3f88ec769ef6ad48baf7213d1d50433262017913017ad'
original=OUT/'authored.png'
im=Image.new('RGB',(256,160),(39,89,121));draw=ImageDraw.Draw(im);draw.rectangle((7,13,112,97),fill=(146,67,32));draw.ellipse((136,31,247,149),fill=(45,146,75));im.save(original)
orig=sha(im.convert('RGBA').tobytes())
edge=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Microsoft/Edge/Application/msedge.exe'
assert edge.is_file(),edge
def decode(s):
    with Image.open(io.BytesIO(base64.b64decode(s.split(',',1)[1]))) as f:
        return sha(f.convert('RGBA').tobytes())
def project(page):
    with page.expect_download() as d:page.locator('#project').click()
    return json.loads(Path(d.value.path()).read_text(encoding='utf8'))
def exported(page):
    with page.expect_download() as d:page.locator('#export').click()
    with Image.open(d.value.path()) as f:return sha(f.convert('RGBA').tobytes())
def screen_pixels(page):
    el=page.locator('.editcanvas img')
    el.evaluate('i=>i.decode()')
    a=el.evaluate('i=>{const c=document.createElement("canvas");c.width=i.naturalWidth;c.height=i.naturalHeight;const x=c.getContext("2d");x.drawImage(i,0,0);return Array.from(x.getImageData(0,0,c.width,c.height).data)}')
    return sha(bytes(a))
def wait_message(page,s):
    page.wait_for_function('(s)=>document.querySelector("#message").textContent.includes(s)',arg=s)
def wait_canvas(page):
    page.wait_for_function('()=>document.querySelector(".editcanvas canvas")?.onpointerdown!==null && document.querySelector(".editcanvas canvas")?.width===256')
def wait_done(page):
    page.wait_for_function('()=>!busy')
def clicks(page,kind):
    if kind=='restore':page.get_by_role('button',name='Restaurar Original').click()
    elif kind=='original':page.get_by_role('button',name='Fundo Original',exact=False).click()
    elif kind=='undo':page.locator('[data-action="undo"]').first.click()
def run_case(browser,url,label,kind,width):
    ctx=browser.new_context(viewport={'width':width,'height':900},accept_downloads=True)
    blocked=[];errors=[];held=[]
    ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else (blocked.append(r.request.url),r.abort())[1])
    page=ctx.new_page();page.set_default_timeout(15000)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url+'/');page.wait_for_selector('.compare');page.locator('[data-mode="edit"]').click()
    page.locator('#file').set_input_files(str(original));wait_message(page,'Imagem importada')
    page.locator('[data-key="exposure"]').fill('0.5')
    with page.expect_response(lambda r:r.url.endswith('/api/process')) as rr:page.locator('[data-action="edit"]').click()
    assert rr.value.status==200,rr.value.text()
    wait_message(page,'concluído');wait_done(page)
    first=project(page);assert decode(first['original'])==orig and decode(first['result'])!=orig and len(first['history'])==1
    first_result=decode(first['result'])
    # Real pointer activates a native canvas mask before the second edit.
    wait_canvas(page);page.locator('.editcanvas canvas').scroll_into_view_if_needed()
    page.locator('.editcanvas canvas').click(position={'x':20,'y':30})
    wait_message(page,'Máscara selecionada');masked=project(page);assert masked['mask'] is not None
    with Image.open(io.BytesIO(base64.b64decode(masked['mask'].split(',',1)[1]))) as m:
        assert m.size==im.size and m.getchannel('A').getextrema()==(0,255)
    page.locator('[data-key="exposure"]').fill('1')
    page.route('**/api/process',lambda r:held.append(r))
    page.locator('[data-action="edit"]').click()
    page.wait_for_timeout(100);assert len(held)==1
    assert held[0].request.post_data_json['params']['exposure']==1
    # Real backend processes the exact imported image; the browser response alone is held.
    reply=held[0].fetch();assert reply.status==200,reply.text()
    late=decode(reply.json()['image']);assert late not in (orig,first_result)
    clicks(page,kind)
    before=project(page);pre_pixels=screen_pixels(page)
    assert pre_pixels==decode(before['result'])
    assert decode(before['result'])==(first_result if kind=='control' else orig)
    if kind in ('restore','original'):assert before['mask'] is None
    if kind=='undo':assert before['mask']==masked['mask']
    with page.expect_response(lambda r:r.url.endswith('/api/process')):held[0].fulfill(response=reply)
    wait_done(page);page.unroute('**/api/process')
    after=project(page);actual=decode(after['result']);displayed=screen_pixels(page);exported_hash=exported(page)
    want=late if kind=='control' else orig
    history_expected=2 if kind=='control' else 0
    # Browser screenshot of the actual UI (synthetic image only), not an overlay/mockup.
    page.screenshot(path=str(OUT/f'{label}-{width}-{kind}.png'),full_page=True)
    gates={'original_preserved':decode(after['original'])==orig,'display_pixels':displayed==want,'project_pixels':actual==want,'export_pixels':exported_hash==want,'history':len(after['history'])==history_expected,'mask':after['mask']==before['mask'],'no_js_error':not errors,'busy_released':page.evaluate('()=>!busy')}
    row={'arm':label,'width':width,'kind':kind,'gates':gates,'original_sha256':orig,'first_sha256':first_result,'late_native_sha256':late,'actual_sha256':actual,'display_sha256':displayed,'export_sha256':exported_hash,'expected_sha256':want,'mask_before':before['mask'] is not None,'history_before':len(before['history']),'history_after':len(after['history']),'blocked_external_count':len(blocked),'errors':errors}
    ctx.close()
    return row
rows=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=str(edge),headless=True,args=['--disable-gpu','--disable-background-networking','--disable-sync','--no-first-run','--disable-component-update'])
    version=browser.version
    for label,js in [('baseline',baseline),('candidate',candidate)]:
        with tempfile.TemporaryDirectory(prefix='foton-qa3153-') as folder:
            root=Path(folder);shutil.copytree(S/'app',root/'app')
            (root/'app/studio_web/studio.js').write_bytes(js)
            with (OUT/f'{label}-server.log').open('w',encoding='utf8') as log:
                proc=subprocess.Popen([sys.executable,'-m','app.studio','--no-browser'],cwd=root,stdout=subprocess.PIPE,stderr=log,text=True)
                try:
                    url=proc.stdout.readline().strip();assert url.startswith('http://127.0.0.1:'),url
                    for width in (1440,390):
                        for kind in ('control','restore','original','undo'):
                            row=run_case(browser,url,label,kind,width);rows.append(row)
                            (OUT/'proof.json').write_text(json.dumps({'browser':version,'os':platform.platform(),'source_pins':expected,'rows':rows},indent=2),encoding='utf8')
                            print(label,width,kind,row['gates'],flush=True)
                finally:
                    proc.terminate();proc.wait(timeout=10)
    browser.close()
assert len(rows)==16
for row in rows:
    expected_failure={'display_pixels','project_pixels','export_pixels','history'} if row['arm']=='baseline' and row['kind']!='control' else set()
    observed={k for k,v in row['gates'].items() if not v}
    assert observed==expected_failure,(row,observed)
summary={arm:{'cases':sum(r['arm']==arm for r in rows),'passed':sum(sum(r['gates'].values()) for r in rows if r['arm']==arm),'total':64} for arm in ['baseline','candidate']}
assert summary=={'baseline':{'cases':8,'passed':40,'total':64},'candidate':{'cases':8,'passed':64,'total':64}}
result={'browser':version,'os':platform.platform(),'source_pins':expected,'rows':rows,'summary':summary,'scope':'Actual Windows Edge and FOTON Python HTTP API. Delayed reply released by browser route, authored image. Not desktop EXE, visual fidelity or physical PC.'}
(OUT/'proof.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print('PROOF',json.dumps(summary),flush=True)
