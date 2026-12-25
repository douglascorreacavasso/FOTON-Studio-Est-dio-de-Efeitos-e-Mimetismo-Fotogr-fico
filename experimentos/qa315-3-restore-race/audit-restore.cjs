'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('crypto');
const raw=fs.readFileSync('stage-candidate/app/studio_web/studio.js','utf8'),hash=x=>crypto.createHash('sha256').update(x).digest('hex');
assert.equal(hash(raw),'f47d3f2d854a9237efb035df69cfb966c47a5f10bbcaba5a68dcc8a18d41a1bf');
const old="else if(a==='restore'||a==='original'){history=[];mask=null;result=original;render()}else if(a==='undo'){result=history[Number(b.dataset.index)].image;history=history.slice(0,Number(b.dataset.index));render()}";
const fix="else if(a==='restore'||a==='original'){invalidateOptics();history=[];mask=null;result=original;render()}else if(a==='undo'){invalidateOptics();result=history[Number(b.dataset.index)].image;history=history.slice(0,Number(b.dataset.index));render()}";
assert.equal(raw.split(old).length,2);const patched=raw.replace(old,fix);
async function scenario(js,kind){
 const nodes=new Map(),handlers={},requests=[],pending=[];
 const document={querySelector(q){if(!nodes.has(q))nodes.set(q,{textContent:''});return nodes.get(q);},addEventListener(name,cb){handlers[name]=cb},createElement(){return {click(){}}}};
 const ctx=vm.createContext({document,window:{},console,FileReader:class{},fetch:(url,opts)=>{if(!opts)return new Promise(()=>{});requests.push(JSON.parse(opts.body));return new Promise(resolve=>pending.push(resolve));}});
 vm.runInContext(js,ctx);vm.runInContext("render=()=>{};mode='edit';original='ORIGINAL';result='PREVIOUS';reference='REF';mask='MASK';history=[{label:'prior',image:'ORIGINAL'}];token='test';",ctx);
 const click=(action,index)=>handlers.click({target:{closest(){return {dataset:{action,index}}}}});
 const work=click('edit');assert.equal(requests.length,1);
 if(kind==='restore'||kind==='original')await click(kind);
 if(kind==='undo')await click('undo','0');
 const before=vm.runInContext("JSON.stringify({original,result,mask,history})",ctx);
 pending.shift()({ok:true,json:async()=>({image:'LATE_RESULT'})});await work;
 const after=vm.runInContext("JSON.stringify({original,result,mask,history,busy})",ctx);
 const b=JSON.parse(before),a=JSON.parse(after);const expected=kind==='control'?'LATE_RESULT':b.result;
 return {kind,before:b,after:a,originalPreserved:a.original==='ORIGINAL',resultCorrect:a.result===expected,historyCorrect:a.history.length===(kind==='control'?2:b.history.length),maskCorrect:a.mask===b.mask,busyReleased:a.busy===false,requests:requests.length};
}
(async()=>{const a=[],b=[];for(const kind of ['control','restore','original','undo']){a.push(await scenario(raw,kind));b.push(await scenario(patched,kind))} const gates=['originalPreserved','resultCorrect','historyCorrect','maskCorrect','busyReleased'],score=x=>x.reduce((n,r)=>n+gates.filter(k=>r[k]).length,0);assert.equal(score(a),14);assert.equal(score(b),20);const out={scope:'Node VM controlled asynchronous event order only; not actual GUI/EXE',sourceSha256:hash(raw),patchedSha256:hash(patched),baseline:a,candidate:b,baselinePassed:score(a),candidatePassed:score(b),total:20};fs.writeFileSync('RESTORE-proof.json',JSON.stringify(out,null,2),{flag:'wx'});fs.writeFileSync('studio-restore-candidate.js',patched,{flag:'wx'});console.log(JSON.stringify(out));})().catch(e=>{console.error(e);process.exitCode=1});
