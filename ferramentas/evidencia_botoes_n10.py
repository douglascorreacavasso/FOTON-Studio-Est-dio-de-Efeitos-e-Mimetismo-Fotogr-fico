"""Capturas do FOTON executado no ponto de entrada real (Xvfb na CI).
A única simulação é a seleção do arquivo sintético pelo diálogo de teste.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from hashlib import sha256
import json, os, sys, time
import tkinter as tk
from tkinter import ttk, filedialog
from PIL import Image, ImageDraw, ImageGrab
from app.botoes_n10 import material, contraste, CamadaN10, CLASSES
from app.__main__ import main as foton_main

def find(w, text):
    for c in w.winfo_children():
        try:
            if str(c.cget("text"))==text:return c
        except (tk.TclError,AttributeError):pass
        found=find(c,text)
        if found is not None:return found
    return None

def shot(w,path):
    w.update_idletasks();w.update();time.sleep(.08);w.update()
    x,y=w.winfo_rootx(),w.winfo_rooty()
    ImageGrab.grab(bbox=(x,y,x+w.winfo_width(),y+w.winfo_height())).save(path)

def pixel_hash(path):return sha256(path.read_bytes()).hexdigest()

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    checks={}
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"fixture.png"
        img=Image.new("RGB",(640,420),"#102239");d=ImageDraw.Draw(img)
        for i in range(16):
            d.rectangle((i*40,0,i*40+39,419),fill=(16+8*i,48+6*i,96+8*i))
        d.ellipse((70,72,310,312),fill="#36BED1",outline="#BCF1FF",width=5)
        d.rounded_rectangle((342,135,560,330),radius=12,fill="#5F7385",outline="#EBE6D7",width=5)
        img.save(path);h0=pixel_hash(path)
        def exercise(root):
            root.geometry("1400x960+10+10");root.update()
            abrir=find(root,"Abrir imagem");toggle=find(root,"Botões N10");aplicar=find(root,"Aplicar ajustes");restaurar=find(root,"Restaurar original")
            assert all(b is not None for b in (abrir,toggle,aplicar,restaurar))
            assert "disabled" not in toggle.state(),toggle.state()
            assert abrir.winfo_class()=="TButton"
            assert aplicar.cget("style")=="Accent.TButton"
            with patch.object(filedialog,"askopenfilename",return_value=str(path)):abrir.invoke()
            root.update()
            shot(root,out/"principal-classico.png")
            w=root.winfo_width();h=root.winfo_height()
            heights={b.cget("text"):b.winfo_height() for b in (abrir,aplicar,restaurar)}
            ultimo=find(root,"Ensaios MOTRIZ (HAT-L / Depth)")
            assert ultimo is not None
            def visivel(b):
                parent=b.nametowidget(b.winfo_parent())
                return b.winfo_ismapped() and b.winfo_height()>1 and b.winfo_rooty()+b.winfo_height()<=parent.winfo_rooty()+parent.winfo_height()
            assert visivel(ultimo),"Ação final oculta no clássico."
            toggle.invoke();root.update()
            assert aplicar.cget("style")==CLASSES["vidro"]
            assert restaurar.cget("style")==CLASSES["metal"]
            assert (w,h)==(root.winfo_width(),root.winfo_height())
            assert visivel(ultimo),"Ação final oculta no N10."
            newheights={b.cget("text"):b.winfo_height() for b in (abrir,aplicar,restaurar)}
            assert all(newheights[k]<=heights[k]+2 for k in heights),(heights,newheights)
            checks.update({"acao_final_visivel":True,"altura_classico":heights,"altura_n10":newheights})
            shot(root,out/"principal-n10.png")
            # Exercita ttk nativo, foco e ativação por espaço; callback de restaurar protegido.
            original=restaurar.cget("command");calls=[]
            restaurar.configure(command=lambda:calls.append("ativado"))
            root.focus_force();restaurar.focus_set();root.update()
            assert root.focus_get()==restaurar
            restaurar.state(["focus","!active","!pressed"]);shot(restaurar,out/"botao-foco.png")
            # Estados ttk reais (sem imagem simulada ou substituição do widget).
            restaurar.state(["!focus","active","!pressed"]);shot(restaurar,out/"botao-hover.png")
            restaurar.state(["pressed"]);shot(restaurar,out/"botao-pressionado.png")
            restaurar.state(["!pressed","!active","disabled"]);shot(restaurar,out/"botao-desativado.png")
            restaurar.invoke();assert not calls
            restaurar.state(["!disabled","!active","!pressed","focus"])
            # Tcl binding de espaço da classe ttk.Button, não chama o comando diretamente.
            restaurar.event_generate("<KeyPress-space>");root.update()
            restaurar.event_generate("<KeyRelease-space>");root.update()
            # Alguns builds de Tk agendam a conclusão a 100 ms.
            limit=time.monotonic()+.6
            while not calls and time.monotonic()<limit:time.sleep(.02);root.update()
            assert calls==["ativado"],calls
            restaurar.configure(command=original)
            aplicar.invoke();root.update();restaurar.invoke();root.update()
            checks.update({"teclado_espaco":True,"desativado_sem_callback":True,"aplicar_restaurar":True,
                           "original_preservado":pixel_hash(path)==h0,"dimensoes":[w,h]})
            # Abre a segunda tela pelo botão real; mesmo estilo propagado.
            editor=find(root,"Editor não destrutivo");editor.invoke();root.update()
            child=next(c for c in root.winfo_children() if isinstance(c,tk.Toplevel) and "Ajustes" in c.title())
            child.geometry("1200x800+30+30");child.update()
            add=find(child,"Adicionar ajuste");undo=find(child,"Desfazer")
            assert add.cget("style")==CLASSES["vidro"];assert undo.cget("style")==CLASSES["metal"]
            add.invoke();child.update();shot(child,out/"editor-n10.png")
            toggle.invoke();root.update();child.update()
            assert not str(add.cget("style")).startswith("FotonN10")
            shot(child,out/"editor-classico.png")
            undo.invoke();child.update()
            assert not str(aplicar.cget("style")).startswith("FotonN10")
            checks.update({"segundo_editor":True,"reversao_visual":True,"original_preservado":pixel_hash(path)==h0})
            child.destroy()
            # Se ttk não suportar imagem de elemento, registro mantém o estilo anterior.
            with patch.object(CamadaN10,"_instalar",side_effect=tk.TclError("teste fallback")):
                fallback=CamadaN10(root);assert not fallback.available
                before=restaurar.cget("style");fallback.registrar(restaurar);assert not fallback.ativar(True)
                assert restaurar.cget("style")==before
            checks["fallback"]=True
            root.destroy()
        os.environ["FOTON_DADOS"]=str(Path(tmp)/"dados")
        # Entra pela função main original e conduz a janela que ela própria constrói.
        with patch.object(tk.Tk,"mainloop",exercise),patch.object(sys,"argv",["foton"]):
            foton_main()
    for key in ("original_preservado","segundo_editor","reversao_visual","fallback"):assert checks[key]
    captures={p.name:pixel_hash(p) for p in sorted(out.glob("*.png"))}
    assert captures["principal-n10.png"]!=captures["principal-classico.png"]
    assert captures["editor-n10.png"]!=captures["editor-classico.png"]
    assert len({captures[k] for k in ("botao-foco.png","botao-hover.png","botao-pressionado.png","botao-desativado.png")})==4
    report={"escopo":"Captura real Tk/ttk em Xvfb, fixture sintética; sombreamento 2D aproximado, não path tracing.",
            "checks":checks,"capturas_sha256":captures}
    (out/"resultado.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))

if __name__=="__main__":main()
