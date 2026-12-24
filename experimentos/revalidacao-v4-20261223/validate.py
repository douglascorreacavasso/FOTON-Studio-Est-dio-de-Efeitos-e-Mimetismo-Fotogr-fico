import sys,unittest,json,hashlib,threading,io,base64,os,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageChops
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent;src=base/"fonte";sys.path.insert(0,str(src))
from app import studio,visao
from test_visao import TestVisao
res={"candidate":"FOTON V4 fallback source copy","regression":{},"api":[],"ui":[]}
def save(): (base/"validation.json").write_text(json.dumps(res,indent=2,ensure_ascii=False),encoding="utf8")
def call(group,name,fn):
 try:
  result=fn() or {};res[group].append({"name":name,"result":"PASS",**result})
 except Exception as e:res[group].append({"name":name,"result":"FAIL","detail":str(e)[:500]})
 print(group,name,res[group][-1]["result"],flush=True);save()
def pack(a):return studio.pack(a)
def pix(j):return np.asarray(studio.unpack(j["image"]))
def assert_rejected(fn):
 try:fn()
 except (ValueError,RuntimeError) as e:return type(e).__name__
 raise AssertionError("expected rejection")
# Standard suite (optional skimage route unavailable) plus replay of same contracts explicitly in fallback.
suite=unittest.defaultTestLoader.discover(str(src/"tests"));r=unittest.TextTestRunner(verbosity=1).run(suite)
res["regression"]["standard"]={"total":r.testsRun,"pass":r.testsRun-len(r.skipped)-len(r.failures)-len(r.errors),"skip":len(r.skipped),"fail":len(r.failures)+len(r.errors)}
assert visao.disponibilidade()["skimage"]["disponivel"] is False
TestVisao.__unittest_skip__=False;TestVisao.__unittest_skip_why__=""
fr=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestVisao))
res["regression"]["fallback_replay_of_skipped_contracts"]={"total":fr.testsRun,"pass":fr.testsRun-len(fr.skipped)-len(fr.failures)-len(fr.errors),"skip":len(fr.skipped),"fail":len(fr.failures)+len(fr.errors)}
save()
# Synthetic gradient with shapes and deterministic noise; no personal or downloaded material.
y,x=np.indices((96,128));A=np.zeros((96,128,4),np.uint8)
A[:,:,0]=40+x;A[:,:,1]=30+y;A[:,:,2]=60+(x+y)//2;A[:,:,3]=255
B=A.copy();B[:,:,:3]=np.clip(A[:,:,:3].astype(int)+25,0,255);im=Image.fromarray(A);ref=Image.fromarray(B)
im.save(base/"fixture-original.png");ref.save(base/"fixture-reference.png")
def clone():
 d={"action":"style","image":pack(im),"ref":pack(ref),"params":{"color":100,"light":0,"grain":0,"bloom":0}}
 j=studio.process(d);P=pix(j);zero=pix(studio.process({**d,"params":{"color":0,"light":0,"grain":0,"bloom":0}}))
 before=float(np.abs(A[:,:,:3].astype(float)-B[:,:,:3]).mean());after=float(np.abs(P[:,:,:3].astype(float)-B[:,:,:3]).mean())
 assert after<before*.2 and np.array_equal(A,zero) and np.array_equal(P[:,:,3],A[:,:,3]) and np.array_equal(P,pix(studio.process(d)))
 Image.fromarray(P).save(base/"clone-api.png");return {"MAE_before":before,"MAE_after":after,"identity_at_zero":True,"deterministic":True}
def edit():
 m=Image.new("RGBA",im.size,(0,0,0,0));ImageDraw.Draw(m).rectangle((32,24,95,71),fill=(0,0,0,255))
 j=studio.process({"action":"edit","image":pack(im),"mask":pack(m),"params":{"exposure":.45}})
 P=pix(j);mask=np.asarray(m)[:,:,3]>0
 assert np.array_equal(P[~mask],A[~mask]) and np.any(P[mask]!=A[mask]) and np.array_equal(P[:,:,3],A[:,:,3])
 Image.fromarray(P).save(base/"edit-api.png");return {"protected_pixels":int((~mask).sum()),"selected_pixels_changed":int(np.any(P[mask]!=A[mask],axis=1).sum())}
def clean():
 source=Image.open(studio.WEB/"artifact.png").convert("RGBA");f=np.asarray(source)
 d={"action":"clean","image":pack(source),"mode":"fft","fixture":True,"authorized":True,"params":{"fft":100,"defilter":0}}
 assert_rejected(lambda:studio.process({**d,"authorized":False}));assert_rejected(lambda:studio.process({**d,"image":pack(im)}));P=pix(studio.process(d))
 def amp(a):return float(np.abs(np.fft.fft2(a[:,:,:3],axes=(0,1))[:,[12,-12],:]).mean())
 a,b=amp(f),amp(P);assert b<a*.25 and np.array_equal(P[:,:,3],f[:,:,3])
 Image.fromarray(P).save(base/"clean-api.png")
 # Original invented red dot, not attribution or watermark.
 damaged=im.copy();ImageDraw.Draw(damaged).ellipse((52,36,75,59),fill=(255,0,0,255));m=Image.new("RGBA",im.size,(0,0,0,0));ImageDraw.Draw(m).ellipse((50,34,77,61),fill=(0,0,0,255));D=np.asarray(damaged);mask=np.asarray(m)[:,:,3]>0
 Q=pix(studio.process({"action":"clean","image":pack(damaged),"mode":"inpaint","mask":pack(m),"authorized":True,"params":{"radius":5,"defilter":0}}))
 diff_before=np.abs(D[mask].astype(float)-A[mask]).mean();diff_after=np.abs(Q[mask].astype(float)-A[mask]).mean()
 assert np.array_equal(Q[~mask],D[~mask]) and diff_after<diff_before
 Image.fromarray(Q).save(base/"inpaint-api.png");return {"FFT_before":a,"FFT_after":b,"refusal_without_consent":True,"refusal_nonfixture":True,"inpaint_MAE_before":float(diff_before),"inpaint_MAE_after":float(diff_after)}
def optics():
 d={"action":"optics","image":pack(im),"ref":pack(ref),"aligned":True,"params":{"clahe":2,"noise":30,"lut":50}}
 j=studio.process(d);assert j["metrics"]["motor"]=="NumPy/OpenCV fallback";assert 0<=j["metrics"]["ssim"]<=1 and j["metrics"]["delta_e_2000_medio"]>=0 and len(j["hist"])==3 and "edges" in j
 u=studio.process({**d,"aligned":False});assert "metrics" not in u
 assert_rejected(lambda:studio.process({**d,"image":pack(Image.new("RGBA",(32,32),(0,0,0,0)))}))
 Image.fromarray(pix(j)).save(base/"optics-api.png");return {"metrics":j["metrics"],"alignment_gate":True,"transparent_image_rejected":True}
call("api","clone LUT/identity/determinism",clone);call("api","mask non-destructive",edit);call("api","authorized synthetic FFT/inpaint",clean);call("api","optics fallback and alignment gate",optics)
# Real browser against this exact isolated code, no external network.
server=ThreadingHTTPServer(("127.0.0.1",0),studio.Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url=f"http://127.0.0.1:{server.server_port}"
try:
 with sync_playwright() as pw:
  ctx=pw.chromium.launch_persistent_context(str(base/"edge_profile"),executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",headless=True,chromium_sandbox=True,viewport={"width":1440,"height":900},accept_downloads=True,downloads_path=str(base),args=["--disable-background-networking","--disable-sync","--no-first-run","--disable-default-apps"])
  ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
  page=ctx.pages[0];errors=[];page.on("pageerror",lambda e:errors.append(str(e)));page.goto(url);page.wait_for_selector(".compare")
  def wait_text(s):page.wait_for_function("(s)=>document.querySelector('#message').textContent.includes(s)",arg=s,timeout=30000)
  def download_click(sel,name):
   with page.expect_download(timeout=30000) as d:page.locator(sel).click()
   target=base/name;d.value.save_as(target);return target
  def eclone():
   before=page.locator(".after").get_attribute("src");page.locator("[data-action=style]").click();wait_text("concluído")
   after=page.locator(".after").get_attribute("src");assert before!=after
   lut=download_click("[data-action=lut]","recipe.cube").read_text();lines=[l for l in lut.splitlines() if l and l[0].isdigit()]
   assert "LUT_3D_SIZE 33" in lut and len(lines)==33**3 and all(0<=float(a)<=1 for a in lines[0].split())
   page.screenshot(path=str(base/"01-clone.png"));return {"LUT_rows":len(lines)}
  def eedit():
   page.locator("[data-mode=edit]").click();page.locator("[data-key=exposure]").fill("0.45")
   c=page.locator(".editcanvas canvas").bounding_box();page.mouse.move(c["x"]+c["width"]*.35,c["y"]+c["height"]*.4);page.mouse.down();page.mouse.move(c["x"]+c["width"]*.6,c["y"]+c["height"]*.5,steps=20);page.mouse.up()
   before=page.locator(".editcanvas img").get_attribute("src");page.locator("[data-action=edit]").click();wait_text("concluído");assert before!=page.locator(".editcanvas img").get_attribute("src")
   page.screenshot(path=str(base/"02-edit.png"));page.locator("[data-action=restore]").click();assert before==page.locator(".editcanvas img").get_attribute("src");return {"restore_exact":True}
  def eclean():
   page.locator("[data-mode=clean]").click();page.locator("[data-action=clean]").click();wait_text("Confirme autorização");page.locator("#consent").check();page.locator("[data-action=clean]").click();wait_text("concluído")
   target=download_click("[data-action=export]","clean-ui.png");assert Image.open(target).size==Image.open(studio.WEB/"artifact.png").size;page.screenshot(path=str(base/"03-clean.png"));return {"actual_export":True}
  def eoptics():
   page.locator("[data-mode=optic]").click();page.locator("[data-action=optic]").click();wait_text("concluído")
   t=page.locator("#metrics").inner_text();assert "SSIM " in t and "NumPy/OpenCV fallback" in t
   assert page.locator(".grid img").count()==4
   page.screenshot(path=str(base/"04-optics.png"))
   page.locator("#aligned").uncheck();page.locator("[data-action=optic]").click();wait_text("concluído");assert "aguardando análise" in page.locator("#metrics").inner_text()
   return {"metric":t,"aligned_declared_required":True}
  def roundtrip():
   page.locator("#file").set_input_files(str(base/"fixture-original.png"));wait_text("Imagem importada")
   page.locator("#reference").set_input_files(str(base/"fixture-reference.png"));wait_text("Referência importada")
   page.locator("[data-mode=clone]").click();page.locator("[data-action=style]").click();wait_text("concluído")
   old=page.locator(".after").get_attribute("src")
   proj=download_click("#project","project.json")
   j=json.loads(proj.read_text());assert j["result"]==old
   page.locator("#projectFile").set_input_files(str(proj));wait_text("Projeto restaurado");assert page.locator(".after").get_attribute("src")==old
   return {"restored_pixels":True,"project_bytes":proj.stat().st_size,"recipe_retained_in_file":bool(j["recipe"])}
  for n,fn in [("clone/export LUT",eclone),("edit/restore",eedit),("clean/consent/export",eclean),("optics metrics",eoptics),("synthetic project roundtrip",roundtrip)]:call("ui",n,fn)
  res["ui_page_errors"]=errors;ctx.close()
finally:server.shutdown();server.server_close();thread.join(timeout=3);save()
print(json.dumps(res,ensure_ascii=False,indent=2))
