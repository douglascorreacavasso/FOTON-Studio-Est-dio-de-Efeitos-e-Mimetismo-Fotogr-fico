import os,sys,hashlib,json,time
from pathlib import Path
ROOT=Path(__file__).parent
sys.path.insert(0,os.environ['FOTON_SOURCE'])
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np,cv2
from PIL import Image,ImageDraw
from app import visao
cv2.setNumThreads(1)
p=json.loads((ROOT/'preregister.json').read_text())
assert p['seeds']==[5021,5022,5023]
def sha(x):return hashlib.sha256(x).hexdigest()
def build(i):
 y,x=np.mgrid[0:96,0:128]
 if i==0:
  a=np.stack([55+0.9*x+0.3*y,44+0.8*x+0.5*y,70+0.4*x+0.6*y],axis=-1)
  a[((x-38)**2+(y-31)**2)<20**2]=[175,82,45]
  a[(x>82)&(x<114)&(y>20)&(y<78)]=[43,159,197]
 elif i==1:
  a=np.zeros((96,128,3))+[42,65,90]
  a[(x>=25)&(x<101)&(y>=18)&(y<77)]=[201,190,155]
  a[(x>=30)&(x<96)&(y>=22)&(y<74)&((x%9==0)|(y%11==0))]=[32,63,87]
  a[np.abs(y-0.42*x-17)<1.3]=[245,80,74]
 else:
  a=np.stack([95+20*np.sin(x/4)+15*np.cos(y/5),107+20*np.sin(y/3),135+23*np.cos((x+y)/7)],axis=-1)
  a[((x-79)**2+(y-51)**2)<29**2]=[165,120,52]
  a[(x>7)&(x<35)&(y>65)&(y<80)]=[53,178,127]
 return np.clip(np.rint(a),0,255).astype(np.uint8)
def met(q,gt,edge):
 err=q.astype(np.float64)-gt.astype(np.float64)
 return {'mae':float(np.abs(err).mean()),'rmse':float(np.sqrt((err**2).mean())),'edge_mae':float(np.abs(err[edge]).mean())}
rows=[]; all_preserve=True
sheet=Image.new('RGB',(4*256,3*222+46),(12,22,34))
draw=ImageDraw.Draw(sheet)
draw.text((12,10),'FOTON | Reducao de ruido - teste autoral nativo OpenCV (nao GUI)',fill=(150,235,243))
for i,seed in enumerate(p['seeds']):
 gt=build(i)
 rng=np.random.default_rng(seed)
 noisy=np.clip(np.rint(gt.astype(np.float64)+rng.normal(0,16,gt.shape)),0,255).astype(np.uint8)
 input_img=Image.fromarray(noisy).convert('RGBA')
 digest=sha(input_img.tobytes())
 lum=cv2.cvtColor(gt,cv2.COLOR_RGB2GRAY).astype(np.int16)
 edge=np.zeros(lum.shape,dtype=np.uint8)
 edge[:,:-1]|=(np.abs(np.diff(lum,axis=1))>=20)
 edge[:-1,:]|=(np.abs(np.diff(lum,axis=0))>=20)
 edge=cv2.dilate(edge,np.ones((3,3),np.uint8))>0
 assert edge.any()
 t=time.perf_counter();cand=visao.reduzir_ruido(input_img,30);ms=(time.perf_counter()-t)*1000
 assert cand.mode=='RGBA' and cand.size==input_img.size and cand.getchannel('A').getextrema()==(255,255)
 gauss=cv2.GaussianBlur(noisy,(3,3),0)
 native=np.asarray(cand.convert('RGB'))
 clean=Image.fromarray(gt).convert('RGBA'); ch=sha(clean.tobytes())
 clean_out=visao.reduzir_ruido(clean,30)
 clean_mae=float(np.abs(np.asarray(clean_out,dtype=np.float64)-np.asarray(clean,dtype=np.float64)).mean())
 all_preserve &= digest==sha(input_img.tobytes()) and ch==sha(clean.tobytes())
 vals={k:met(z,gt,edge) for k,z in [('identity',noisy),('gaussian',gauss),('native',native)]}
 rows.append({'scene':i+1,'seed':seed,'ground_truth_sha256':sha(gt.tobytes()),'noisy_sha256':sha(noisy.tobytes()),'edge_pixels':int(edge.sum()),'metrics':vals,'clean_rgba_mae':clean_mae,'native_ms':ms})
 for j,(label,z) in enumerate([('Truth',gt),('Identity / noise',noisy),('Gaussian 3x3',gauss),('Native bilateral 30',native)]):
  im=Image.fromarray(z); im.save(ROOT/f'scene-{i+1}-{j}.png')
  x=j*256;yy=32+i*222
  sheet.paste(im.resize((256,192),Image.Resampling.NEAREST),(x,yy))
  draw.text((x+5,yy+194),f'{i+1} {label}',fill=(220,236,245))
  if j:draw.text((x+5,yy+207),f'RMSE {vals[("identity","gaussian","native")[j-1]]["rmse"]:.2f}',fill=(120,222,236))
try:
 visao.reduzir_ruido(Image.new('RGBA',(128,96),(40,60,70,128)),30)
 refused=False
except ValueError:refused=True
checks={'all_candidate_rmse_below_identity':all(r['metrics']['native']['rmse']<r['metrics']['identity']['rmse'] for r in rows),'all_candidate_mae_below_identity':all(r['metrics']['native']['mae']<r['metrics']['identity']['mae'] for r in rows),'mean_candidate_rmse_at_most_gaussian':sum(r['metrics']['native']['rmse'] for r in rows)<=sum(r['metrics']['gaussian']['rmse'] for r in rows),'all_edge_mae_at_most_gaussian':all(r['metrics']['native']['edge_mae']<=r['metrics']['gaussian']['edge_mae'] for r in rows),'clean_rgba_mean_mae_at_most_1':float(np.mean([r['clean_rgba_mae'] for r in rows]))<=1,'nonopaque_rgba_refusal':refused,'all_original_bytes_unchanged':bool(all_preserve)}
sheet.save(ROOT/'denoise-native-AB.png')
proof={'schema':'foton.authorial.denoise.proof.v1','decision':'approved-limited' if all(checks.values()) else 'rejected','checks':checks,'scenes':rows,'prereg_sha256':sha((ROOT/'preregister.json').read_bytes()),'engine':{'cv2':cv2.__version__,'threads':cv2.getNumThreads(),'skimage':visao.disponibilidade()['skimage']['disponivel']},'source':'existing native cv2 bilateral filter, no source change','sheet_sha256':sha((ROOT/'denoise-native-AB.png').read_bytes()),'scope':'authorial synthetic source truth, no real photo, no GUI or installer; no retuning'}
(ROOT/'proof.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
print(json.dumps(proof))
