'use strict';
const vm=require('node:vm'), fs=require('node:fs'), crypto=require('node:crypto'), assert=require('node:assert/strict');
const checks={},measurements={},start=performance.now();
const sha=s=>crypto.createHash('sha256').update(s).digest('hex');
function check(n,result){checks[n]=Boolean(result);assert.equal(checks[n],true,n)}
function environment(src,viewRect,compareRect){
 const nodes={};
 const node=(rect={left:0,width:0,height:0})=>({isConnected:true,dataset:{},style:{value:{},setProperty(k,v){this.value[k]=v}},attrs:{},capture:null,focuses:0,getBoundingClientRect(){return rect},setPointerCapture(id){if(this.failCapture)throw Error('capture refused');this.capture=id},hasPointerCapture(id){return this.capture===id},releasePointerCapture(id){assert.equal(this.capture,id);this.capture=null},focus(){this.focuses++},setAttribute(k,v){this.attrs[k]=v},querySelectorAll(){return []},querySelector(){return null},classList:{toggle(){}},innerHTML:'',textContent:''});
 nodes['#view']=node(viewRect);nodes['#inspector']=node();
 nodes['.compare']=node(compareRect);nodes['.divider']=node();nodes['.divider-handle']=node();
 const document={querySelector(q){return nodes[q]|| (q.startsWith('#') ? (nodes[q]=node()):null)},querySelectorAll(){return []},body:node(),addEventListener(){}};
 // Execute actual native source; initial fixture fetch is deliberately suspended,
 // so test cannot call server, process images, or publish anything.
 const ctx=vm.createContext({document,window:{},fetch:()=>new Promise(()=>{}),console});
 vm.runInContext(src,ctx);
 const run=s=>vm.runInContext(s,ctx);
 run("original='authorial-a';reference='authorial-b';result='authorial-c';artifact='authorial-d';bindDivider()");
 const ev=(clientX,pointerId=7,extra={})=>({clientX,pointerId,button:0,isPrimary:true,preventDefault(){this.prevented=true},...extra});
 return {nodes,run,ev,get split(){return run('split')}};
}
const before=fs.readFileSync('original/studio.js','utf8'),after=fs.readFileSync('candidate/studio.js','utf8');
const v={left:130,width:840,height:700},r={left:151,width:798,height:540};
let old=environment(before,v,r),o=old.nodes['.divider'],a=environment(after,v,r),h=a.nodes['.divider-handle'];
const near=r.left+r.width*.5+9.25,target=near+r.width*.183;
o.onpointerdown(old.ev(near)); measurements.oldDown=old.split;
h.onpointerdown(a.ev(near));check('no_jump_on_grab',a.split===50&&h.capture===7&&h.focuses===1);
o.onpointermove(old.ev(target));h.onpointermove(a.ev(target));
measurements.oldPercent=old.split;measurements.candidatePercent=a.split;measurements.expectedPercent=68.3;
check('exact_compare_geometric_target',Math.abs(a.split-68.3)<1e-9);
check('original_coordinate_diff_observed',Math.abs(old.split-68.3)>0.01);
check('css_split_and_aria_synchronized',Math.abs(parseFloat(a.nodes['.compare'].style.value['--split'])-68.3)<1e-9&&h.attrs['aria-valuenow']==='68'&&h.attrs['aria-valuetext']==='68% antes');
h.onpointermove(a.ev(target+100,22));check('wrong_pointer_ignored',Math.abs(a.split-68.3)<1e-9);
h.onpointerdown(a.ev(target,22));check('second_pointer_not_captured',h.capture===7);
h.onpointerup(a.ev(target));check('release_on_up',h.capture===null);
let previous=a.split;h.onpointermove(a.ev(999));check('released_move_ignored',a.split===previous);
h.onpointerdown(a.ev(target));h.onpointermove(a.ev(target+60));previous=a.split;h.onpointercancel(a.ev(0));h.onpointermove(a.ev(900));check('cancel_releases_no_late_move',h.capture===null&&a.split===previous);
h.onpointerdown(a.ev(target));h.capture=null;h.onlostpointercapture(a.ev(target));h.onpointermove(a.ev(900));check('lost_capture_no_late_move',a.split===previous);
h.onpointerdown(a.ev(target,7,{button:2}));check('secondary_button_ignored',h.capture===null);
h.onpointerdown(a.ev(target,7,{isPrimary:false}));check('nonprimary_ignored',h.capture===null);
h.failCapture=true;h.onpointerdown(a.ev(target));h.onpointermove(a.ev(200));check('capture_failure_ignored',a.split===previous&&h.capture===null);h.failCapture=false;
const key=(key,shiftKey=false)=>({key,shiftKey,preventDefault(){this.prevented=true}});
let e=key('Home');h.onkeydown(e);check('keyboard_home',a.split===0&&e.prevented&&h.attrs['aria-valuenow']==='0');
h.onkeydown(key('ArrowRight',true));check('keyboard_shift_step',a.split===10);
h.onkeydown(key('ArrowRight'));check('keyboard_single_step',a.split===11);
h.onkeydown(key('ArrowDown'));check('keyboard_decrement',a.split===10);
h.onkeydown(key('End'));check('keyboard_end',a.split===100);
e=key('Tab');h.onkeydown(e);check('tab_not_trapped',a.split===100&&!e.prevented);
h.onpointerdown(a.ev(r.left+r.width-19));check('edge_grab_no_jump',a.split===100);
h.onpointermove(a.ev(-10000));check('clamp_lower',a.split===0);
h.onpointermove(a.ev(10000));check('clamp_upper',a.split===100);
h.onpointerup(a.ev(10000));
h.onpointerdown(a.ev(target));h.isConnected=false;h.onpointermove(a.ev(200));check('detached_handler_not_mutating',a.split===100);h.onpointercancel(a.ev(target));h.isConnected=true;
const mobile=environment(after,{left:0,width:390,height:395},{left:9.75,width:370.5,height:320});
let mh=mobile.nodes['.divider-handle'],down=195+4;
mh.onpointerdown(mobile.ev(down));mh.onpointermove(mobile.ev(down+370.5*.147));check('mobile_coordinate',Math.abs(mobile.split-64.7)<1e-9);mh.onpointerup(mobile.ev(down+370.5*.147));
const zero=environment(after,v,{left:0,width:0,height:0});zero.nodes['.divider-handle'].onpointerdown(zero.ev(20));check('zero_width_abstain',zero.split===50&&zero.nodes['.divider-handle'].capture===null);
const prior=a.run('compare()');check('slider_inside_compare_markup',prior.indexOf('class="compare')<prior.indexOf('class="divider"')&&prior.indexOf('class="divider"')<prior.indexOf('class="viewbar"')&&prior.includes('role="slider" tabindex="0"')&&prior.includes('aria-valuenow="100"'));
a.run("mode='clean';cleanMode='inpaint'");const brush=a.run('compare()');check('inpaint_canvas_and_divider_retained',brush.includes('brushing')&&brush.includes('<canvas></canvas>')&&brush.includes('class="divider-handle"'));
a.run("mode='clone';split=50;render()");let clone=a.nodes['#inspector'].innerHTML;
a.run("mode='edit';render()");let edit=a.nodes['#inspector'].innerHTML,editView=a.nodes['#view'].innerHTML;
a.run("mode='clean';render()");let clean=a.nodes['#inspector'].innerHTML;
a.run("mode='optic';render()");let optic=a.nodes['#inspector'].innerHTML;
for(const [name,html,num] of [['clone',clone,4],['edit',edit,4],['clean',clean,3],['optic',optic,3]]){
 const ranges=[...html.matchAll(/<input[^>]*type="range"[^>]*>/g)].map(m=>m[0]);
 check('range_accessible_names_'+name,ranges.length===num&&ranges.every(x=>/aria-label="[^"]+"/.test(x)));
}
check('toolbar_named', ['Laço','Varinha','Pincel'].every(x=>editView.includes('aria-label="'+x+'"')));
check('explicit_checkbox_names',clean.includes('aria-label="Imagem própria ou uso autorizado"')&&optic.includes('aria-label="Confirmo imagens alinhadas"'));
const css=fs.readFileSync('candidate/style.css','utf8'),html=fs.readFileSync('candidate/index.html','utf8');
check('css_overlay_noninterception',/\.divider\{[^}]*pointer-events:none/.test(css)&&/\.divider-handle\{[^}]*pointer-events:auto;touch-action:none/.test(css)&&/\.divider::before\{[^}]*left:var\(--split,50%\)/.test(css));
check('css_handle_edges_and_mobile',css.includes('clamp(20px,var(--split,50%),calc(100% - 20px))')&&css.includes('clamp(17px,var(--split,50%),calc(100% - 17px))')&&css.includes('flex-wrap:wrap;gap:2px;padding:3px;bottom:1%'));
check('explicit_file_picker_names',[...html.matchAll(/<input[^>]*type="file"[^>]*>/g)].length===5&&[...html.matchAll(/<input[^>]*type="file"[^>]*>/g)].every(x=>/aria-label="[^"]+"/.test(x[0])));
check('decorative_images_alt',html.includes('<img alt="" src="icone.svg">')&&clone.includes('<img alt=""'));
function span(s,a,b){return s.slice(s.indexOf(a),s.indexOf(b,s.indexOf(a)))}
check('image_processing_handlers_unchanged',span(before,'function bindCanvas()','const selections=')===span(after,'function bindCanvas()','const selections='));
check('existing_actions_unchanged',span(before,'const selections=','(async()=>{try{')===span(after,'const selections=','(async()=>{try{'));
const proof={schema:'foton.divider-handler-source-qa/1',status:'candidate_source_contract_only',checks,measurements,counts:{passed:Object.values(checks).filter(Boolean).length,total:Object.keys(checks).length},elapsed_ms:performance.now()-start,sha256:Object.fromEntries(['original','candidate'].flatMap(dir=>['studio.js','style.css','index.html'].map(f=>[dir+'/'+f,sha(fs.readFileSync(dir+'/'+f))]))),scope:'Actual source functions in Node vm DOM geometry doubles; static HTML/CSS assertions. No browser layout, pointer hit-testing/real capture, image processing, original visual test replay, installer or screen approval.'};
fs.writeFileSync('proof.json',JSON.stringify(proof,null,2)+'\n');console.log(JSON.stringify(proof,null,2));
