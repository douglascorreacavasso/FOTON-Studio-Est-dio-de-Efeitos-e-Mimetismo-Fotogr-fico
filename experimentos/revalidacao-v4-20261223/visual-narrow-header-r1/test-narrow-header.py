"""Static source test and analytic geometry; real browser approval remains pending."""
from pathlib import Path
import json,hashlib,re
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'foton-v4-mobile-flow-r1-20261224/candidate';NEW=ROOT/'candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
C={}
def check(n,v):C[n]=bool(v);assert C[n],n
before=(OLD/'style.css').read_bytes();after=(NEW/'style.css').read_bytes()
patch=b'@media(max-width:380px){header{height:auto;min-height:35px;flex-wrap:wrap;padding:4px 8px;gap:4px}header .dots{flex:0 0 auto}header button{min-width:0;max-width:100%;overflow-wrap:anywhere}.compare{bottom:76px}}'
check('exact_one_scoped_css_append',after==before+(b''if before.endswith(b'\n')else b'\r\n')+patch+b'\r\n')
check('breakpoint_380_only',patch.startswith(b'@media(max-width:380px)'))
check('no_clip_or_hidden_rule_in_patch',b'overflow-x:hidden'not in patch and b'display:none'not in patch and b'visibility:hidden'not in patch)
check('header_flow_wrap_and_auto_height',b'header{height:auto;min-height:35px;flex-wrap:wrap;padding:4px 8px;gap:4px}'in patch)
check('header_controls_minwidth_bounded_wrap',b'min-width:0;max-width:100%;overflow-wrap:anywhere'in patch)
check('no_change_desktop_390_plus_css',after.startswith(before))
check('html_same',sha(OLD/'index.html')==sha(NEW/'index.html'))
check('js_divider_processing_accessibility_same',sha(OLD/'studio.js')==sha(NEW/'studio.js'))
check('status_flow_unchanged',b'#message{position:static;overflow-wrap:anywhere}'in before)
check('toolbar_reserve_76',b'.compare{bottom:76px}'in patch)
class Header(HTMLParser):
 def __init__(self):super().__init__();self.header=False;self.buttons=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='header':self.header=True
  if self.header and tag=='button':self.buttons.append(d.get('id'))
 def handle_endtag(self,tag):
  if tag=='header':self.header=False
p=Header();p.feed((NEW/'index.html').read_text())
check('all_five_header_buttons_retained',p.buttons==['import','export','openProject','project','profile'])
prior=ROOT/'prior-dom-proof.json';check('actual_causal_proof_pin',sha(prior)=='877246a2766e1877fac668756cf91373897d2a38c6ddc49737378929e68a1207')
D=json.loads(prior.read_bytes())['measurements']
for w in ('320','360'):
 a=D[w]
 check('actual_cause_'+w,a['scrollWidth']==367 and len(a['overflowCandidates'])==1 and a['overflowCandidates'][0]['selector']=='#profile' and a['overflowCandidates'][0]['clippedBy']is None)
 check('actual_prior_toolbar_overlap_'+w,a['compareToolbarOverlapArea']>0)
check('prior_390_invariant',D['390']['scrollWidth']==390 and D['390']['compareToolbarOverlapArea']==0)
# Analytic guarantee for this currently measured 2-row toolbar geometry.
# Reserve 76px minus actual 62px two-line bar and 1% of viewport view height.
# Header normal-flow rows model both measured min-content controls and larger
# single-line 390 observed widths without pretending to be CSS engine.
m={x['selector']:x for x in D['320']['parts']}
n={x['selector']:x for x in D['390']['parts']}
buttons=['span.dots','#import','#export','#openProject','#project','#profile']
rows=[]
for w,h in [(320,720),(360,780),(380,844)]:
 H=max(300,h*.48)
 gap=76-62-H*.01
 check('analytic_nonoverlap_'+str(w),gap>0)
 for profile,widths in [('measured_min',[m[k]['width']for k in buttons]),('larger_measured',[n[k]['width']for k in buttons])]:
  usable=w-16;padded_rows=[];row=0.;count=0
  for x in widths:
   if row and row+x+4>usable:padded_rows.append(row);row=0.
   row+=x+(4 if row else 0);count+=1
  padded_rows.append(row)
  check('analytic_all_header_items_fit_'+str(w)+'_'+profile,count==6 and all(x<=usable for x in padded_rows))
  rows.append({'viewport':[w,h],'profile':profile,'header_row_widths_model':padded_rows,'usable_width':usable,'view_height':H,'toolbar_height_measured_two_rows':62,'image_to_toolbar_gap_analytic':gap})
proof={'schema':'foton.qa3144.narrow-header-static/1','decision':'source_candidate_only_browser_pending','checks':C,'passed':sum(C.values()),'total':len(C),'geometry_models':rows,'prior_causal_proof_sha256':sha(prior),'prior_css_sha256':sha(OLD/'style.css'),'new_css_sha256':sha(NEW/'style.css'),'unchanged_js_sha256':sha(NEW/'studio.js'),'unchanged_html_sha256':sha(NEW/'index.html'),'scope':'Exact CSS source and historic actual DOM measurements plus analytic header packing/toolbar intervals only. Not real hit-test, browser or installer.'}
with (ROOT/'proof-narrow-header-static.json').open('x',encoding='utf8')as f:json.dump(proof,f,indent=2);f.write('\n')
print(json.dumps(proof,indent=2))
