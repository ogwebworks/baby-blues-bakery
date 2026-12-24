// The walk through the shop: 360 pictures at each stop, short videos between them, floating cards on top.
import { ITEMS, GROUPS } from '../data/walk.js';
const $=i=>document.getElementById('walk-'+i), {atan2,asin,sin,cos,tan,PI,min,max,abs,hypot,exp}=Math, calm=matchMedia('(prefers-reduced-motion:reduce)').matches, stage=$('stage'), cv=$('c'), vid=$('v');

const ORDER=Object.values(GROUPS).flat();
const base=n=>n.split('#')[0], OUT=['street','door','door_open'], EDGE=['street','door','door_open','shop','case','counter','deli','fridge'];
// what the floating cards offer at each spot: [box, words, where it leads]
const GUIDE={street:[['doorway','Front door','door']],door:[['doorway','Tap the door to open it','door_open']],door_open:[['doorway','Come in','shop'],['leaf','Close the door','door']],
 shop:[['board1','Design your own cake','#design'],['drip_slice','Cakes and pastries','case'],['cinnamon_roll','Danishes and rolls','counter'],['pound1','Breads','deli'],['cannoli','Pie fridge','fridge'],['doorway','Outside','door_open']],case:[['board0','Design your own cake','#design'],['cinnamon_roll','Danishes and rolls','counter'],['doorway','Outside','door_open']],counter:[['board1','Design your own cake','#design'],['drip_slice','Cakes and pastries','case'],['pound1','Breads','deli'],['doorway','Outside','door_open']],deli:[['cinnamon_roll','Danishes and rolls','counter'],['cannoli','Pie fridge','fridge'],['doorway','Outside','door_open']],fridge:[['pound1','Breads','deli'],['doorway','Outside','door_open']]};
const SHOW={shop:[],case:[...GROUPS.Cakes,'cream_puff','napoleon','eclair',...GROUPS['Cookies and bars'].slice(0,5),'loaf0','loaf1','loaf2'],counter:['croissant','danish','cinnamon_roll'],deli:['pound0','pound1','pound2','loaf0','loaf2','pie2','pie3','square'],fridge:[...GROUPS['Pies and dessert cups'],'cannoli']};
const closest=n=>{ const e=T.stops[at].at; return Object.keys(T.items).filter(k=>base(k)===n).sort((a,b)=>hypot(...T.items[a].slice(0,3).map((v,i)=>v-e[i]))-hypot(...T.items[b].slice(0,3).map((v,i)=>v-e[i])))[0] };
let T, at='street', yaw=0, pitch=0, vy=0, vp=0, fov=49, zoom=1, dirty=true, busy=false, started=false, muted=false, hover=null, W=1, H=1, drag=null, near0=null;

// ---- sound
let ac, master, bufs={}, loops={}; const raw={};
const fetchSounds=()=>{ for(const n of ['bell_open','bell_close','door_open','door_close','street','shop','step']) raw[n]=fetch('/walk/s/'+n+'.mp3').then(r=>r.arrayBuffer()).catch(()=>null) };
async function sound(){ fetchSounds(); ac=new (window.AudioContext||window.webkitAudioContext)(); ac.resume(); master=ac.createGain(); master.gain.value=muted?0:1; master.connect(ac.destination);
  await Promise.all(Object.keys(raw).map(async n=>{const b=await raw[n]; if(b) try{bufs[n]=await ac.decodeAudioData(b)}catch(e){}}));
  for(const n of ['street','shop']) if(bufs[n]){const s=ac.createBufferSource(),v=ac.createGain(),lp=ac.createBiquadFilter(); lp.type='lowpass'; s.buffer=bufs[n]; s.loop=true; s.loopStart=.06; s.loopEnd=s.buffer.duration-.08; v.gain.value=0; s.connect(lp).connect(v).connect(master); s.start(); loops[n]={v,lp}} mix() }
function play(n,vol=1,delay=0){ if(!ac||!bufs[n]) return; const s=ac.createBufferSource(),v=ac.createGain(); s.buffer=bufs[n]; v.gain.value=vol; s.connect(v).connect(master); s.start(ac.currentTime+delay) }
function mix(){ if(!loops.street||!loops.shop) return; const t=ac.currentTime, i=!OUT.includes(at); loops.street.v.gain.setTargetAtTime(i?.16:1,t,.4); loops.street.lp.frequency.setTargetAtTime(i?650:18000,t,.4); loops.shop.v.gain.setTargetAtTime(i?1:0,t,.4) }

// ---- the 360 picture, drawn by the graphics chip
const gl=cv.getContext('webgl',{antialias:false,alpha:false,powerPreference:'high-performance'}); let U, tex={}, wait={};
function setup(){ const sh=(t,s)=>{const o=gl.createShader(t); gl.shaderSource(o,s); gl.compileShader(o); return o}, p=gl.createProgram();
  gl.attachShader(p,sh(gl.VERTEX_SHADER,'attribute vec2 a;varying vec2 q;void main(){q=a;gl_Position=vec4(a,0.,1.);}'));
  gl.attachShader(p,sh(gl.FRAGMENT_SHADER,'precision highp float;varying vec2 q;uniform vec3 r,u,f;uniform vec2 k;uniform float m;uniform sampler2D a,b;vec3 s(sampler2D t,vec2 c){return texture2D(t,c).rgb;}void main(){vec3 d=normalize(f+r*q.x*k.x+u*q.y*k.y);vec2 c=vec2(.5+atan(d.x,d.y)*.15915494,.5-asin(clamp(d.z,-1.,1.))*.31830989);gl_FragColor=vec4(m<1.?mix(s(b,c),s(a,c),m):s(a,c),1.);}'));
  gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.bindAttribLocation(p,0,'a'); gl.vertexAttribPointer(gl.getAttribLocation(p,'a'),2,gl.FLOAT,false,0,0);
  U=Object.fromEntries(['r','u','f','k','m','a','b'].map(n=>[n,gl.getUniformLocation(p,n)])); gl.uniform1i(U.a,0); gl.uniform1i(U.b,1) }
const small=()=>gl.getParameter(gl.MAX_TEXTURE_SIZE)<8192||(matchMedia('(pointer:coarse)').matches&&min(screen.width,screen.height)<900);
function pano(n){ if(tex[n]) return Promise.resolve(tex[n]); return wait[n]??=(async()=>{ const b=await (await fetch(`/walk/p/${n}${T.small&&small()?'-s':''}.webp`)).blob(), im=await createImageBitmap(b), t=gl.createTexture(); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D,t); gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im); for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D,k,v); im.close(); delete wait[n]; tex[n]=t;
  for(const o in tex) if(Object.keys(tex).length>4&&o!==at&&o!==n&&abs(EDGE.indexOf(o)-EDGE.indexOf(at))>1){ gl.deleteTexture(tex[o]); delete tex[o] } return t })().catch(e=>{delete wait[n]; throw e}) }
function basis(){ const f=[sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)], r=[cos(yaw),-sin(yaw),0], u=[-sin(yaw)*sin(pitch),-cos(yaw)*sin(pitch),cos(pitch)]; return {f,r,u} }
function lens(){ const t=tan(T.fov*PI/360), a=W/H; return a>16/9?{x:t*16/9*zoom,y:t*16/9/a*zoom}:{x:t*a*zoom,y:t*zoom} } // same crop as the walking video, so they line up
let fade=null;
function draw(){ const t=tex[at]; if(!t) return; const {f,r,u}=basis(), k=lens(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D,t); let m=1; if(fade){ m=min(1,(performance.now()-fade.t0)/fade.ms); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D,tex[fade.from]||t); if(m>=1) fade=null; else dirty=true }
  gl.uniform3fv(U.f,f); gl.uniform3fv(U.r,r); gl.uniform3fv(U.u,u); gl.uniform2f(U.k,k.x,k.y); gl.uniform1f(U.m,m); gl.drawArrays(gl.TRIANGLES,0,3); cards(f,r,u,k) }
function fit(){ W=stage.clientWidth; H=stage.clientHeight; const d=min(devicePixelRatio||1,2); cv.width=W*d; cv.height=H*d; gl.viewport(0,0,cv.width,cv.height); dirty=true }

// ---- floating cards
const boxOf=n=>n==='leaf'?[-1.76,-.46,1.1,.06,.44,1]:T.items[n], view=(p,f,r,u,k)=>{ const e=T.stops[at].at, d=p.map((v,i)=>v-e[i]), z=d[0]*f[0]+d[1]*f[1]+d[2]*f[2]; if(z<.05) return null; return [W/2*(1+(d[0]*r[0]+d[1]*r[1]+d[2]*r[2])/z/k.x),H/2*(1-(d[0]*u[0]+d[1]*u[1]+d[2]*u[2])/z/k.y)] };
let deck=[];
function deal(){ const G=(GUIDE[at]||[]).map(([b,w,to])=>({b,w,to})), I=(SHOW[at]||[]).map(n=>({b:closest(n),w:ITEMS[n][0],item:n})); deck=[...G,...I];
  $('cards').replaceChildren(...deck.map(c=>{ const e=document.createElement('button'), s=document.createElement('span'); s.textContent=c.w; e.append(s,document.createElement('i')); if(c.to) e.className='go'; e.onclick=()=>c.to?walk(c.to):open(c.item); e.onfocus=()=>{ if(e.matches(':focus-visible')) face(c.b) }; e.setAttribute('aria-label',c.w); c.e=e; return e })); for(const c of deck){ c.w2=c.e.offsetWidth; c.h2=c.e.offsetHeight } dirty=true }
function cards(f,r,u,k){ $('cards').style.visibility=busy||!started?'hidden':''; if(busy||!started) return; const used=[];
  for(const c of deck){ const b=boxOf(c.b), door=c.b==='doorway'; const p=view([b[0],b[1],door?1.62:b[2]+b[5]],f,r,u,k); c.p=p&&p[0]>-20&&p[0]<W+20&&p[1]>76&&p[1]<H+10?p:null; c.d=c.p?hypot(p[0]-W/2,p[1]-H/2)-(c.to?1e4:0):1e9 }
  for(const c of [...deck].sort((a,b)=>a.d-b.d)){ const s=c.e.style; if(!c.p){ s.opacity=0; s.pointerEvents='none'; continue } s.opacity=1; s.pointerEvents=''; const x=min(W-c.w2/2-6,max(c.w2/2+6,c.p[0])), R=[x-c.w2/2-4,c.p[1]-c.h2-2,x+c.w2/2+4,c.p[1]-8], full=c.p[1]-c.h2>76&&!used.some(q=>q[0]<R[2]&&q[2]>R[0]&&q[1]<R[3]&&q[3]>R[1]);
    if(full) used.push(R); c.e.classList.toggle('dot',!full); c.e.classList.toggle('on',hover===c.b); s.zIndex=hover===c.b?2:full?1:0; s.transform=`translate(${full?x:c.p[0]}px,${c.p[1]}px) translate(-50%,-100%)` } }

// ---- what is under the pointer: a ray from the eye through every box
function pick(cx,cy){ const o=stage.getBoundingClientRect(), px=cx-o.left, py=cy-o.top; const {f,r,u}=basis(), k=lens(), a=(px/W*2-1)*k.x, b=(1-py/H*2)*k.y, d=[0,1,2].map(i=>f[i]+r[i]*a+u[i]*b), e=T.stops[at].at; let best=null, bd=1e9; const out=OUT.includes(at);
  for(const n of [...Object.keys(T.items),...(at==='door_open'?['leaf']:[])]){ if(out!==OUTSIDE.has(n)&&n!=='doorway') continue; const B=boxOf(n); let lo=0, hi=1e9; for(let i=0;i<3;i++){ const w=max(B[i+3],.02), q=1/(d[i]||1e-9), s=(B[i]-w-e[i])*q, t=(B[i]+w-e[i])*q; lo=max(lo,min(s,t)); hi=min(hi,max(s,t)) } if(hi>lo&&lo<bd){ bd=lo; best=n } }
  if(!best&&d[2]<0){ const s=-e[2]/d[2]; if(s<9) return {floor:[e[0]+d[0]*s,e[1]+d[1]*s]} } return best?{n:best}:null }
const OUTSIDE=new Set(['bell','sandwich','table','neon','window','card','leaf']);
function tap(h){ if(!h) return; const n=h.n;
  if(h.floor){ const near=EDGE.filter(s=>s!==at&&s!=='door_open').map(s=>[hypot(T.stops[s].at[0]-h.floor[0],T.stops[s].at[1]-h.floor[1]),s]).sort((a,b)=>a[0]-b[0])[0], here=hypot(T.stops[at].at[0]-h.floor[0],T.stops[at].at[1]-h.floor[1]); if(near[0]<here) walk(near[1]==='door'&&at==='door_open'?'shop':near[1]); return }
  if(ITEMS[base(n)]) return open(base(n)); if(n==='doorway') return walk({street:'door',door:'door_open',door_open:'shop'}[at]||'door_open'); if(n==='leaf') return walk('door');
  if(n==='bell'){ play('bell_open',.8); return tip('The bell over the door') } if(n==='card'||n==='welcome') return ask(); if(n.startsWith('board')) return walk('#design'); if(n==='clock') return tip(new Date().toLocaleTimeString([],{hour:'numeric',minute:'2-digit'})+' where you are');
  tip({sandwich:'Cakes, pies and pastries inside',table:'Two chairs in the shade',neon:'The sign in the window',window:'Click the door to go in',print:'Our little cake'}[n]||'') }
let tipT; function tip(s,ms=2600){ $('tip').textContent=s; $('tip').className=''; clearTimeout(tipT); tipT=setTimeout(()=>$('tip').className='off',ms) }

// ---- moving
const turn=(a,b)=>{ let d=(b-a)%(2*PI); if(d>PI) d-=2*PI; if(d<-PI) d+=2*PI; return d }, aimAt=d=>[atan2(d[0],d[1]),asin(d[2])], ease=x=>x*x*(3-2*x);
function swing(y,p,ms){ const y0=yaw,p0=pitch,z0=zoom,dy=turn(yaw,y),t0=performance.now(); vy=vp=0; if(calm||abs(dy)+abs(p-p0)+abs(z0-1)<.004){ yaw=y; pitch=p; zoom=1; dirty=true; return Promise.resolve() } ms=min(ms,260+abs(dy)*380); return new Promise(r=>{ (function s(t){ const k=ease(min(1,max(0,(t-t0)/ms))); yaw=y0+dy*k; pitch=p0+(p-p0)*k; zoom=z0+(1-z0)*k; dirty=true; k<1?requestAnimationFrame(s):r() })(t0) }) }
function face(n){ const b=boxOf(n), e=T.stops[at].at, d=[b[0]-e[0],b[1]-e[1],b[2]-e[2]], l=hypot(...d); swing(atan2(d[0],d[1]),asin(d[2]/l),500) }
const clip={}; const film=n=>clip[n]??=fetch('/walk/m/'+n+'.mp4').then(r=>{ if(!r.ok) throw 0; return r.blob() }).then(b=>URL.createObjectURL(b)).catch(()=>{delete clip[n]});
const legOf=(a,b)=>{ for(const n in T.legs){ const L=T.legs[n]; if(L.a===a&&L.b===b) return n; if(L.a===b&&L.b===a) return n+'-r' } };
const FX={open:()=>{play('door_open',.9);play('bell_open',.8,.55)},'open-r':()=>{play('bell_close',.6,.55);play('door_close',.95,1.25)}};
async function hop(b){ const a=at, n=legOf(a,b); await swing(...aimAt(T.stops[a].look),700); const next=pano(b); if(FX[n]) FX[n](); else if(!calm){ const s=T.legs[n.replace('-r','')].sec; for(let t=.25;t<s-.2;t+=.58) play('step',.42,t) } if(n==='door_shop-r') play('door_open',.7);
  const src=!calm&&await film(n); await next.catch(()=>{});
  if(src) try{ vid.src=src; await new Promise((r,j)=>{ vid.onerror=j; vid.oncanplay=r; vid.load(); setTimeout(j,4000) }); await vid.play(); await new Promise(r=>vid.requestVideoFrameCallback?vid.requestVideoFrameCallback(r):setTimeout(r,60)); vid.style.opacity=1;
    at=b; mix(); [yaw,pitch]=aimAt(T.stops[b].look); await new Promise(r=>{ vid.onended=r; setTimeout(r,T.legs[n.replace('-r','')].sec*1000+1500) }); await pano(b); draw(); vid.style.transition='opacity .25s'; vid.style.opacity=0; await new Promise(r=>setTimeout(r,250)); vid.style.transition=''; if(n==='door_shop'){ play('door_close',.6); play('bell_close',.38,.2) } return }catch(e){ vid.style.opacity=0 }
  await pano(b); fade=calm||at===b?null:{from:a,t0:performance.now(),ms:450}; at=b; mix(); [yaw,pitch]=aimAt(T.stops[b].look); dirty=true; if(fade) await new Promise(r=>setTimeout(r,450)) }
async function walk(to){ if(to==='#design') return document.getElementById('design').scrollIntoView({behavior:calm?'auto':'smooth'}); if(busy||to===at||!started) return; busy=true; hover=null; $('tip').className='off'; let i=EDGE.indexOf(at); const j=EDGE.indexOf(to);
  try{ while(i!==j){ i+=j>i?1:-1; if(EDGE[i]&&abs(j-i)>=1) film(legOf(EDGE[i],EDGE[i+(j>i?1:-1)])); await hop(EDGE[i]) } }catch(e){ tip('That part did not load. Please try again.') } busy=false; arrive() }
function arrive(){ deal(); const i=EDGE.indexOf(at); for(const k of [i+1,i-1]) if(EDGE[k]){ film(legOf(at,EDGE[k])); pano(EDGE[k]).catch(()=>{}) } $('c').setAttribute('data-at',at) }
function step(d){ const n=EDGE[EDGE.indexOf(at)+d]; if(n) walk(n) }
function tick(){ if(!drag&&(abs(vy)>1e-5||abs(vp)>1e-5)){ yaw+=vy; pitch=clampP(pitch+vp); vy*=.93; vp*=.93; dirty=true } if(dirty&&seen){ dirty=false; draw() } requestAnimationFrame(tick) }
const clampP=p=>min(1.2,max(-1.2,p));

// ---- input
stage.addEventListener('pointerdown',e=>{ if(e.button||busy||!started||e.target.closest('button')) return; drag={x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY,far:false}; vy=vp=0; stage.setPointerCapture(e.pointerId) });
stage.addEventListener('pointermove',e=>{ if(drag){ const k=lens(), a=2*k.x/W, b=2*k.y/H; vy=-(e.clientX-drag.x)*a; vp=(e.clientY-drag.y)*b; yaw+=vy; pitch=clampP(pitch+vp); drag.x=e.clientX; drag.y=e.clientY; drag.t=e.timeStamp; if(hypot(e.clientX-drag.x0,e.clientY-drag.y0)>6){ drag.far=true; stage.classList.add('drag') } dirty=true }
  else if(!busy&&started&&e.pointerType==='mouse'&&!e.target.closest('button')){ const h=pick(e.clientX,e.clientY); stage.classList.toggle('hit',!!(h&&h.n)); if((h&&h.n||null)!==hover){ hover=h&&h.n||null; const w=hover&&ITEMS[base(hover)]; if(w&&!deck.some(c=>c.b===hover)) tip(w[0],1500); dirty=true } } });
stage.addEventListener('pointerup',e=>{ if(!drag) return; const d=drag; drag=null; stage.classList.remove('drag'); if(e.timeStamp-(d.t||0)>80) vy=vp=0; if(!d.far) tap(pick(e.clientX,e.clientY)) }); stage.addEventListener('pointercancel',()=>{drag=null;stage.classList.remove('drag')});
stage.addEventListener('keydown',e=>{ if(!started||document.querySelector('dialog[open]')) return; if(busy){ if(e.key.startsWith('Arrow')) e.preventDefault(); return } const k=e.key; if(k==='ArrowLeft'||k==='ArrowRight'){ swing(yaw+(k==='ArrowLeft'?-.5:.5),pitch,350) } else if(k==='ArrowUp') step(1); else if(k==='ArrowDown') step(-1); else return; e.preventDefault() });
// quiet when the walk is scrolled away or the tab is hidden
let seen=true; const hush=()=>{ if(!ac) return; const on=seen&&!document.hidden; on?ac.resume():ac.suspend() }; document.addEventListener('visibilitychange',hush); new IntersectionObserver(([e])=>{ seen=e.isIntersecting; if(seen) dirty=true; hush() },{threshold:.15}).observe(stage);

// ---- close-ups, menu, order
function open(n){ near0=n; const [t,d]=ITEMS[n]; $('pic').src='/walk/c/'+n+'.webp'; $('pic').alt=t+', up close'; $('name').textContent=t; $('desc').textContent=d; if(!$('near').open) $('near').showModal() }
const flip=d=>open(ORDER[(ORDER.indexOf(near0)+d+ORDER.length)%ORDER.length]);
function ask(n,mine){ for(const d of document.querySelectorAll('dialog[open]')) d.close(); const m=$('mine'); m.hidden=!mine?.picture; if(mine){ $('what').value=mine.what; if(mine.picture) m.src=mine.picture; for(const [k,v] of [['flavor',mine.flavor],['occasion',mine.occasion]]){ const o=v&&[...$('f').elements[k].options].find(o=>o.text.toLowerCase()===v.toLowerCase()); if(o) o.selected=true } } else if(n) $('what').value=ITEMS[n][0]; $('f').hidden=false; $('sent').textContent=''; $('order').showModal() }
addEventListener('order',e=>ask(null,e.detail)); // from the cake studio
// every "Order" link on this page opens the order form here
document.addEventListener('click',e=>{ const a=e.target.closest(`a[href="${stage.dataset.order}"]`); if(!a||e.ctrlKey||e.metaKey||e.shiftKey) return; e.preventDefault(); a.closest('details')?.removeAttribute('open'); ask() });
for(const b of document.querySelectorAll('[data-item]')) b.addEventListener('click',()=>open(b.dataset.item));
$('prev').onclick=()=>flip(-1); $('next').onclick=()=>flip(1); $('shut').onclick=()=>$('near').close(); $('want').onclick=()=>ask(near0);
$('near').addEventListener('keydown',e=>{ if(e.key==='ArrowLeft') flip(-1); if(e.key==='ArrowRight') flip(1) });
for(const d of document.querySelectorAll('dialog')) d.addEventListener('click',e=>{ if(e.target===d&&(e.clientX||e.clientY)){ const b=d.getBoundingClientRect(); if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom) d.close() } });
for(const b of document.querySelectorAll('[data-close]')) b.onclick=()=>b.closest('dialog').close();
$('f').onsubmit=async e=>{ e.preventDefault(); const f=$('f'), to=f.dataset.endpoint, b=f.querySelector('[type=submit]');
  if(!to){ f.hidden=true; $('sent').textContent='Online orders are not switched on yet, so nothing has been sent.'; return }
  b.disabled=true; $('sent').textContent='Sending…';
  try{ const r=await fetch(to,{method:'POST',body:new FormData(f),headers:{Accept:'application/json'}}); if(!r.ok) throw 0; f.hidden=true; f.reset(); $('sent').textContent='Sent. A local baker will reply with a quote.' }catch(x){ $('sent').textContent='That did not send. Your answers are still here, so please try again.' } b.disabled=false };
$('mute').onclick=()=>{ muted=!muted; $('mute').textContent=muted?'Sound off':'Sound on'; $('mute').setAttribute('aria-pressed',muted); if(master) master.gain.setTargetAtTime(muted?0:1,ac.currentTime,.03) };
$('go').onclick=()=>{ if(started) return; started=true; $('load').classList.add('off'); $('still').classList.add('off'); $('mute').hidden=$('tools').hidden=false; sound(); arrive(); tip(matchMedia('(pointer:coarse)').matches?'Swipe to look around. Tap the door to walk up to it.':'Drag to look around. Click the door to walk up to it.',5000); stage.focus({preventScroll:true}) };

async function begin(){ if(!gl) throw 0; setup(); T=await (await fetch('/walk/tour.json')).json(); addEventListener('resize',()=>{ fit(); draw() }); await pano(at); [yaw,pitch]=aimAt(T.stops[at].look); fit(); requestAnimationFrame(tick); film('street_door'); $('go').disabled=false; $('go').textContent='Come in' }
begin().catch(()=>{ $('go').textContent='The walk could not load here'; });
