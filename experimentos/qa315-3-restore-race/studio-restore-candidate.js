'use strict';
const $=q=>document.querySelector(q),view=$('#view'),panel=$('#inspector'); let mode='clone',original,reference,result,artifact,mask=null,token='',history=[],recipe=null,params={},cleanMode='fft',fixture=true,authorized=false,tool='brush',split=50,sourceName='Demonstração autoral',busy=false,zoomMode='fit',geometryCleanup=()=>{};
const fileData=f=>new Promise((resolve,reject)=>{let r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=reject;r.readAsDataURL(f)}),fetchData=async url=>fileData(await (await fetch(url)).blob());
const msg=s=>$('#message').textContent=s;
// Optical outputs belong only to the currently confirmed image pair and generation.
let opticalAligned=true,opticalMetrics=null,opticalGeneration=0;
function invalidateOptics(){opticalGeneration++;opticalAligned=false;opticalMetrics=null;window.edges=null;window.hist=null}
function displayOpticalMetrics(){const m=$('#metrics');if(m&&opticalMetrics&&opticalAligned){const j=opticalMetrics;m.textContent=`SSIM ${j.ssim.toFixed(4)} · ΔE00 ${j.delta_e_2000_medio.toFixed(3)} (par alinhado) · ${j.motor||"motor não informado"}`}else if(m)m.textContent='SSIM / ΔE00: aguardando análise'}

function download(data,name){let a=document.createElement('a');a.href=data;a.download=name;a.click()}
function downloadText(s,name){let u=URL.createObjectURL(new Blob([s]));download(u,name);setTimeout(()=>URL.revokeObjectURL(u),1000)}
function slider(k,label,n,min=0,max=100,unit='%'){params[k]??=n;return `<label class="range"><span>${label}<output>${params[k]}${unit}</output></span><input aria-label="${label}" data-key="${k}" data-unit="${unit}" type="range" min="${min}" max="${max}" step="${k==='exposure'||k==='clahe'?'.05':1}" value="${params[k]}"></label>`}
function card(name,src,action){return `<button class="card" data-action="${action}"><img alt="" src="${src}"><span>${name}</span></button>`}
function compare(){return `<div class="compare-viewport"><div class="compare ${mode==='clean'&&cleanMode==='inpaint'?'brushing':''}" style="--split:${split}%"><img class="after" alt="Imagem depois" src="${result}"><img class="before" alt="Imagem antes" src="${mode==='clean'&&fixture?artifact:original}"><span class="tag left">ANTES</span><span class="tag right">DEPOIS</span><canvas></canvas><div class="divider"><div class="divider-handle" role="slider" tabindex="0" aria-label="Divisão antes e depois" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(split)}" aria-valuetext="${Math.round(split)}% antes" aria-orientation="horizontal">‹›</div></div></div></div><div class="viewbar"><button data-action="actual">100%</button><button data-action="fit">Ajustar à tela</button><button class="active" data-action="compare">Antes / Depois</button><button data-action="toggle">Comparar</button></div>`}
function render(){geometryCleanup();geometryCleanup=()=>{};document.body.classList.toggle('editor',mode==='edit');document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.mode===mode));const refs=`<button class="ref" data-action="ref"><img alt="" src="${reference}"><span>Referência<small>${fixture?'Cena autoral de referência':'Imagem selecionada'}</small></span></button>`;
 if(mode==='clone'){view.innerHTML=compare();panel.innerHTML=`<h2>DNA Visual</h2><p>Extração e Clonagem de Efeito</p><div class="section">${refs}${slider('color','Cor (LUT 3D)',78)}${slider('light','Luz e Contraste',65)}${slider('grain','Textura e Grão',35)}${slider('bloom','Óptica (Bloom)',42)}<button class="primary" data-action="style">Clonar Estilo</button></div><div class="section"><h3>Biblioteca de Receitas</h3><div class="cards">${card('Cinematic Sunset',reference,'cinema')}${card('Vintage Fuji',original,'vintage')}${card('Golden Hour',reference,'golden')}${card('Cyberpunk Night',original,'cyber')}</div></div><div class="bottom"><button data-action="lut">Exportar Receita (LUT)</button></div>`}
 if(mode==='edit'){view.innerHTML=`<div class="toolbar"><button data-action="lasso" aria-label="Laço" title="Laço">♧</button><button data-action="wand" aria-label="Varinha" title="Varinha">⚒</button><button data-action="brush" class="active" aria-label="Pincel" title="Pincel">🖌</button></div><div class="editcanvas-viewport"><div class="editcanvas"><img alt="Imagem em edição" src="${result}"><canvas></canvas></div></div><div class="viewbar editor-zoom"><button data-action="actual">100%</button><button data-action="fit">Ajustar à tela</button></div><div class="status">8-bit RGB · Seleção: ${tool} · Original preservado</div>`;panel.innerHTML=`<h2>Edição Não Destrutiva</h2><div class="section">${slider('exposure','Exposição',0,-1,1,' EV')}${slider('contrast','Contraste',0,-100,100,'')}${slider('sat','Saturação',0,-100,100,'')}${slider('sharp','Nitidez',0,-100,100,'')}</div><div class="section"><h3>Camadas</h3><div class="layers"><button class="layer active" data-action="brush">◉ &nbsp; Máscara de Seleção <span>${mask?'Ativa':'Vazia'}</span></button><button class="layer" data-action="toggle">◉ &nbsp; Ajuste de Tom <span>◐</span></button><button class="layer" data-action="original">◉ &nbsp; Fundo Original <span>🔒</span></button><button class="layer" data-action="clear">＋ &nbsp; Limpar máscara <span>⌫</span></button></div></div><div class="section"><h3>Histórico</h3><ul class="history">${history.slice(-5).reverse().map((h,i)=>`<li><button data-action="undo" data-index="${history.length-1-i}">${h.label}</button></li>`).join('')}<li>Importar Imagem</li></ul></div><div class="bottom row"><button class="primary" data-action="edit">Aplicar Ajustes</button><button data-action="restore">Restaurar Original</button></div>`}
 if(mode==='clean'){view.innerHTML=compare();panel.innerHTML=`<h2>Reversão e Limpeza</h2><p>Remoção de Artefatos e Restauração</p><div class="section"><div class="tabs"><button data-action="fft" class="${cleanMode==='fft'?'active':''}">Artefato FFT</button><button data-action="inpaint" class="${cleanMode==='inpaint'?'active':''}">Pincel Inpaint</button></div>${slider('fft','Força FFT',82)}${slider('radius','Raio do Pincel',24,1,80,' px')}${slider('defilter','Reversão de Filtro (De-Filter)',45)}<label class="notice"><input aria-label="Imagem própria ou uso autorizado" type="checkbox" id="consent" ${authorized?'checked':''}> Imagem própria ou uso autorizado</label><button class="primary" data-action="clean">Executar Limpeza</button></div><div class="section"><h3>Detecção e Predefinições</h3><div class="cards">${card('Artefato FFT',artifact,'fft')}${card('Inpaint Localizado',reference,'inpaint')}${card('Remover Ruído',original,'noise')}${card('Descomprimir JPEG',reference,'jpeg')}</div><p class="notice">FFT apenas na interferência da demonstração autoral. Não remove atribuição de terceiros.</p></div><div class="bottom"><button data-action="export">Exportar Resultado (PNG)</button></div>`}
 if(mode==='optic'){view.innerHTML=`<div class="grid">${[['Original',original],['Referência',reference],['Resultado',result],['Mapa de Bordas',window.edges||'']].map(([n,u])=>`<figure><figcaption>${n}</figcaption>${u?`<img alt="${n}" src="${u}">`:'<div style="margin:auto;color:#8fa5b8">Aguardando análise</div>'}</figure>`).join('')}</div>`;panel.innerHTML=`<h2>Óptica & Lote</h2><p>Comparação e processamento fotográfico</p>${refs}<h3>Histograma RGB</h3><canvas class="histogram" width="240" height="92"></canvas><div class="section">${slider('clahe','CLAHE',2,.1,8,'')}${slider('noise','Redução de Ruído',30)}${slider('lut','LUT',40)}<label class="notice"><input aria-label="Confirmo imagens alinhadas" id="aligned" type="checkbox" ${opticalAligned?'checked':''}> Confirmo imagens alinhadas</label><p id="metrics">SSIM / ΔE00: aguardando análise</p><button data-action="p3">sRGB / P3 (ICC)</button><button class="primary" data-action="optic" style="margin-top:9px">Analisar / Processar</button></div><div class="bottom"><button class="primary" data-action="batch">Processar Lote</button></div>`;drawHist(window.hist);displayOpticalMetrics();const aligned=$('#aligned');if(aligned)aligned.onchange=()=>{opticalAligned=aligned.checked;opticalMetrics=null;displayOpticalMetrics()}}
 panel.querySelectorAll('input[type=range]').forEach(e=>e.addEventListener('input',()=>{params[e.dataset.key]=Number(e.value);e.previousElementSibling.querySelector('output').value=e.value+e.dataset.unit}));let c=$('#consent');if(c)c.onchange=()=>authorized=c.checked;bindGeometry();bindDivider();}
function bindDivider(){
 const compare=$('.compare'), handle=$('.divider-handle');
 if(!compare||!handle)return;
 let pointer=null, grab=0;
 const live=()=>handle.isConnected&&$('.compare')===compare;
 const rect=()=>{const r=compare.getBoundingClientRect();return Number.isFinite(r.left)&&Number.isFinite(r.width)&&r.width>0?r:null};
 const update=value=>{
   if(!live()||!Number.isFinite(value))return;
   split=Math.max(0,Math.min(100,value));
   compare.style.setProperty('--split',split+'%');
   handle.setAttribute('aria-valuenow',String(Math.round(split)));
   handle.setAttribute('aria-valuetext',Math.round(split)+'% antes');
 };
 const move=e=>{const r=rect();if(pointer===e.pointerId&&r&&live()&&Number.isFinite(e.clientX))update(100*(e.clientX-r.left-grab)/r.width)};
 const end=(e,final=false)=>{
   if(pointer!==e.pointerId)return;
   if(final)move(e);
   const id=pointer;pointer=null;
   if(handle.hasPointerCapture(id))handle.releasePointerCapture(id);
 };
 handle.onpointerdown=e=>{
   if(!live()||pointer!==null||e.button!==0||e.isPrimary===false||!Number.isFinite(e.clientX))return;
   const r=rect();if(!r)return;
   try{handle.setPointerCapture(e.pointerId)}catch(_){return}
   pointer=e.pointerId;grab=e.clientX-(r.left+r.width*split/100);
   handle.focus({preventScroll:true});e.preventDefault();
 };
 handle.onpointermove=move;
 handle.onpointerup=e=>end(e,true);
 handle.onpointercancel=e=>end(e);
 handle.onlostpointercapture=e=>{if(pointer===e.pointerId)pointer=null};
 handle.onkeydown=e=>{
   if(!live()||pointer!==null)return;
   const step=e.shiftKey?10:1;
   const next=({ArrowLeft:split-step,ArrowDown:split-step,ArrowRight:split+step,ArrowUp:split+step,Home:0,End:100})[e.key];
   if(typeof next==='number'){e.preventDefault();update(next)}
 };
}
function fitPlane(iw,ih,vw,vh,zoom){
 if(![iw,ih,vw,vh].every(x=>Number.isFinite(x)&&x>0))return null;
 const s=zoom==='actual'?1:Math.min(vw/iw,vh/ih);
 return {w:iw*s,h:ih*s,s};
}
function nativePoint(rect,w,h,x,y){
 if(!(rect.width>0&&rect.height>0)||x<rect.left||y<rect.top||x>=rect.right||y>=rect.bottom)return null;
 return [(x-rect.left)*w/rect.width,(y-rect.top)*h/rect.height];
}
function readyImage(i){if(i.complete)return i.naturalWidth?Promise.resolve():Promise.reject(Error('Imagem inválida'));return i.decode()}
function bindGeometry(){
 const plane=view.querySelector('.compare,.editcanvas');if(!plane)return;
 const viewport=plane.parentElement, c=plane.querySelector('canvas'), imgs=[...plane.querySelectorAll('img')], shown=imgs[0], generation=mode, source=mode==='clean'&&fixture?artifact:original;
 let alive=true,observer=null;
 geometryCleanup=()=>{alive=false;observer?.disconnect()};
 const refresh=()=>{
   if(!alive||!plane.isConnected)return;
   const g=fitPlane(shown.naturalWidth,shown.naturalHeight,viewport.clientWidth,viewport.clientHeight,zoomMode);if(!g)return;
   plane.style.width=g.w+'px';plane.style.height=g.h+'px';
   plane.style.marginLeft=Math.max(0,(viewport.clientWidth-g.w)/2)+'px';
   plane.style.marginTop=Math.max(0,(viewport.clientHeight-g.h)/2)+'px';
   view.querySelectorAll('button[data-action="fit"],button[data-action="actual"]').forEach(b=>{const active=b.dataset.action===zoomMode;b.setAttribute('aria-pressed',String(active));b.classList.toggle('zoom-active',active)});
 };
 const basis=new Image();basis.src=source;
 Promise.all([readyImage(shown),readyImage(basis),...imgs.slice(1).map(readyImage)]).then(async()=>{
  if(!alive||!plane.isConnected)return;
  const aligned=basis.naturalWidth===shown.naturalWidth&&basis.naturalHeight===shown.naturalHeight;
  const paired=imgs.every(i=>i.naturalWidth===shown.naturalWidth&&i.naturalHeight===shown.naturalHeight);
  if(!paired){plane.classList.add('unaligned');msg('Antes/depois indisponível: dimensões diferentes. Exibindo somente o resultado sem deformação.')}
  c.width=shown.naturalWidth;c.height=shown.naturalHeight;
  refresh();observer=new ResizeObserver(refresh);observer.observe(viewport);
  if(!aligned){msg('Máscara desabilitada: o resultado e a imagem-base têm dimensões diferentes.');return;}
  const ctx=c.getContext('2d');
  if(mask){const saved=new Image();saved.src=mask;await readyImage(saved);if(!alive)return;ctx.drawImage(saved,0,0,c.width,c.height)}
  if(generation==='edit'||(generation==='clean'&&cleanMode==='inpaint'))bindNativeMask(c,shown,ctx);
 }).catch(()=>{if(alive)msg('Não foi possível preparar a geometria da imagem.')});
}
function bindNativeMask(c,image,ctx){
 let pointer=null,points=[],last=null,checkpoint=null;
 const pos=e=>nativePoint(c.getBoundingClientRect(),c.width,c.height,e.clientX,e.clientY);
 const save=()=>{mask=c.toDataURL('image/png');const label=$('.layer.active span');if(label)label.textContent='Ativa';msg('Máscara selecionada; original preservado.')};
 const reset=()=>{pointer=null;points=[];last=null;checkpoint=null};
 c.onpointerdown=e=>{
  if(pointer!==null||e.button!==0||e.isPrimary===false)return;
  const p=pos(e);if(!p)return;
  e.preventDefault();
  if(tool==='wand'&&mode==='edit'){
   const source=document.createElement('canvas');source.width=c.width;source.height=c.height;const sc=source.getContext('2d');sc.drawImage(image,0,0);
   let pixels=sc.getImageData(0,0,c.width,c.height).data,[x,y]=p.map(Math.floor),n=y*c.width+x,seen=new Uint8Array(c.width*c.height),q=[n],base=n*4,m=ctx.getImageData(0,0,c.width,c.height);
   while(q.length){let i=q.pop();if(i<0||i>=seen.length||seen[i])continue;seen[i]=1;let j=i*4;if(Math.abs(pixels[j]-pixels[base])+Math.abs(pixels[j+1]-pixels[base+1])+Math.abs(pixels[j+2]-pixels[base+2])>65)continue;m.data.set([40,198,224,130],j);if(i%c.width)q.push(i-1);if(i%c.width<c.width-1)q.push(i+1);q.push(i-c.width,i+c.width)}
   ctx.putImageData(m,0,0);save();return;
  }
  try{c.setPointerCapture(e.pointerId)}catch(_){return}
  pointer=e.pointerId;points=[p];last=p;checkpoint=ctx.getImageData(0,0,c.width,c.height);
  ctx.strokeStyle='rgb(36,200,225)';ctx.fillStyle='rgb(36,200,225)';ctx.lineWidth=mode==='clean'?2*params.radius:100;ctx.lineCap='round';
  ctx.beginPath();ctx.arc(p[0],p[1],ctx.lineWidth/2,0,Math.PI*2);ctx.fill();
 };
 c.onpointermove=e=>{if(pointer!==e.pointerId)return;const p=pos(e);
  if(!p){last=null;return}
  if(last){ctx.beginPath();ctx.moveTo(...last);ctx.lineTo(...p);ctx.stroke()}
  points.push(p);last=p;
 };
 c.onpointerup=e=>{if(pointer!==e.pointerId)return;
  if(tool==='lasso'&&mode==='edit'&&points.length>2){ctx.putImageData(checkpoint,0,0);ctx.beginPath();ctx.moveTo(...points[0]);for(const p of points.slice(1))ctx.lineTo(...p);ctx.closePath();ctx.fill()}
  reset();save();
 };
 c.onpointercancel=e=>{if(pointer===e.pointerId){ctx.putImageData(checkpoint,0,0);reset()}};
 c.onlostpointercapture=e=>{if(pointer===e.pointerId){ctx.putImageData(checkpoint,0,0);reset()}};
}
async function api(action,options={}){const r=await fetch('/api/process',{method:'POST',headers:{'Content-Type':'application/json','X-Foton-Token':token},body:JSON.stringify({action,image:mode==='clean'&&fixture?artifact:original,ref:reference,params,mask,mode:cleanMode,fixture,authorized,aligned:$('#aligned')?.checked,...options})});const j=await r.json();if(!r.ok)throw Error(j.error||'Falha de processamento');return j}
function drawHist(h){let c=$('.histogram');if(!c||!h)return;let ctx=c.getContext('2d'),max=Math.max(...h.flat());ctx.clearRect(0,0,240,92);h.forEach((a,i)=>{ctx.strokeStyle=['#f87379','#74d4a0','#43bce9'][i];ctx.beginPath();a.forEach((v,j)=>{let x=j*239/255,y=90-88*v/max;j?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.stroke()})}
async function run(action){if(busy)return;busy=true;const generation=opticalGeneration;msg('Processando localmente.');try{let old=result,j=await api(action==='optic'?'optics':action);if(generation!==opticalGeneration)return;result=j.image;if(j.recipe)recipe=j.recipe;if(action==='optic'){window.edges=j.edges||null;window.hist=j.hist||null;opticalMetrics=j.metrics||null}if(action==='edit')history.push({label:'Ajuste aplicado',image:old});render();msg('Processamento concluído localmente.')}catch(e){if(generation===opticalGeneration)msg(e.message)}finally{busy=false}}
function cube(){if(!recipe){msg('Clone primeiro para congelar a receita.');return}let s='TITLE "FOTON LUT RGB separável"\nLUT_3D_SIZE 33\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n';let f=(i,c)=>{let x=Math.round(i*255/32);return ((x+(recipe.lut[c][x]-x)*recipe.intensidade/100)/255).toFixed(6)};for(let b=0;b<33;b++)for(let g=0;g<33;g++)for(let r=0;r<33;r++)s+=`${f(r,0)} ${f(g,1)} ${f(b,2)}\n`;downloadText(s,'foton-receita.cube')}
const selections={cinema:[78,65,35,42],vintage:[50,25,70,10],golden:[90,80,8,55],cyber:[100,15,15,72]};
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.mode){mode=b.dataset.mode;split=50;params={};mask=null;result=mode==='clone'&&fixture?reference:original;authorized=false;invalidateOptics();render();return}const a=b.dataset.action;if(!a)return;if(['style','edit','clean','optic'].includes(a)){await run(a);return}if(a==='ref')$('#reference').click();else if(a==='p3')$('#profileFile').click();else if(a==='batch')$('#batch').click();else if(a==='export')download(result,'foton-resultado.png');else if(a==='lut')cube();else if(a==='restore'||a==='original'){invalidateOptics();history=[];mask=null;result=original;render()}else if(a==='undo'){invalidateOptics();result=history[Number(b.dataset.index)].image;history=history.slice(0,Number(b.dataset.index));render()}else if(a==='clear'){mask=null;render()}else if(['lasso','wand','brush'].includes(a)){tool=a;render()}else if(['fft','inpaint','noise','jpeg'].includes(a)){cleanMode=a;mask=null;render();msg('Modo: '+a)}else if(selections[a]){[params.color,params.light,params.grain,params.bloom]=selections[a];render();run('style')}else if(a==='toggle'){split=split===0?100:0;render()}else if(a==='compare'){split=50;render()}else if(a==='fit'||a==='actual'){zoomMode=a;render()}});
$('#import').onclick=()=>$('#file').click();$('#file').onchange=async e=>{if(!e.target.files[0])return;sourceName=e.target.files[0].name;original=await fileData(e.target.files[0]);result=original;fixture=false;mask=null;history=[];authorized=false;invalidateOptics();render();msg('Imagem importada localmente: '+sourceName)};$('#reference').onchange=async e=>{if(e.target.files[0]){reference=await fileData(e.target.files[0]);invalidateOptics();render();msg('Referência importada localmente.')}};$('#export').onclick=()=>download(result,'foton-resultado.png');$('#profile').onclick=()=>$('#profileFile').click();$('#profileFile').onchange=async e=>{try{let profile=(await fileData(e.target.files[0])).split(',')[1];let j=await api('p3',{profile,image:result});download(j.image,'foton-display-p3.png');msg('PNG convertido com ICC Display P3. Prévia permanece sRGB.')}catch(e){msg(e.message)}};$('#project').onclick=()=>downloadText(JSON.stringify({format:'foton-studio-web-project',version:1,sourceName,original,reference,result,mask,params,history,recipe,mode}), 'foton-studio-projeto.json');$('#batch').onchange=async e=>{const files=Array.from(e.target.files).slice(0,20),batchSettings={ref:reference,params:{...params}};let succeeded=0;for(const f of files){try{let j=await api('optics',{...batchSettings,image:await fileData(f),aligned:false});download(j.image,'foton-'+f.name.replace(/\.[^.]+$/,'')+'.png');succeeded++}catch(e){msg(e.message)}}msg(`Lote concluído: ${succeeded}/${files.length}`)};$('#help').onclick=()=>msg('Candidata local. Abra imagens próprias; exportação não substitui o original. ICC P3 requer perfil válido.');
(async()=>{try{[original,reference,artifact]=await Promise.all(['fixture.png','reference.png','artifact.png'].map(fetchData));result=reference;token=(await (await fetch('/api/status')).json()).token;render();msg('Demonstração autoral sintética · sem dados pessoais')}catch(e){msg(e.message)}})();
function validatedRecipe(r){
 if(r==null)return null;
 if(typeof r!=='object'||r.formato!=='foton-lut'||r.versao!==1||!Number.isInteger(r.intensidade)||r.intensidade<0||r.intensidade>100||!Array.isArray(r.lut)||r.lut.length!==3||!r.lut.every(channel=>Array.isArray(channel)&&channel.length===256&&channel.every(x=>Number.isInteger(x)&&x>=0&&x<=255)))throw Error('Receita LUT inválida');
 return {formato:'foton-lut',versao:1,intensidade:r.intensidade,lut:r.lut.map(c=>c.slice())};
}
$('#openProject').onclick=()=>$('#projectFile').click();
$('#projectFile').onchange=async e=>{
 try{
  const f=e.target.files[0];if(!f||f.size>100_000_000)throw Error('Projeto acima do limite de 100 MB');
  const j=JSON.parse(await f.text()),valid=s=>typeof s==='string'&&/^data:image\/(png|jpeg|webp|gif|bmp);base64,[a-zA-Z0-9+/=]+$/.test(s);
  if(j.format!=='foton-studio-web-project'||j.version!==1||![j.original,j.reference,j.result].every(valid)||(j.mask&&!valid(j.mask)))throw Error('Projeto inválido');
  // Validate before touching the current session. No imported label becomes HTML.
  const nextRecipe=validatedRecipe(j.recipe),nextHistory=[];
  if(j.history!=null){
   if(!Array.isArray(j.history)||j.history.length>100||!j.history.every(h=>h&&valid(h.image)))throw Error('Histórico inválido');
   for(const h of j.history)nextHistory.push({label:'Ajuste aplicado',image:h.image});
  }
  const ranges={color:[0,100],light:[0,100],grain:[0,100],bloom:[0,100],contrast:[-100,100],exposure:[-1,1],sat:[-100,100],sharp:[-100,100],fft:[0,100],radius:[1,80],defilter:[0,100],noise:[0,100],clahe:[.1,8],lut:[0,100]},nextParams={};
  for(const [k,[lo,hi]] of Object.entries(ranges))if(typeof j.params?.[k]==='number'&&Number.isFinite(j.params[k]))nextParams[k]=Math.max(lo,Math.min(hi,j.params[k]));
  const nextMode=['clone','edit','clean','optic'].includes(j.mode)?j.mode:mode;
  original=j.original;reference=j.reference;result=j.result;mask=j.mask||null;params=nextParams;recipe=nextRecipe;history=nextHistory;mode=nextMode;fixture=false;authorized=false;sourceName='Projeto restaurado';invalidateOptics();
  render();msg(mode==='optic'?'Projeto restaurado; execute a análise óptica novamente.':'Projeto restaurado; autorização de limpeza deve ser confirmada novamente.');
 }catch(e){msg(e.message)}
};
