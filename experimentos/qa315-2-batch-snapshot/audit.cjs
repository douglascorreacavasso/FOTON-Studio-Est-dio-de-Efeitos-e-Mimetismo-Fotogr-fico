'use strict';
// Read-only audit and candidate generator. No browser/window or network opened.
// Usage: node audit.cjs <studio.js source> <studio.js bundled> [--emit-candidate]
// The optional flag emits the patched source to stdout, never writes files.
const fs=require('node:fs'),crypto=require('node:crypto'),vm=require('node:vm');
const [source,bundle,flag]=process.argv.slice(2);
if(!source||!bundle)throw Error('Pass source and bundled studio.js paths');
const raw=fs.readFileSync(source,'utf8'),packaged=fs.readFileSync(bundle,'utf8');
const hash=x=>crypto.createHash('sha256').update(x).digest('hex'), pin='14c6ede2d6df3e85da1ca780c942f80275f1a9a2106d71149d083d74a5bffd27';
const old="const files=Array.from(e.target.files).slice(0,20);let succeeded=0;for(const f of files){try{let j=await api('optics',{image:await fileData(f),aligned:false});";
const replacement="const files=Array.from(e.target.files).slice(0,20),batchSettings={ref:reference,params:{...params}};let succeeded=0;for(const f of files){try{let j=await api('optics',{...batchSettings,image:await fileData(f),aligned:false});";
if(hash(raw)!==pin||raw!==packaged||raw.split(old).length!==2)throw Error('pin or single patch context mismatch');
const patch=raw.replace(old,replacement);
if(hash(patch)!=='f47d3f2d854a9237efb035df69cfb966c47a5f10bbcaba5a68dcc8a18d41a1bf')throw Error('candidate pin mismatch');
if(flag==='--emit-candidate'){process.stdout.write(patch);process.exit(0);}
const tick=()=>new Promise(resolve=>setImmediate(resolve));
async function scenario(js,kind){
 const nodes=new Map(),calls=[],downloads=[],pending=[];
 const document={querySelector(q){if(!nodes.has(q))nodes.set(q,{textContent:''});return nodes.get(q);},addEventListener(){},createElement(){return {click(){downloads.push({name:this.download,data:this.href});}}}};
 const ctx=vm.createContext({document,window:{},console,FileReader:class{readAsDataURL(f){setImmediate(()=>{this.result=f.data;this.onload()})}},fetch:(url,opts)=>{if(!opts)return new Promise(()=>{});let request=JSON.parse(opts.body);calls.push(request);return new Promise(resolve=>pending.push(()=>resolve({ok:true,json:async()=>({image:'RESULT_'+calls.length})})));}});
 vm.runInContext(js,ctx);
 vm.runInContext("mode='optic';original='ORIGINAL';reference='REFERENCE_A';result='ORIGINAL';params={clahe:2,noise:30,lut:40};token='test';",ctx);
 const task=nodes.get('#batch').onchange({target:{files:[{name:'a.png',data:'FIXTURE_A'},{name:'b.png',data:'FIXTURE_B'},{name:'c.png',data:'FIXTURE_C'}]}});
 if(kind==='before_read')vm.runInContext("reference='REFERENCE_B';params.noise=80;params.lut=0;",ctx);
 for(let i=0;i<3;i++){
  for(let t=0;pending.length===0&&t<1000;t++)await tick();
  if(pending.length===0)throw Error('missing mock request');
  if(i===0&&kind==='between_files')vm.runInContext("reference='REFERENCE_B';params.noise=80;params.lut=0;",ctx);
  if(i===1&&kind==='replace_params')vm.runInContext("mode='clone';reference='REFERENCE_B';params={noise:90,clahe:4,lut:80};",ctx);
  pending.shift()();await tick();
 }
 await task;
 return {kind,settingsStable:calls.every(x=>x.ref==='REFERENCE_A'&&x.params.noise===30&&x.params.lut===40&&x.params.clahe===2),filesCorrect:calls.map(x=>x.image).join(',')==='FIXTURE_A,FIXTURE_B,FIXTURE_C',alignedDisabled:calls.every(x=>x.aligned===false),downloadsCorrect:downloads.map(x=>x.name).join(',')==='foton-a.png,foton-b.png,foton-c.png',projectUnmodified:vm.runInContext("original==='ORIGINAL'&&result==='ORIGINAL'",ctx),received:calls.map(x=>[x.ref,x.params.noise,x.params.lut,x.params.clahe])};
}
(async()=>{const out={schema:'foton.qa315.2.batch-snapshot-vm/1',assetHash:hash(raw),bundledHash:hash(packaged),candidateInMemoryHash:hash(patch),baseline:[],candidate:[]};for(const kind of ['control','before_read','between_files','replace_params']){out.baseline.push(await scenario(raw,kind));out.candidate.push(await scenario(patch,kind));}const keys=['settingsStable','filesCorrect','alignedDisabled','downloadsCorrect','projectUnmodified'];const pass=results=>results.reduce((n,s)=>n+keys.filter(k=>s[k]).length,0);out.passed={baseline:pass(out.baseline),candidate:pass(out.candidate),total:20};if(out.passed.baseline!==17||out.passed.candidate!==20)throw Error(JSON.stringify(out));console.log(JSON.stringify(out,null,2));})().catch(e=>{console.error(e);process.exitCode=1});
