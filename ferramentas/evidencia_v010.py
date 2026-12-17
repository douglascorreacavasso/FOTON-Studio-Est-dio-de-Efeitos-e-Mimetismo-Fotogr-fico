"""Evidência de rodada em fotografias reais; não confundir com validação de fidelidade geral."""
import hashlib,json,resource,subprocess,sys,time
from pathlib import Path
from PIL import Image
from app import imagens_grandes,ajustes,cor_icc
from skimage import data

def bench(path,motor):
    start=time.perf_counter()
    im,used=imagens_grandes.previa(path,1600,motor)
    if used!=motor:raise RuntimeError("Fallback inesperado")
    print(json.dumps({"motor":used,"segundos":time.perf_counter()-start,"rss_pico_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"dimensoes":im.size,"hash_pixels":hashlib.sha256(im.tobytes()).hexdigest()}))

def find(w,txt):
    for c in w.winfo_children():
        try:
            if str(c.cget("text"))==txt:return c
        except Exception:pass
        found=find(c,txt)
        if found:return found

def main():
    path,p3,out=map(Path,sys.argv[1:4]);out.mkdir(exist_ok=True)
    with Image.open(path) as a:size=list(a.size)
    if size[0]*size[1]<20_000_000:raise RuntimeError("Fotografia de alta resolução exigida.")
    runs=[]
    for engine in ("pillow","vips"):
        for _ in range(3):
            runs.append(json.loads(subprocess.check_output([sys.executable,"-m","ferramentas.evidencia_v010","--bench",str(path),engine],text=True)))
    report={"foto_grande":{"dimensoes":size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"fonte":"Wikimedia Commons / NASA ISS075-E-60500"},"benchmark":runs,"fotos":[]}
    perfil=cor_icc.perfil_p3(p3)
    for nome,arr in (("astronaut",data.astronaut()),("coffee",data.coffee())):
        a=Image.fromarray(arr).convert("RGBA");d=ajustes.Documento(a);h0=d.hash()
        d.adicionar({"tipo":"ajuste","receita":[{"op":"brilho","valor":1.2}],"selecao":{"tipo":"laco","pontos":[[10,10],[200,10],[200,200]]}})
        d.adicionar({"tipo":"pincel","pontos":[[100,100],[150,130]],"cor":[255,180,40],"raio":12,"opacidade":.5,"dureza":.6,"pressao":.8,"selecao":None})
        h=d.hash();d.desfazer();undo=d.hash();d.refazer();assert d.hash()==h and h!=h0 and undo!=h
        p=out/(nome+".foton");d.salvar(p);e=ajustes.Documento.abrir(p);assert e.hash()==h
        m=ajustes.varinha(a,20,20,25);assert m.getpixel((20,20))==255
        dest=out/(nome+"-P3.png");cor_icc.exportar(e.render(),dest,perfil)
        with Image.open(dest) as im:assert im.info["icc_profile"]==perfil
        converted,msg=cor_icc.abrir_srgb(dest);assert "embutido" in msg
        report["fotos"].append({"nome":nome,"dimensoes":a.size,"original":h0,"render":h,"reaberto":e.hash(),"undo":undo,"icc_p3_sha256":hashlib.sha256(perfil).hexdigest(),"varinha_pixels":m.histogram()[255]})
    import tkinter as tk
    from app.tema import instalar
    from app.mesa_ajustes import abrir_mesa
    from PIL import ImageGrab
    root=tk.Tk();root.geometry("1250x850+0+0");instalar(root,"#43E6D5")
    root.update()
    for nome,arr in (("astronaut",data.astronaut()),("coffee",data.coffee())):
        w=abrir_mesa(root,Image.fromarray(arr).convert("RGBA"));w.geometry("1200x800+20+20");w.update()
        find(w,"Adicionar ajuste").invoke();w.update()
        # Exercise actual canvas event handlers; screenshot from X framebuffer.
        def canv(parent):
            for c in parent.winfo_children():
                if isinstance(c,tk.Canvas):return c
                r=canv(c)
                if r:return r
        c=canv(w);cx,cy=c.winfo_width()//2,c.winfo_height()//2
        c.event_generate("<ButtonPress-1>",x=cx-50,y=cy-50)
        c.event_generate("<B1-Motion>",x=cx+50,y=cy-50)
        c.event_generate("<B1-Motion>",x=cx+40,y=cy+50)
        c.event_generate("<ButtonRelease-1>",x=cx+40,y=cy+50);w.update()
        find(w,"Adicionar ajuste").invoke();w.update()
        x,y=w.winfo_rootx(),w.winfo_rooty()
        ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height())).save(out/(nome+"-tela.png"))
        w.destroy()
    root.destroy()
    (out/"resultado.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("FOTON_EVIDENCIA="+json.dumps(report))

if __name__=="__main__":
    if sys.argv[1]=="--bench":bench(sys.argv[2],sys.argv[3])
    else:main()
