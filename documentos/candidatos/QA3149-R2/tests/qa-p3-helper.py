from pathlib import Path
import json,hashlib,sys
r=Path(__file__).resolve().parent;sys.path.insert(0,str(r))
from app.cor_icc import perfil_p3
from PIL import ImageCms
root=Path(r'C:\Program Files (x86)\Common Files\Adobe\Color\Profiles')
p=root/'Recommended/image-P3.icc';files={'gamma26':root/'DCIP3_D65.icc','pq':root/'HDR_P3_D65_ST2084.icc','srgb':Path(r'C:\Windows\System32\spool\drivers\color\sRGB Color Space Profile.icm'),'malformed':r/'proof-p3/not-a-profile.icc','oversize':r/'proof-p3/oversize-not-profile.icc'}
checks={'valid_profile_helper_byte_exact':perfil_p3(p)==p.read_bytes()}
for k,f in files.items():
 try:perfil_p3(f);checks['helper_reject_'+k]=False
 except ValueError:checks['helper_reject_'+k]=True
out={'schema':'foton.qa3149.p3-file-helper/1','checks':checks,'passed':sum(checks.values()),'total':len(checks),'source_sha256':hashlib.sha256((r/'app/cor_icc.py').read_bytes()).hexdigest(),'scope':'Direct local perfil_p3 other app entrypoint; read-only installed ICC and same synthetic malformed file fixtures; no profile bytes included'}
(r/'proof-p3/helper-proof.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
