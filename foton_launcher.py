"""Entrada absoluta para PyInstaller; autoteste do binário via arquivo."""
import json
import sys
from pathlib import Path
from app.__main__ import main

def smoke(destino):
    from PIL import Image
    from app import fotografia, visao
    a=Image.new("RGBA",(16,16),(80,110,120,255))
    r=fotografia.receita(fotografia.curva([64,128,192]))
    if fotografia.aplicar_lut(a,r).tobytes()!=a.tobytes():
        raise RuntimeError("Falha de LUT identidade")
    deps=visao.disponibilidade()
    if not all(d["disponivel"] for d in deps.values()):
        raise RuntimeError("Dependências ópticas ausentes")
    m=visao.comparar(a,a)
    if abs(m["ssim"]-1)>1e-9 or m["delta_e_2000_medio"]>1e-9:
        raise RuntimeError("Falha nas métricas ópticas")
    with Path(destino).open("x",encoding="utf-8") as f:
        json.dump({"ok":True,"versao":"0.10.0","motores":deps,"metricas":m},f,ensure_ascii=False)
if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--smoke-file":
        try:smoke(sys.argv[2])
        except Exception:sys.exit(1)
    else:main()
