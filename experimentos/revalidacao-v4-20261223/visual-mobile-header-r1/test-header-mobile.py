import json,hashlib,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'foton-v4-narrow-header-r1-20261224/candidate';NEW=ROOT/'candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
C={}
def check(k,v):C[k]=bool(v);assert C[k],k
old=(OLD/'style.css').read_bytes();new=(NEW/'style.css').read_bytes()
a=b'@media(max-width:380px){header{height:auto;min-height:35px;flex-wrap:wrap;padding:4px 8px;gap:4px}header .dots{flex:0 0 auto}header button{min-width:0;max-width:100%;overflow-wrap:anywhere}.compare{bottom:76px}}'
b=b'@media(max-width:800px){header{height:auto;min-height:35px;flex-wrap:wrap;padding:4px 8px;gap:4px}header .dots{flex:0 0 auto}header button{min-width:0;max-width:100%;overflow-wrap:anywhere}}@media(max-width:380px){.compare{bottom:76px}}'
check('exact_single_block_change',old.count(a)==1 and old.replace(a,b)==new)
check('mobile_threshold_matches_existing',old.count(b'@media(max-width:800px)')>=1 and new.count(b'@media(max-width:800px)')==old.count(b'@media(max-width:800px)')+1 and b'header #title{display:none}' in old)
check('compare_reserve_remains_narrow',new.count(b'.compare{bottom:76px}')==1 and b.endswith(b'@media(max-width:380px){.compare{bottom:76px}}'))
check('all_existing_css_prefix_unchanged',old[:old.index(a)]==new[:new.index(b)])
check('desktop_801_1440_unaffected_by_new_media',all(w>800 for w in (801,1440)) and b'@media(max-width:800px)'in b)
check('no_hidden_clipping_added',not any(x in b for x in (b'display:none',b'overflow-x:hidden',b'visibility:hidden')))
check('actual_markup_identical',sha(OLD/'index.html')==sha(NEW/'index.html'))
check('actual_handler_identical',sha(OLD/'studio.js')==sha(NEW/'studio.js'))
check('status_wrap_kept',b'#message{position:static;overflow-wrap:anywhere}'in new)
check('causal_prior_receipt_exact',sha(ROOT/'prior-qa3144-visual.json')=='85c45af0b21e379b7eec8a00bc8aeac3da8385d1b848afe050e4fde1968737d6')
P=json.loads((ROOT/'prior-qa3144-visual.json').read_bytes())
for w in ['320','360','380']:
 z=P['measurements'][w]['before_scroll'];check('prior_real_header_pass_'+w,all(c['fullInView']and c['centerHit']for c in z['headerControls']) and z['scrollWidth']==int(w) and z['compareToolbarOverlap']==0)
z=P['measurements']['390']['before_scroll'];check('prior_390_vertical_clip_confirmed',sum(not c['fullInView']for c in z['headerControls'])==4 and z['header']['height']==35)
prereg=json.loads((ROOT/'prereg-visual.json').read_bytes())
check('prereg_fixed_mobile_and_controls',prereg['sizes']==[[320,720],[360,780],[380,844],[390,844],[430,932],[800,390]] and prereg['control_sizes']==[[801,900],[1440,900]])
# Header widths from actual successful 320, no fabricated text measurement. 
# Compute illustrative rows (CSS normal flow is actual resolution; this is not browser).
widths=[47]+[c['width']for c in P['measurements']['320']['before_scroll']['headerControls']]
rows=[]
for w,h in prereg['sizes']:
 usable=w-16;line=0;model=[]
 for x in widths:
  if line and line+4+x>usable:model.append(line);line=0
  line+=x+(4 if line else 0)
 model.append(line)
 view=max(300,h*.48);barh=62 if w<=360 else 34
 gap=(76 if w<=380 else view*.15)-barh-view*.01
 check('analytic_rows_fit_'+str(w),all(x<=usable for x in model))
 check('analytic_toolbar_positive_gap_'+str(w),gap>0)
 rows.append({'viewport':[w,h],'header_row_widths':model,'estimated_header_rows':len(model),'computed_model_gap':gap})
proof={'schema':'foton.qa3145.mobile-header-static/1','decision':'source_candidate_only_browser_pending','checks':C,'passed':sum(C.values()),'total':len(C),'geometry_models':rows,'prior_visual_sha256':sha(ROOT/'prior-qa3144-visual.json'),'prior_css_sha256':sha(OLD/'style.css'),'new_css_sha256':sha(NEW/'style.css'),'unchanged_html_sha256':sha(NEW/'index.html'),'unchanged_js_sha256':sha(NEW/'studio.js'),'prereg_sha256':sha(ROOT/'prereg-visual.json'),'scope':'Static source, prior real DOM evidence, illustrative interval model, and preregistered future browser gate; no fresh GUI or package build.'}
with (ROOT/'proof-mobile-header-static.json').open('x',encoding='utf8')as f:json.dump(proof,f,indent=2);f.write('\n')
print(json.dumps(proof,indent=2))
