"""CAIN R19 creative photographic recipe search: deterministic native operators, measured safety, explicit local feedback only."""
import io,json,hashlib,sqlite3,subprocess,os,shutil,sys,uuid,itertools,math
from pathlib import Path
from contextlib import closing
from PIL import Image,ImageStat
from .effects import aplicar,erro,MAX_PIXELS
from .graph import hash_image,serial
ROOT=Path(__file__).resolve().parent
PINS={'R17/engine/goal.js':'45734f8c657b793bf17305d0d8512cf02e9d2e4388ce984a95ff570fb4a9950c','R17/engine/translate.js':'74e482f3ead0b13440cd1c863eadf080524e3ac5518e06cf64c453b167979c2b','R17/engine/contract.js':'8f909f7306be89284aaa9753c7c568377b8e693a509690b0af4953503f941cae','R18/engine/contract.js':'2c97fde2928b5cb6d2c1a0918c3d886ff6f9be7609805ffc0ec80d635b9c464e','R19/engine/contract.js':'59f4b0bc42d8b42200a9d29c955283917bea2951ecff56ed8a622fa154efde08'}
def digest(x):return hashlib.sha256(serial(x).encode()).hexdigest()
def file_sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def project_key(original,target=None):return digest({'app':'FOTON','original':hash_image(original),'target':hash_image(target) if target else None})
def ev(a,row,depth=0):
 if depth>31 or not isinstance(a,dict):raise ValueError('AST')
 if a.get('op')=='const' and a.get('v') in (0,1):return a['v']
 if a.get('op')=='var' and type(a.get('i')) is int and 0<=a['i']<3:return(row>>a['i'])&1
 if a.get('op')=='nand':return 1-(ev(a['a'],row,depth+1)&ev(a['b'],row,depth+1))
 raise ValueError('Operador CAIN inválido')
class Memory:
 def __init__(self,path):self.path=Path(path);self.issued={}
 def connect(self):
  self.path.parent.mkdir(parents=True,exist_ok=True);c=sqlite3.connect(self.path,timeout=10)
  c.execute('CREATE TABLE IF NOT EXISTS feedback(project TEXT NOT NULL, session TEXT NOT NULL, candidate TEXT NOT NULL, features INTEGER NOT NULL CHECK(features BETWEEN 0 AND 7), accepted INTEGER NOT NULL CHECK(accepted IN (0,1)), receipt TEXT NOT NULL, output_sha TEXT NOT NULL, PRIMARY KEY(project,session,candidate))');return c
 def history(self,key):
  if not self.path.exists():return []
  with closing(self.connect()) as c:return [{'row':a,'accepted':bool(b)} for a,b in c.execute('SELECT features,accepted FROM feedback WHERE project=? ORDER BY rowid DESC LIMIT 64',(key,))]
 def record(self,original,target,batch,candidate_id,accepted):
  if type(accepted) is not bool or batch['project']!=project_key(original,target) or self.issued.get(batch.get('session'))!=digest(batch):raise ValueError('Projeto diferente, proposta não emitida ou feedback inválido')
  row=next((v for v in batch['proposals'] if v['candidate']==candidate_id),None)
  if not row or not row['gate']['pass'] or hash_image(aplicar(original,row['recipe']))!=row['output_sha']:raise ValueError('Candidata indisponível ou alterada')
  with closing(self.connect()) as c,c:
   cur=c.execute('INSERT INTO feedback VALUES(?,?,?,?,?,?,?)',(batch['project'],batch['session'],candidate_id,row['features'],int(accepted),row['gate']['receipt'],row['output_sha']))
   if cur.rowcount!=1:raise ValueError('Feedback não registrado')
  return True
def engine(data):
 for rel,h in PINS.items():
  if file_sha(ROOT/'cain-r19'/rel)!=h:raise RuntimeError('Motor CAIN R19 alterado')
 # Windows native runtime must be explicitly present. No remote fallback.
 node=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'nodejs/node.exe'
 if not node.is_file():
  # Development/test only: system node path, no downloads; explicit absence aborts.
  p=shutil.which('node')
  if not p:raise RuntimeError('CAIN R19 requer Node.js local; nenhuma proposta foi alterada.')
  node=Path(p)
 cp=subprocess.run([str(node),str(ROOT/'cain_runner.cjs')],input=json.dumps(data).encode(),capture_output=True,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 if cp.returncode:raise RuntimeError('CAIN R19 recusou a solicitação: '+cp.stderr.decode(errors='replace')[:150])
 x=json.loads(cp.stdout)
 if x.get('engine')!='CAIN-R19' or not x.get('receipt_retained') or any(ev(x['ast'],i)!=(i==7) for i in range(8)):raise RuntimeError('Recibo finito não verificado')
 if set(row['candidate'] for row in x['candidates'])!=set(row['candidate'] for row in data['candidates']):raise RuntimeError('Candidatas divergentes')
 for row in x['candidates']:
  expected=next(a for a in data['candidates'] if a['candidate']==row['candidate'])
  if row['checks']!=expected['checks'] or row['pass']!=all(expected['checks']):raise RuntimeError('Gate divergente')
 return x
def preview(im):
 x=im.convert('RGBA');x.thumbnail((256,256),Image.Resampling.LANCZOS);return x
def clipping(im):
 hist=im.convert('RGB').histogram();n=im.width*im.height*3
 return sum(hist[i]+hist[i+255] for i in (0,256,512))/n
def recipe(*pairs):return [{'op':k,'valor':round(float(v),4)} for k,v in pairs]
def family(r):
 names={x['op'] for x in r}
 return 'Tom e cor' if names=={'brilho','contraste','saturacao'} else 'Tom e definição' if names=={'brilho','contraste','nitidez'} else 'Cor e definição'
def features(r):return {'Tom e cor':0,'Tom e definição':1,'Cor e definição':2}[family(r)]|(4 if r[0]['op']=='contraste' else 0)
def propose(original,target=None,memory=None):
 if original.width*original.height>MAX_PIXELS:raise ValueError('Imagem grande')
 original=original.convert('RGBA');a=preview(original);t=None
 if target is not None:
  target=target.convert('RGBA')
  if target.size!=original.size or target.getchannel('A').tobytes()!=original.getchannel('A').tobytes():raise ValueError('Referência alinhada e alfa idêntico exigidos')
  t=preview(target)
 stats=ImageStat.Stat(a.convert('L'));mean=stats.mean[0];std=stats.stddev[0];key=project_key(original,target)
 if std<3:return {'status':'abstain_insufficient_visual_variance','project':key,'proposals':[],'baseline':{'evaluation_count':0},'creative_evaluation_count':0,'no_auto_apply':True}
 # Equal data and budget: 12 primitive/sequential baseline recipes vs 12 composed/permuted recipes.
 # Both use same three operator strengths derived from original/target luma, contrast and color.
 if t:
  targetstats=ImageStat.Stat(t.convert('L'));br=max(.78,min(1.30,targetstats.mean[0]/max(mean,1)));co=max(.80,min(1.30,targetstats.stddev[0]/max(std,1)))
  # Avoid identity-only routes; mild independent candidates, not learned parameters.
  br=br if abs(br-1)>.015 else 1.08;co=co if abs(co-1)>.015 else 1.10
 else:br=1.045 if mean<125 else .97;co=1.055 if std<70 else 1.025
 sat=max(.83,min(1.22,ImageStat.Stat(t.convert('HSV')).mean[1]/max(ImageStat.Stat(a.convert('HSV')).mean[1],1))) if t else 1.055;sharp=1.11
 ops=[('brilho',br),('contraste',co),('saturacao',sat),('nitidez',sharp)]
 baseline=[recipe(x) for x in ops]+[recipe(x,y) for x,y in itertools.combinations(ops,2)]+[recipe(('brilho',.92 if br>1 else 1.10)),recipe(('saturacao',.82))]
 # Native R19 known combinations remain the explicitly identified fallback.
 groups=(ops[:3],[ops[0],ops[1],ops[3]],[ops[0],ops[2],ops[3]])
 known=[recipe(*x) for group in groups for x in list(itertools.permutations(group,3))[:4]]
 route='CAIN R24';planning=[]
 try:
  from .planning_r24 import proposals as plan_r24
  creative,planning=plan_r24(groups)
 except (ValueError,OSError,RuntimeError,subprocess.TimeoutExpired,KeyError) as e:
  creative=known;route='R19 known fallback'
 assert len(baseline)==len(creative)==12
 identity=hash_image(a);base_error=erro(a,t) if t else None;base_clip=clipping(a);clip_limit=max(.035,clipping(t)-base_clip+.01) if t else .035
 b=[];seen=set()
 for r in baseline:
  im=aplicar(a,r);h=hash_image(im);seen.add(h)
  b.append({'recipe':r,'preview_sha':h,'target_error':erro(im,t) if t else None,'source_delta':erro(im,a),'clip_delta':clipping(im)-base_clip})
 out=[]
 for r in creative:
  im=aplicar(a,r);h=hash_image(im);delta=erro(im,a);err=erro(im,t) if t else None;clip_delta=clipping(im)-base_clip
  # Using actual rendered pixels; no hidden quality labels or model weights.
  novelty=h!=identity and h not in seen and delta>=.005
  check=[im.size==a.size and im.getchannel('A').tobytes()==a.getchannel('A').tobytes(),novelty,clip_delta<=clip_limit and (err+0.002<base_error if t else delta<=.20)]
  cid=digest({'project':key,'recipe':r,'preview_sha':h})
  out.append({'candidate':cid,'recipe':r,'family':family(r),'preview_sha':h,'features':features(r),'checks':check,'target_error':err,'source_delta':delta,'clip_delta':clip_delta})
  seen.add(h)
 history=memory.history(key) if memory else []
 g=engine({'project':key,'candidates':[{'candidate':x['candidate'],'features':x['features'],'checks':x['checks']} for x in out],'feedback':history});gate={x['candidate']:x for x in g['candidates']}
 good=[{**x,'gate':gate[x['candidate']]} for x in out if gate[x['candidate']]['pass']]
 good.sort(key=lambda x:(-(x['gate']['preference_score'] if x['gate']['preference_score'] is not None else .5),x['target_error'] if t else abs(x['source_delta']-.06),x['clip_delta']))
 selected=[];output_seen=set();family_seen=set();preview_seen=[]
 # Prioritize at least one actual distinct operator family before revisiting permutations.
 ordered=[]
 for x in good:
  if x['family'] not in family_seen:ordered.append(x);family_seen.add(x['family'])
 ordered.extend(x for x in good if x not in ordered)
 family_seen.clear()
 for x in ordered:
  if len(selected)>=3:break
  thumb=aplicar(a,x['recipe'])
  if any(erro(thumb,z)<.002 for z in preview_seen):continue
  full=aplicar(original,x['recipe']);full_sha=hash_image(full);full_err=erro(full,target) if target else None
  if full_sha in output_seen or full.size!=original.size or full.getchannel('A').tobytes()!=original.getchannel('A').tobytes():continue
  if clipping(full)-clipping(original)> (max(.035,clipping(target)-clipping(original)+.01) if target else .035):continue
  if target and full_err+0.002>=erro(original,target):continue
  if not target and erro(full,original)>.20:continue
  output_seen.add(full_sha);family_seen.add(x['family']);preview_seen.append(thumb);selected.append({**x,'output_sha':full_sha,'full_target_error':full_err,'preview_receipt_only':True})
 base_best=min((x['target_error'] for x in b),default=None) if t else None
 # Input is unmodified; user must explicitly choose one preview or reject.
 batch={'status':'proposals' if selected else 'abstain_no_safe_novel_candidate','project':key,'session':uuid.uuid4().hex,'original_sha':hash_image(original),'target_sha':hash_image(target) if target else None,'baseline':{'evaluation_count':len(b),'recipes':b,'best_target_error':base_best},'creative_evaluation_count':len(out),'selected_structural_families':sorted(family_seen),'creative_candidates':out,'proposals':selected,'gate_proof':{k:v for k,v in g.items() if k!='candidates'},'full_baseline_identity_error':erro(original,target) if target else None,'clip_limit':clip_limit,'no_auto_apply':True,'training':False,'planning_engine':route,'planning_receipts':planning,'scope':'R24 plans local deterministic image effects; R19 finite gate verifies measurements, not aesthetic truth'}
 if memory is not None and selected:
  memory.issued[batch['session']]=digest(batch)
  if len(memory.issued)>64:memory.issued.pop(next(iter(memory.issued)))
 return batch
def calibrar_com_cain(original,alvo):
 """Known calibrator first; CAIN only when residual error remains. Never writes preference."""
 from .effects import calibrar
 known=calibrar(original,alvo)
 answer={**known,'origem':'calibrador conhecido','cain':{'status':'not_needed'}}
 if known['erro_final']<=.02:return answer
 try:batch=propose(original,alvo)
 except (ValueError,RuntimeError,OSError,subprocess.TimeoutExpired):
  return {**answer,'cain':{'status':'unavailable'}}
 if batch.get('planning_engine')!='CAIN R24':
  return {**answer,'cain':{'status':'abstain'}}
 eligible=[]
 for row in batch["proposals"]:
  image=aplicar(original,row["recipe"])
  err=erro(image,alvo)
  if row["gate"]["pass"] and hash_image(image)==row["output_sha"] and err+.002<known["erro_final"]:
   eligible.append((err,row))
 if not eligible:return {**answer,'cain':{'status':'no_gain','planning_receipts':batch["planning_receipts"]}}
 err,row=min(eligible,key=lambda x:x[0])
 return {**known,"origem":"CAIN R24","receita":row["recipe"],"erro_final":err,
         "melhorou":err+.002<known["erro_base"],"cain":{"status":"verified_gain","planning_receipts":batch["planning_receipts"],"output_sha":row["output_sha"],"known_error":known["erro_final"]}}
