// The cake studio: reads the form, draws the cake, writes the plain-English summary that goes into the order request.
import { cakeView } from './cake.js';
import { START, BASE } from '../data/designer.js';
const root=document.querySelector('[data-studio]'), f=root.querySelector('form'), $=s=>root.querySelector(s), cv=$('.studio__cake'), sv=$('.studio__slice'), wait=$('.studio__wait');
const val=n=>f.elements[n]?.value??'', name=n=>(root.querySelector(`input[name="${n}"]:checked`)?.dataset.label||'').toLowerCase();
const kind=()=>root.querySelector('[name=kind]:checked').value;
const design=()=>kind()==='cups'?{kind:'cups',shape:'cups',icing:val('c_icing'),pipe:val('pipe'),cuptop:val('cuptop'),liner:val('liner'),sponge:val('c_sponge'),msg:''}
  :{kind:'cake',shape:val('shape'),icing:val('icing'),finish:val('finish'),drip:val('drip'),border:val('border'),bcol:val('bcol'),top:val('top'),tcol:val('tcol'),msg:val('msg'),mcol:val('mcol'),candles:f.elements.candles.checked,sponge:val('sponge'),filling:val('filling')};
const cap=s=>s[0].toUpperCase()+s.slice(1), list=a=>a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a.at(-1);
export function summary(d){
  if(d.kind==='cups') return `${val('count')} ${name('c_sponge')} cupcakes with ${name('c_icing')} frosting piped as a ${name('pipe')}${d.cuptop?', topped with '+name('cuptop').replace(/^strawberry$/,'a strawberry'):''}, in ${name('liner')} paper cases.`;
  const shape={round1:'round cake',round2:'two-tier round cake',round3:'three-tier round cake',heart:'heart cake',square:'square cake',sheet:'sheet cake'}[d.shape], parts=[];
  if(d.drip) parts.push(`a ${name('drip')} drip`); if(d.border) parts.push({shell:`a ${name('bcol')} shell border`,bead:`a ${name('bcol')} bead border`,rosette:`a ${name('bcol')} rosette border`}[d.border]);
  if(d.top) parts.push(['berries','sprinkles'].includes(d.top)?name('top'):`${name('tcol')} ${name('top')}`); if(d.candles) parts.push('candles');
  return cap(`${name('sponge')} ${shape} with ${name('filling')} filling, in ${d.finish==='smooth'?'':name('finish')+' '}${name('icing')} buttercream${parts.length?', with '+list(parts):''}.${d.msg.trim()?` Writing: “${d.msg.trim()}”.`:''}`) }

// ---- background follows the cake
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)), sat=c=>Math.max(...c)-Math.min(...c);
function tint(d){ const a=[d.icing,d.top&&!['berries','sprinkles'].includes(d.top)?d.tcol:'',d.drip,d.liner,d.bcol,'#a9d3f0'].filter(Boolean).map(rgb).find(c=>sat(c)>46)||[169,211,240], k=Math.min(1.14,52/(255-Math.min(...a))), t=`rgb(${a.map(v=>Math.round(255-(255-v)*k)).join(' ')})`, r=document.documentElement.style; if(r.getPropertyValue('--tint')!==t){ r.setProperty('--tint',t); dispatchEvent(new Event('tint')) } }

// ---- the pictures load as the studio comes near
let cake=null, slice=null, live=false, last='';
async function update(){ const d=design(); $('[data-summary]').textContent=summary(d); tint(d);
  for(const o of root.querySelectorAll('[data-name]')) o.textContent=root.querySelector(`input[name="${o.dataset.name}"]:checked`)?.dataset.label||'';
  $('[data-set=bcol]').classList.toggle('is-off',!d.border&&d.kind==='cake'); $('[data-set=tcol]').classList.toggle('is-off',['','berries','sprinkles'].includes(d.top));
  $('[data-set=bcol]').disabled=!d.border&&d.kind==='cake'; $('[data-set=tcol]').disabled=d.kind==='cake'&&['','berries','sprinkles'].includes(d.top);
  cv.setAttribute('aria-label','Your design: '+summary(d)); sv.classList.toggle('on',d.kind==='cake'&&open==='inside'); if(!live||!cake) return;
  const slow=setTimeout(()=>wait.textContent='Putting your cake together',450), swap=last&&last!==d.shape; if(swap) cv.classList.add('swap'); last=d.shape;
  try{ const go=async()=>{ if(swap) await new Promise(r=>setTimeout(r,130)); return cake.show(d) }; if(await go()){ clearTimeout(slow); wait.textContent=''; cv.classList.remove('swap') } if(d.kind==='cake'&&open==='inside') await slice.show({...d,kind:'slice',shape:'slice',msg:''}) }
  catch(e){ wait.textContent='The picture did not load, but your choices are saved below.'; cv.classList.remove('swap') } clearTimeout(slow) }
function wake(){ if(live) return; live=true; try{ cake=cakeView(cv); slice=cakeView(sv) }catch(e){ cake=null } if(!cake){ wait.textContent='This browser cannot draw the cake. Your choices still work.'; return } update() }
const near=new IntersectionObserver(([e])=>{ if(e.isIntersecting){ near.disconnect(); wake() } },{rootMargin:'120% 0px'}); near.observe(root);

// ---- tabs
let open='shape'; const tabs=[...root.querySelectorAll('[role=tab]')];
function tab(t,focus){ const set=[...t.parentElement.children]; for(const b of set){ const on=b===t; b.setAttribute('aria-selected',on); b.tabIndex=on?0:-1 } for(const p of root.querySelectorAll('[role=tabpanel]')) p.hidden=p.id!==t.getAttribute('aria-controls'); open=t.id.slice(2); if(focus) t.focus(); t.scrollIntoView({block:'nearest',inline:'nearest'}); update() }
for(const t of tabs){ t.onclick=()=>tab(t); t.onkeydown=e=>{ const s=[...t.parentElement.children], i=s.indexOf(t), j={ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:s.length-1}[e.key]; if(j===undefined) return; e.preventDefault(); tab(s[(j+s.length)%s.length],true) } }
let typing; root.addEventListener('input',e=>{ if(e.target.name==='kind'){ const k=kind(); for(const x of root.querySelectorAll('[data-for]')) x.hidden=x.dataset.for!==k; $('#studio-title').textContent=k==='cups'?'Design cupcakes':'Design your cake'; return tab(root.querySelector(`.studio__tabs[data-for=${k}] [aria-selected=true]`)) } clearTimeout(typing); e.target.name==='msg'?typing=setTimeout(update,120):update() });
export function load(o){ const d={...BASE,...o}; root.querySelector('[name=kind][value=cake]').checked=true; for(const n in d){ const el=f.elements[n]; if(!el) continue; if(n==='candles') el.checked=!!d[n]; else if(el instanceof RadioNodeList){ for(const r of el) r.checked=r.value===d[n] } else el.value=d[n] } update() }
for(const b of root.querySelectorAll('[data-start]')) b.onclick=()=>load(START[b.dataset.start]);
f.addEventListener('submit',e=>{ e.preventDefault(); dispatchEvent(new CustomEvent('order',{detail:{what:summary(design()),picture:cake?.shot(),flavor:name(kind()==='cups'?'c_sponge':'sponge'),occasion:/birthday/i.test(val('msg'))&&kind()==='cake'?'Birthday':''}})) });
update();
