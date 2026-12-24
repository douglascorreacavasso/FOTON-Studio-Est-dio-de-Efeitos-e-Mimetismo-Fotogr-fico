from pathlib import Path
import ctypes as C,ctypes.util,sys,json,base64,io
import numpy as np
from PIL import Image,ImageCms
base=Path(__file__).parent;sys.path.insert(0,str(base/"fonte"));from app import studio
# Build a synthetic, non-device-specific Display P3 ICC profile with local Little CMS.
# D65 white, P3 RGB primaries, sampled sRGB transfer curve. No driver or system profile writes.
lib=C.CDLL(ctypes.util.find_library("lcms2"))
P=C.c_void_p;U=C.c_uint32;I=C.c_int
class xyY(C.Structure):_fields_=[("x",C.c_double),("y",C.c_double),("Y",C.c_double)]
class tri(C.Structure):_fields_=[("Red",xyY),("Green",xyY),("Blue",xyY)]
def sig(name,args,ret):
 fn=getattr(lib,name);fn.argtypes=args;fn.restype=ret;return fn
makecurve=sig("cmsBuildTabulatedToneCurve16",[P,U,C.POINTER(C.c_uint16)],P)
create=sig("cmsCreateRGBProfile",[C.POINTER(xyY),C.POINTER(tri),C.POINTER(P)],P)
alloc=sig("cmsMLUalloc",[P,U],P);setascii=sig("cmsMLUsetASCII",[P,C.c_char_p,C.c_char_p,C.c_char_p],I);write=sig("cmsWriteTag",[P,U,P],I)
save=sig("cmsSaveProfileToMem",[P,P,C.POINTER(U)],I);close=sig("cmsCloseProfile",[P],I);freecurve=sig("cmsFreeToneCurve",[P],None);freemlu=sig("cmsMLUfree",[P],None)
x=np.linspace(0,1,4096);y=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4);table=(C.c_uint16*len(x))(*np.round(y*65535).astype(int))
curve=makecurve(None,len(x),table);assert curve
curves=(P*3)(curve,curve,curve);white=xyY(.3127,.329,1);rgb=tri(xyY(.68,.32,1),xyY(.265,.69,1),xyY(.15,.06,1));profile=create(C.byref(white),C.byref(rgb),curves);assert profile
desc=alloc(None,1);assert setascii(desc,b"en",b"US",b"Display P3 synthetic QA")
assert write(profile,0x64657363,desc)
length=U();assert save(profile,None,C.byref(length));buf=C.create_string_buffer(length.value);assert save(profile,buf,C.byref(length));icc=buf.raw
close(profile);freemlu(desc);freecurve(curve)
(base/"display-p3-synthetic.icc").write_bytes(icc)
p=ImageCms.ImageCmsProfile(io.BytesIO(icc));name=ImageCms.getProfileName(p).strip();assert "Display P3" in name
original=Image.open(base/"fixture-original.png").convert("RGBA");j=studio.process({"action":"p3","image":studio.pack(original),"profile":base64.b64encode(icc).decode()})
out=Image.open(io.BytesIO(base64.b64decode(j["image"].split(",",1)[1])));assert out.info["icc_profile"]==icc
back=ImageCms.profileToProfile(out.convert("RGB"),p,ImageCms.createProfile("sRGB"),outputMode="RGB")
mae=float(np.mean(abs(np.asarray(back).astype(float)-np.asarray(original.convert("RGB")).astype(float))));assert mae<2
try:studio.process({"action":"p3","image":studio.pack(original),"profile":base64.b64encode(studio.cor_icc.srgb()).decode()});raise AssertionError("non-P3 accepted")
except ValueError:pass
out.save(base/"p3-api.png",icc_profile=icc)
res={"profile_name":name,"profile_bytes":len(icc),"p3_white_and_primaries":"D65, (0.68,0.32),(0.265,0.69),(0.15,0.06)","roundtrip_MAE_srgb":mae,"embedded_exact":True,"non_p3_rejected":True,"fixture_only":True}
(base/"p3-validation.json").write_text(json.dumps(res,indent=2));print(json.dumps(res))
