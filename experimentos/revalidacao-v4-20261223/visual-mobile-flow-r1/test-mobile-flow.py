"""Static source contract + analytic normal-flow geometry, not a browser layout test."""
import hashlib,json,re
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'foton-v4-divider-r1-20261224/candidate'
new=ROOT/'candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=(BASE/'style.css').read_bytes();b=(new/'style.css').read_bytes()
checks={}
def check(k,v):checks[k]=bool(v);assert checks[k],k
old=b'#workspace{height:48vh;min-height:300px}'
replacement=b'#workspace{height:auto;min-height:0}#view{height:48vh;min-height:300px}#message{position:static;overflow-wrap:anywhere}'
check('exact_one_mobile_replacement',a.count(old)==1 and a.replace(old,replacement)==b)
m=b'@media(max-width:800px)'
check('desktop_css_byte_identical',a.split(m,1)[0]==b.split(m,1)[0])
check('desktop_divider_js_identical',sha(BASE/'studio.js')==sha(new/'studio.js'))
check('html_and_labels_byte_identical',sha(BASE/'index.html')==sha(new/'index.html'))
class ChildOrder(HTMLParser):
 def __init__(self):super().__init__();self.workspace=False;self.children=[]
 def handle_starttag(self,tag,attrs):
  fields=dict(attrs)
  if tag=='section'and fields.get('id')=='workspace':self.workspace=True
  elif self.workspace and fields.get('id'):self.children.append(fields['id'])
 def handle_endtag(self,tag):
  if tag=='section':self.workspace=False
p=ChildOrder();p.feed((new/'index.html').read_text())
check('normal_flow_status_after_view',p.children==['view','message'])
check('status_aria_live_kept',re.search(r'id="message"[^>]+aria-live="polite"',(new/'index.html').read_text())is not None)
mobile=b.split(m,1)[1]
check('workspace_height_content_driven',b'#workspace{height:auto;min-height:0}'in mobile)
check('prior_view_geometry_preserved',b'#view{height:48vh;min-height:300px}'in mobile)
check('status_in_normal_flow_wrapped',b'#message{position:static;overflow-wrap:anywhere}'in mobile)
check('mobile_viewbar_rules_unchanged',mobile.split(b'.viewbar{',1)[1]==a.split(m,1)[1].split(b'.viewbar{',1)[1])
check('status_empty_hidden_still',b'#message:empty{display:none}'in b)
check('status_pointer_transparent_unchanged',b'pointer-events:none}#message:empty' in b)
# Geometric consequence of normal flow, not actual computed browser geometry.
# Actual prior button areas inferred from stored visual receipt; 26px height.
widths=[57.234,96.9,105.99,80.4]
rows=[]
for w,h in [(320,720),(360,780),(390,844),(430,932),(800,900)]:
 view=max(300,h*.48)
 usable=w*.96-8
 line=0;row=1
 for bw in widths:
  if line and line+bw+2>usable:row+=1;line=bw
  else:line+=bw+(2 if line else 0)
 barh=row*26+8+(row-1)*2
 barbottom=view-view*.01
 bartop=barbottom-barh
 # Any message height is outside #view; scrolled coordinates translate together.
 for messageh in (0,23,46,92):
  for scroll in (0,260):
   br=(bartop-scroll,barbottom-scroll);sr=(view-scroll,view+messageh-scroll)
   overlap=max(0,min(br[1],sr[1])-max(br[0],sr[0]))
   rows.append({'viewport':[w,h],'status_height':messageh,'scroll':scroll,'estimated_view_height':view,'estimated_toolbar_rows':row,'overlap_px_analytic':overlap})
   assert overlap==0
check('analytic_zero_overlap_all_sizes_and_status_heights',all(r['overlap_px_analytic']==0 for r in rows))
proof={'schema':'foton.qa3143.mobile-flow-source/1','decision':'source_candidate_only_browser_pending','checks':checks,'passed':sum(checks.values()),'total':len(checks),'analytic_cases':len(rows),'sizes':[[320,720],[360,780],[390,844],[430,932],[800,900]],'cases':rows,'original_css_sha256':sha(BASE/'style.css'),'new_css_sha256':sha(new/'style.css'),'unchanged_js_sha256':sha(new/'studio.js'),'unchanged_html_sha256':sha(new/'index.html'),'scope':'Static exact source contract and analytic interval consequences only, not CSS engine/hit-test/accessibility proof. Actual mobile 390/nearby and desktop real browser QA pending.'}
with (ROOT/'proof-mobile-flow-static.json').open('x',encoding='utf8')as f:json.dump(proof,f,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in proof.items()if k!='cases'},indent=2))
