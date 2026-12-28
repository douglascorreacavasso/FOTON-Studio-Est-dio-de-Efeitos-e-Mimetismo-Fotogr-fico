"""R24 plans new combinations of original local effects, never copies/removes a mark."""
from pathlib import Path
import json,hashlib,subprocess,shutil,os,uuid
ROOT=Path(__file__).resolve().parent/"cain-r24"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def proposals(groups):
    for rel,h in json.loads((ROOT/"MANIFEST.json").read_text(encoding="utf8")).items():
        p=(ROOT/rel).resolve()
        if not p.is_relative_to(ROOT.resolve()) or sha(p)!=h:raise ValueError("CAIN R24 integrity")
    node=shutil.which("node") or str(Path(os.environ.get("ProgramFiles","C:/Program Files"))/"nodejs/node.exe")
    wanted=[];results=[]
    for k,grp in enumerate(groups):
        actions=[];mapping={}
        for i,(op,v) in enumerate(grp):
            for j,x in enumerate([v,.5*(1+v),1+1.2*(v-1),1+1.5*(v-1)]):
                x=round(min(1.35,max(.75,x)),4)
                aid=f"g{k}_{i}_{j}";mapping[aid]=(i,j,op,x)
                actions.append({"id":aid,"role":op+"_"+str(j),"requires":[[0,i,i]],"delta":[[0,1]],"assign":[[i+1,j+1]]})
        q={"version":3,"goal":"plan","id":"foton-"+uuid.uuid4().hex[:16],"context":{"domain":"photographic_effects","initial":[0]*4,"limits":[3,4,4,4],"target":[[0,3,3]],"actions":actions,"horizon":3},"constraints":{"budget":400,"alternatives":8}}
        cp=subprocess.run([node,str(ROOT/"bridge-r24.cjs")],input=json.dumps({"action":"request","request":q,"memory":{}}),text=True,encoding="utf8",capture_output=True,timeout=10,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if cp.returncode:raise ValueError("CAIN R24 planning unavailable")
        o=json.loads(cp.stdout);r=o["result"]
        if not o.get("ok") or r.get("version")!=3 or not 0<=r["used"]<=400:raise ValueError("CAIN R24 receipt")
        rows=[];seen=set()
        for a in r["alternatives"]:
            st=[0]*4;rec=[];roles=[]
            for aid in a["path"]:
                if aid not in mapping:break
                i,j,op,x=mapping[aid]
                if i!=st[0]:break
                st[0]+=1;st[i+1]=j+1;rec.append({"op":op,"valor":x});roles.append(op+"_"+str(j))
            if st[0]!=3 or st!=a["state"] or roles!=a["roles"]:continue
            key=json.dumps(rec,sort_keys=True)
            if key in seen:continue
            seen.add(key);rows.append(rec)
            if len(rows)>=4:break
        if len(rows)!=4:raise ValueError("CAIN R24 insufficient unique paths")
        wanted.extend(rows);results.append({"id":q["id"],"used":r["used"],"verified":len(rows),"engine":"CAIN R24","path_receipt_sha":hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()})
    return wanted,results
