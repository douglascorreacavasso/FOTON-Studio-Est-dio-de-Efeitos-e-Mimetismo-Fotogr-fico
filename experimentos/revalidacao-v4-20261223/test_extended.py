from pathlib import Path
import sys,threading,json
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from PIL import Image
base=Path(__file__).parent;sys.path.insert(0,str(base/"fonte"));from app import studio
patched="--patched" in sys.argv
server=ThreadingHTTPServer(("127.0.0.1",0),studio.Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();url=f"http://127.0.0.1:{server.server_port}"
res={"patched":patched}
try:
 with sync_playwright() as pw:
  ctx=pw.chromium.launch_persistent_context(str(base/("edge_extra_patch" if patched else "edge_extra")),executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",headless=True,chromium_sandbox=True,viewport={"width":1440,"height":900},accept_downloads=True,downloads_path=str(base),args=["--disable-background-networking","--disable-sync","--no-first-run","--disable-default-apps"])
  ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(url+"/") else route.abort())
  page=ctx.pages[0];errors=[];page.on("pageerror",lambda e:errors.append(str(e)));page.goto(url);page.wait_for_selector(".compare")
  def wait(s):page.wait_for_function("(s)=>document.querySelector('#message').textContent.includes(s)",arg=s,timeout=30000)
  def dl(sel,name):
   with page.expect_download(timeout=30000) as d:page.locator(sel).click()
   p=base/name;d.value.save_as(p);return p
  page.locator("[data-action=style]").click();wait("concluído");original_lut=dl("[data-action=lut]","before-reopen.cube").read_text()
  proj=dl("#project","reopen-project.json")
  page.locator("#projectFile").set_input_files(str(proj));wait("Projeto restaurado")
  if patched:
   after=dl("[data-action=lut]","after-reopen.cube").read_text();res["recipe_reopen"]={"same_LUT":after==original_lut};assert after==original_lut
   # Malformed recipe must be refused without changing current result.
   malformed=json.loads(proj.read_text());malformed["recipe"]["lut"][0][0]=999;bad=base/"bad-recipe-project.json";bad.write_text(json.dumps(malformed));before=page.locator(".after").get_attribute("src")
   page.locator("#projectFile").set_input_files(str(bad));wait("Receita LUT inválida");assert page.locator(".after").get_attribute("src")==before;res["invalid_recipe"]={"rejected_no_state_change":True}
   page.locator("#projectFile").set_input_files(str(proj));wait("Projeto restaurado")
  else:
   page.locator("[data-action=lut]").click();wait("Clone primeiro");res["recipe_reopen"]={"same_LUT":False,"reason":"restore discarded persisted LUT"}
  if patched:
   page.locator("[data-mode=edit]").click();before=page.locator(".editcanvas img").get_attribute("src")
   page.locator("[data-key=exposure]").fill("0.25");page.locator("[data-action=edit]").click();wait("concluído")
   edited=page.locator(".editcanvas img").get_attribute("src");assert edited!=before
   hist=dl("#project","history-project.json");h=json.loads(hist.read_text());assert h["mode"]=="edit" and h["history"][0]["image"]==before
   h["history"][0]["label"]="<b>external label</b>";hist.write_text(json.dumps(h))
   page.locator("[data-mode=clone]").click();page.locator("#projectFile").set_input_files(str(hist));wait("Projeto restaurado")
   assert page.locator("[data-mode=edit]").evaluate("(e)=>e.classList.contains('active')") and page.locator(".editcanvas img").get_attribute("src")==edited
   assert page.locator(".history button").first.inner_text()=="Ajuste aplicado"
   page.locator("[data-action=undo]").first.click();assert page.locator(".editcanvas img").get_attribute("src")==before
   res["history_reopen"]={"undo_exact":True,"mode_restored":True,"untrusted_label_ignored":True}
  page.locator("[data-mode=optic]").click()
  with page.expect_download(timeout=30000) as d:page.locator("#profileFile").set_input_files(str(base/"display-p3-synthetic.icc"))
  out=base/"p3-ui.png";d.value.save_as(out);assert Image.open(out).info["icc_profile"]==(base/"display-p3-synthetic.icc").read_bytes();res["P3_UI"]={"embedded_exact":True}
  page.locator("#file").set_input_files(str(base/"fixture-original.png"));wait("Imagem importada")
  page.locator("#reference").set_input_files(str(base/"fixture-reference.png"));wait("Referência importada")
  downloads=[];page.on("download",lambda d:downloads.append(d))
  page.locator("#batch").set_input_files([str(base/"fixture-original.png"),str(base/"fixture-reference.png")]);wait("Lote concluído: 2/2")
  for i,d in enumerate(downloads):d.save_as(base/("batch-"+str(i)+".png"))
  assert len(downloads)==2 and all(Image.open(base/("batch-"+str(i)+".png")).size==(128,96) for i in range(2));res["batch_UI"]={"count":len(downloads),"dimensions":[128,96]}
  res["page_errors"]=errors;assert not errors;ctx.close()
finally:server.shutdown();server.server_close();thread.join(timeout=3);(base/("extended-patched.json" if patched else "extended-baseline.json")).write_text(json.dumps(res,indent=2));print(json.dumps(res))
