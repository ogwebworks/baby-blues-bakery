// The walk through the shop. Scrolling is the walking: it steps through short videos between the stops,
// and at each stop a 360 picture takes over, so you can look around and pick things.
import { fresh } from './order.js';
import { ITEMS, GROUPS } from '../data/walk.js';
import { EDGE, LEGS, SPAN, TOTAL } from '../data/route.js';
const $=i=>document.getElementById('walk-'+i), {atan2,asin,sin,cos,tan,PI,min,max,abs,hypot,exp}=Math, calm=matchMedia('(prefers-reduced-motion:reduce)').matches, stage=$('stage'), cv=$('c'), wrap=$('stage').closest('.walk');

wrap.dataset.live=''; // tells the page this script got this far
const ORDER=Object.keys(ITEMS);
const base=n=>n.split('#')[0], OUT=['street','door','door_open'];
// what the floating cards offer at each spot: [box, words, where it leads]
const GUIDE={
 shop:[['board1','Design your own cake','#design'],['drip_slice','Cakes and pastries','case'],['cinnamon_roll','Danishes and rolls','counter'],['pound1','Breads','deli'],['cannoli','Pie fridge','fridge'],['doorway','Outside','door_open']],case:[['board0','Design your own cake','#design'],['cinnamon_roll','Danishes and rolls','counter'],['doorway','Outside','door_open']],counter:[['board1','Design your own cake','#design'],['drip_slice','Cakes and pastries','case'],['pound1','Breads','deli'],['doorway','Outside','door_open']],deli:[['cinnamon_roll','Danishes and rolls','counter'],['cannoli','Pie fridge','fridge'],['doorway','Outside','door_open']],fridge:[['pound1','Breads','deli'],['doorway','Outside','door_open']]};
const SHOW={shop:[],case:[...GROUPS.Cakes,'cream_puff','napoleon','eclair',...GROUPS['Cookies and bars'].slice(0,5),'loaf0','loaf1','loaf2'],counter:['croissant','danish','cinnamon_roll'],deli:['pound0','pound1','pound2','loaf0','loaf2','pie2','pie3','square'],fridge:[...GROUPS.Pies,'cup0','cup2','cannoli']};
const closest=n=>{ const e=T.stops[at].at; return Object.keys(T.items).filter(k=>base(k)===n).sort((a,b)=>hypot(...T.items[a].slice(0,3).map((v,i)=>v-e[i]))-hypot(...T.items[b].slice(0,3).map((v,i)=>v-e[i])))[0] };
let T, at='street', yaw=0, pitch=0, vy=0, vp=0, fov=49, zoom=1, dirty=true, busy=false, started=false, muted=true, hover=null, W=1, H=1, drag=null, near0=null;

// ---- sound
let ac, master, bufs={}, loops={}; const raw={};
const fetchSounds=()=>{ for(const n of ['bell_open','bell_close','door_open','door_close','street','shop','step']) raw[n]=fetch('/walk/s/'+n+'.mp3').then(r=>r.arrayBuffer()).catch(()=>null) };
async function sound(){ fetchSounds(); ac=new (window.AudioContext||window.webkitAudioContext)(); ac.resume(); master=ac.createGain(); master.gain.value=muted?0:1; master.connect(ac.destination);
  await Promise.all(Object.keys(raw).map(async n=>{const b=await raw[n]; if(b) try{bufs[n]=await ac.decodeAudioData(b)}catch(e){}}));
  for(const n of ['street','shop']) if(bufs[n]){const s=ac.createBufferSource(),v=ac.createGain(),lp=ac.createBiquadFilter(); lp.type='lowpass'; s.buffer=bufs[n]; s.loop=true; s.loopStart=.06; s.loopEnd=s.buffer.duration-.08; v.gain.value=0; s.connect(lp).connect(v).connect(master); s.start(); loops[n]={v,lp}} mix() }
function play(n,vol=1,delay=0){ if(!ac||!bufs[n]) return; const s=ac.createBufferSource(),v=ac.createGain(); s.buffer=bufs[n]; v.gain.value=vol; s.connect(v).connect(master); s.start(ac.currentTime+delay) }
function mix(){ if(!loops.street||!loops.shop) return; const t=ac.currentTime, i=!OUT.includes(at); loops.street.v.gain.setTargetAtTime(i?.16:1,t,.4); loops.street.lp.frequency.setTargetAtTime(i?650:18000,t,.4); loops.shop.v.gain.setTargetAtTime(i?1:0,t,.4) }

// ---- the 360 picture, drawn by the graphics chip
let gl=cv.getContext('webgl',{antialias:false,alpha:false,powerPreference:'high-performance'}), U, tex={}, wait={}; // without it the films still walk you round; you just can't turn your head
cv.addEventListener('webglcontextlost',()=>{ gl=null; tex={}; dirty=true });
function setup(){ const sh=(t,s)=>{const o=gl.createShader(t); gl.shaderSource(o,s); gl.compileShader(o); return o}, p=gl.createProgram();
  gl.attachShader(p,sh(gl.VERTEX_SHADER,'attribute vec2 a;varying vec2 q;void main(){q=a;gl_Position=vec4(a,0.,1.);}'));
  gl.attachShader(p,sh(gl.FRAGMENT_SHADER,'precision highp float;varying vec2 q;uniform vec3 r,u,f;uniform vec2 k;uniform float m,e;uniform sampler2D a,b;vec3 s(sampler2D t,vec2 c){vec3 o=texture2D(t,c).rgb,n=texture2D(t,c+vec2(e,0.)).rgb+texture2D(t,c-vec2(e,0.)).rgb+texture2D(t,c+vec2(0.,e+e)).rgb+texture2D(t,c-vec2(0.,e+e)).rgb;return clamp(o+(o-n*.25)*.9,0.,1.);}void main(){vec3 d=normalize(f+r*q.x*k.x+u*q.y*k.y);vec2 c=vec2(.5+atan(d.x,d.y)*.15915494,.5-asin(clamp(d.z,-1.,1.))*.31830989);gl_FragColor=vec4(m<1.?mix(s(b,c),s(a,c),m):s(a,c),1.);}'));
  gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.bindAttribLocation(p,0,'a'); gl.vertexAttribPointer(gl.getAttribLocation(p,'a'),2,gl.FLOAT,false,0,0);
  U=Object.fromEntries(['r','u','f','k','m','e','a','b'].map(n=>[n,gl.getUniformLocation(p,n)])); gl.uniform1i(U.a,0); gl.uniform1i(U.b,1) }
const small=()=>gl.getParameter(gl.MAX_TEXTURE_SIZE)<8192||(matchMedia('(pointer:coarse)').matches&&min(screen.width,screen.height)<900);
// Big files come one at a time, what you will walk through next first; the light copies three at a time. One that hangs for nine seconds stops holding up the rest.
const jobs=[], light=/\/l[ah]?\/|json/; let live=0, late=0, here=0, spared=false; const entering=()=>document.documentElement.classList.contains('intro');
function get(url,rank){ return new Promise((res,rej)=>{ jobs.push({url,rank,res,rej,k:0}); pump() }) }
function pump(){ while(jobs.length){ let b=0; jobs.forEach((j,i)=>{ if(j.rank()<jobs[b].rank()) b=i }); if(live-late>=(light.test(jobs[b].url)?3:1)) return; const [j]=jobs.splice(b,1); let slow=0; live++; const tm=setTimeout(()=>{ slow=1; late++; pump() },9000); (async()=>{ const r=await fetch(j.url); if(!r.ok) throw 0; return r.blob() })().then(j.res,()=>{ if(++j.k<3) setTimeout(()=>{ jobs.push(j); pump() },500*j.k); else j.rej(new Error(j.url)) }).finally(()=>{ clearTimeout(tm); live--; late-=slow; pump(); if(!live&&!jobs.length&&!spared&&!entering()&&started&&!navigator.connection?.saveData){ spared=true; dispatchEvent(new Event('spare')) } }) } }
const pics={}; // decoded pictures waiting to be shown
function pano(n){ if(!gl||tex[n]||pics[n]) return Promise.resolve(); return wait[n]??=(async()=>{ const e=EDGE.indexOf(n), b=await get(`/walk/p/${n}${T.small&&small()?'-s':''}.webp`,()=>entering()?99:e===here&&!OUT.includes(n)&&performance.now()-moved>900?4.5:20+2*abs(e-here)); pics[n]=await createImageBitmap(b); pics[n].texel=1/pics[n].width })().finally(()=>{ delete wait[n] }) }
function hang(n){ if(tex[n]) return true; if(!gl) return false; const im=pics[n]; if(!im) return false; const t=gl.createTexture(); t.texel=im.texel; gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D,t); gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im); for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D,k,v); im.close(); delete pics[n]; tex[n]=t; dirty=true;
  for(const o in tex) if(o!==n&&abs(EDGE.indexOf(o)-EDGE.indexOf(n))>1){ gl.deleteTexture(tex[o]); delete tex[o] } return true }
function basis(){ const f=[sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)], r=[cos(yaw),-sin(yaw),0], u=[-sin(yaw)*sin(pitch),-cos(yaw)*sin(pitch),cos(pitch)]; return {f,r,u} }
function lens(){ const t=tan(T.fov*PI/360), a=W/H; return a>16/9?{x:t*16/9*zoom,y:t*16/9/a*zoom}:{x:t*a*zoom,y:t*zoom} } // same crop as the walking video, so they line up
let shown='', lit=false;
function draw(){ const {f,r,u}=basis(), k=lens(), t=gl&&tex[at]; if(!t) return cards(f,r,u,k); shown=at; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D,t); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D,t);
  gl.uniform3fv(U.f,f); gl.uniform3fv(U.r,r); gl.uniform3fv(U.u,u); gl.uniform2f(U.k,k.x,k.y); gl.uniform1f(U.m,1); gl.uniform1f(U.e,t.texel); gl.drawArrays(gl.TRIANGLES,0,3); if(!lit){ lit=true; $('still').classList.add('off') } cards(f,r,u,k) }
function fit(){ W=stage.clientWidth; H=stage.clientHeight; if(!gl) return; const d=min(devicePixelRatio||1,2); cv.width=W*d; cv.height=H*d; gl.viewport(0,0,cv.width,cv.height); dirty=true }

// ---- floating cards
const boxOf=n=>n==='leaf'?[-1.76,-.46,1.1,.06,.44,1]:T.items[n], view=(p,f,r,u,k)=>{ const e=T.stops[at].at, d=p.map((v,i)=>v-e[i]), z=d[0]*f[0]+d[1]*f[1]+d[2]*f[2]; if(z<.05) return null; return [W/2*(1+(d[0]*r[0]+d[1]*r[1]+d[2]*r[2])/z/k.x),H/2*(1-(d[0]*u[0]+d[1]*u[1]+d[2]*u[2])/z/k.y)] };
let deck=[];
function deal(){ const G=(GUIDE[at]||[]).map(([b,w,to])=>({b,w,to})), I=(SHOW[at]||[]).map(n=>({b:closest(n),w:ITEMS[n][0],item:n})); deck=[...G,...I];
  $('cards').replaceChildren(...deck.map(c=>{ const e=document.createElement('button'), s=document.createElement('span'); s.textContent=c.w; e.append(s,document.createElement('i')); if(c.to) e.className='go'; e.onclick=()=>c.to?walk(c.to):open(c.item); e.onfocus=()=>{ if(e.matches(':focus-visible')) face(c.b) }; e.setAttribute('aria-label',c.w); c.e=e; return e })); for(const c of deck){ c.w2=c.e.offsetWidth; c.h2=c.e.offsetHeight } dirty=true }
function cards(f,r,u,k){ const off=busy||!started||pos<.2||(!tex[at]&&front<0); if(!tex[at]) dirty=true; $('cards').style.visibility=off?'hidden':''; if(off) return; const used=[];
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
  tip({sandwich:'Cakes, pies and pastries inside',table:'Two chairs in the shade',neon:'Open Tuesday to Saturday',window:'Scroll to walk in',print:'The secret ingredient is love'}[n]||'') }
let tipT; function tip(s,ms=2600){ $('tip').textContent=s; $('tip').className=''; clearTimeout(tipT); tipT=setTimeout(()=>$('tip').className='off',ms) }

// ---- moving
const turn=(a,b)=>{ let d=(b-a)%(2*PI); if(d>PI) d-=2*PI; if(d<-PI) d+=2*PI; return d }, aimAt=d=>[atan2(d[0],d[1]),asin(d[2])], ease=x=>x*x*(3-2*x);
function swing(y,p,ms){ const y0=yaw,p0=pitch,z0=zoom,dy=turn(yaw,y),t0=performance.now(); vy=vp=0; if(calm||abs(dy)+abs(p-p0)+abs(z0-1)<.004){ yaw=y; pitch=p; zoom=1; dirty=true; return Promise.resolve() } ms=min(ms,260+abs(dy)*380); return new Promise(r=>{ (function s(t){ const k=ease(min(1,max(0,(t-t0)/ms))); yaw=y0+dy*k; pitch=p0+(p-p0)*k; zoom=z0+(1-z0)*k; dirty=true; k<1?requestAnimationFrame(s):r() })(t0) }) }
function face(n){ const b=boxOf(n), e=T.stops[at].at, d=[b[0]-e[0],b[1]-e[1],b[2]-e[2]], l=hypot(...d); swing(atan2(d[0],d[1]),asin(d[2]/l),500) }
// One small video per stretch, held on the frame the scrollbar points at. A light copy comes first so you can walk at once; the full HD one takes its place when it is in.
// Newer formats carry full HD in fewer bytes: AV1 for most browsers, HEVC for iPhones, and plain H.264 for the rest or if a film won't play.
const plays=c=>{ try{ return document.createElement('video').canPlayType(`video/mp4; codecs="${c}"`)==='probably' }catch(e){ return false } };
let kind=plays('av01.0.08M.08')?'a':plays('hvc1.1.6.L120.90')?'h':'';
const films={}, reel={}; // reel keeps the downloads, films the players near you
const reach=i=>i<here?here-i+.5:i-here, fetchFilm=(i,d)=>reel[d+i]??=get(`/walk/${d}${kind}/${LEGS[i]}.mp4`,()=>d==='l'?reach(i)*(entering()?.25:1):2.2+2*reach(i)).then(b=>URL.createObjectURL(b));
// Phones hold a video back until it has been played once, so play it for a blink. Never wait for the answer: some browsers don't give one.
const wake=v=>{ try{ v.play()?.then(()=>v.pause(),()=>{}) }catch(e){} };
function player(F,u,sharp){ return new Promise((res,rej)=>{ const v=document.createElement('video'); let on=false; v.muted=v.playsInline=true; for(const a of ['muted','playsinline']) v.setAttribute(a,''); v.preload='auto'; v.setAttribute('aria-hidden','true'); v.tabIndex=-1; F.all.add(v); $('films').append(v);
  const use=()=>{ if(F.gone) return; if(F.sharp&&!sharp) return quit(F,v); const old=F.v; v.onseeked=()=>{ if(F.v===v) F.at=v.currentTime }; F.v=v; F.at=v.currentTime; F.set=-1; F.ready=true; F.sharp=sharp; v.style.opacity=front===F.i?1:0; if(old) quit(F,old); res() };
  const up=()=>{ if(on||F.gone||v.readyState<2) return; on=true; if(F.ready&&front===F.i){ v.onseeked=use; v.currentTime=F.set>.01?F.set:.02 } else use() };
  for(const e of ['loadeddata','canplay','canplaythrough','playing','timeupdate']) v.addEventListener(e,up); v.onpause=()=>{ if(F.v===v) F.set=-1 }; v.onerror=()=>{ quit(F,v); rej(new Error('film')) }; v.src=u; v.load(); wake(v) }) }
function quit(F,v){ F.all.delete(v); v.onerror=v.onseeked=v.onpause=null; v.pause(); v.remove(); v.removeAttribute('src'); v.load() }
function film(i){ if(!LEGS[i]) return null; if(films[i]) return films[i]; const F=films[i]={i,v:null,all:new Set(),ready:false,sharp:false,at:-1,set:-1};
  if(!reel['m'+i]?.done) fetchFilm(i,'l').then(u=>{ if(!F.gone&&!F.sharp) return player(F,u,false) }).catch(e=>{ if(e?.message==='film') plain(i) });
  const full=fetchFilm(i,'m'); full.then(u=>{ full.done=true; if(!F.gone) return player(F,u,true) }).catch(e=>{ if(e?.message==='film') plain(i) }); return F }
function plain(i){ if(!kind) return; kind=''; for(const k in reel) delete reel[k]; for(const k in films) if(!films[k].ready) drop(k); film(i) } // this browser said it could play the newer format, and couldn't
function drop(i){ const F=films[i]; if(!F) return; F.gone=true; for(const v of [...F.all]) quit(F,v); delete films[i] }
for(const e of ['pointerup','touchend','keydown']) addEventListener(e,()=>{ for(const i in films) for(const v of films[i].all) if(v.readyState<2) wake(v) },{passive:true}); // a phone saving power only plays after a touch
// the clips were filmed slowing to a halt at both ends; this evens the pace out so they join into one walk
const PACE=[]; for(let k=0,u=0;k<=200;k++){ const q=k/200, want=.72*q+.28*ease(q), e=u=>.75*u*u*u*(u*(u*6-15)+10)+.25*u*u*(3-2*u); while(u<1&&e(u)<want) u+=.0005; PACE.push(min(1,u)) }
const pace=(i,t)=>{ if(LEGS[i]==='open') return t; const x=min(1,max(0,t))*200, k=min(199,x|0); return PACE[k]+(PACE[k+1]-PACE[k])*(x-k) };
// Every other frame of a film is made up, to keep the motion smooth. Come to rest on one that was really rendered.
function hold(F,i,t){ if(!F.v) return false; const len=(F.v.duration||0)-1/48, at=min(len,max(0,pace(i,t)*len)), want=(abs(target-pos)<.012?min(len,Math.round(at*24)/24):at)+.004; if(!F.v.seeking&&abs(want-F.set)>.009){ F.set=want; F.v.currentTime=want } return F.at>=0&&abs(F.at-want)<.15 }
let front=-1; const show=i=>{ if(i===front) return; for(const k in films) if(films[k].v) films[k].v.style.opacity=+k===i?1:0; front=i; push(1); if(i>=0) $('still').classList.add('off') };
// until the film for a stretch is in, the picture in front of you comes closer as you scroll, so the page always answers
let near1=1; const push=z=>{ if(abs(z-near1)<.0005) return; near1=z; for(const e of ['still','films']) $(e).style.transform=z===1?'':`scale(${z})` };
function pictures(w,now){ const next=EDGE[w.i+(w.t>.5)]; if(at!==next&&hang(next)){ at=next; mix(); [yaw,pitch]=aimAt(T.stops[at].look) }
  if(tex[at]){ zoom=at===EDGE[w.i]?1-.55*w.t:1.25-.5*(w.t-.5); dirty=true; if(front>=0){ draw(); show(-1) } } else push(1+.4*(front<0?pos:min(abs(pos-SPAN[front][1]),abs(pos-SPAN[front+1][0]))));
  waiting||=now; if(now-waiting>1500) tip('Still loading the walk. You can keep scrolling.',900) }

// ---- the scrollbar is the path
let pos=0, target=0, last=0, moved=0, leg=-1, step0=0, glide=0;
const scrollPos=()=>min(TOTAL,max(0,-wrap.getBoundingClientRect().top/pin.clientHeight)), pin=wrap.querySelector('.walk__pin'), yOf=p=>wrap.offsetTop+p*pin.clientHeight;
function where(p){ for(let i=0;i<EDGE.length;i++){ if(p<=SPAN[i][1]||i===EDGE.length-1) return {i}; if(p<SPAN[i+1][0]) return {i,t:(p-SPAN[i][1])/(SPAN[i+1][0]-SPAN[i][1])} } }
function nearby(i){ here=i; for(let k=0;k<LEGS.length;k++) if(k>=i-2&&k<=i+2) film(k); else if(abs(k-i)>3) drop(k); for(const k of [i,i+1,i-1]) if(EDGE[k]) pano(EDGE[k]).catch(()=>{}) }
const cue=(n,t0,t1)=>{ const x=n==='open'; if(x&&t0<.06&&t1>=.06){ play('door_open',.9); play('bell_open',.8,.35) } if(x&&t0>.94&&t1<=.94) play('bell_close',.6); if(x&&t0>.12&&t1<=.12) play('door_close',.95) };
function settle(i){ at=EDGE[i]; leg=-1; busy=false; [yaw,pitch]=aimAt(T.stops[at].look); zoom=1; vy=vp=0; mix(); deal(); nearby(i); $('c').setAttribute('data-at',at); if(at==='shop'&&!hinted){ hinted=1; tip(matchMedia('(pointer:coarse)').matches?'Swipe sideways to look around. Tap anything to see it up close.':'Drag to look around. Click anything to see it up close.',4500) } }
let hinted=0, waiting=0;
function follow(now,dt){ target=scrollPos(); const gap=target-pos; if(abs(gap)>4) pos=target; else{ const q=gap*(1-exp(-dt/95)), top=dt*.0032; pos+=min(top,max(-top,q)) } if(abs(target-pos)<.0008) pos=target; if(abs(target-last)>.0005) moved=now; const dir=target-last; if(dir) heading=dir; last=target;
  const o=1-min(1,max(0,(pos-.03)/.24)); if(o!==veil){ veil=o; $('load').style.opacity=o; $('load').classList.toggle('off',o<=.02); $('tools').hidden=pos<.2; dirty=true }
  let w=where(pos); const idle=now-moved>160&&pos===target;
  if(w.t===undefined){ waiting=0; if(!idle&&front>=0&&films[front]){ hold(films[front],front,front===w.i?0:1); return } if(at!==EDGE[w.i]||leg>=0) settle(w.i); if(!tex[at]&&pics[at]) hang(at); if(!gl&&front<0&&w.i){ const F=film(w.i-1); if(hold(F,w.i-1,1)) show(w.i-1); return } if(tex[at]&&front>=0){ draw(); if(shown===at) show(-1) } else if(front>=0&&films[front]) hold(films[front],front,front===w.i?0:1); return }
  const n=LEGS[w.i], F=film(w.i); if(leg!==w.i){ leg=w.i; busy=true; hover=null; drag=null; stage.classList.remove('drag','hit'); step0=pos; legT=w.t; $('tip').className='off'; nearby(w.i); dirty=true }
  cue(n,legT,w.t); legT=w.t; if(n!=='open'&&abs(pos-step0)>.27){ step0=pos; play('step',.42) }
  if(!F.ready) pictures(w,now);
  else{ waiting=0; const side=EDGE[w.i+(w.t>.5)]; if(at!==side&&front>=0){ at=side; mix(); [yaw,pitch]=aimAt(T.stops[at].look); dirty=true }
    // turn back to face the way ahead before the film takes over
    if(front<0&&tex[at]&&at===side){ const [y,p]=aimAt(T.stops[at].look), d=turn(yaw,y); if(abs(d)+abs(p-pitch)+abs(zoom-1)>.006){ const k=1-exp(-dt/60); yaw+=d*k; pitch+=(p-pitch)*k; zoom+=(1-zoom)*k; dirty=true; hold(F,w.i,w.t); return } }
    if(hold(F,w.i,w.t)) show(w.i) }
  // stopped a few steps short of somewhere: finish them
  if(!calm&&!glide&&now-moved>420&&!touching&&pos===target){ const [a,b]=[SPAN[w.i][1],SPAN[w.i+1][0]], fwd=heading>0, left=fwd?b-pos:pos-a; if(left<(b-a)*.5) ride(fwd?b+.04:a-.03,left*1150+250) } }
let veil=-1, heading=1, legT=0, touching=false;
function ride(p,ms){ const y0=scrollY, y1=yOf(max(0,p)), t0=performance.now(), id=++glide; ms=max(250,ms); (function f(t){ if(glide!==id) return; const k=min(1,max(0,(t-t0)/ms)); scrollTo({top:y0+(y1-y0)*(k<.5?2*k*k:1-2*(1-k)**2),behavior:'instant'}); if(k<1) requestAnimationFrame(f); else glide=0 })(t0) }
const halt=()=>{ glide=0 }; for(const e of ['wheel','touchstart','pointerdown','halt']) addEventListener(e,halt,{passive:true}); addEventListener('keydown',e=>{ if(/Arrow|Page|Home|End|Tab|^ $/.test(e.key)) halt() });
addEventListener('touchstart',()=>touching=true,{passive:true}); for(const e of ['touchend','touchcancel']) addEventListener(e,()=>{ touching=false; moved=performance.now() },{passive:true});
function walk(to){ if(to==='#design') return dispatchEvent(new CustomEvent('jump',{detail:'design'})); const i=EDGE.indexOf(to), [a,b]=SPAN[i], p=i?a+min(.05,(b-a)/2):0; ride(p,abs(p-scrollPos())*1350) }
let was=0;
function tick(now){ const dt=min(100,now-was); was=now; if(seen){ follow(now,dt); if(!drag&&(abs(vy)>1e-5||abs(vp)>1e-5)){ yaw+=vy; pitch=clampP(pitch+vp); vy*=.93; vp*=.93; dirty=true } if(dirty){ dirty=false; draw() } } requestAnimationFrame(tick) }
const clampP=p=>min(1.2,max(-1.2,p));

// ---- input
stage.addEventListener('pointerdown',e=>{ if(e.button||busy||!started||e.target.closest('button')) return; hang(at); drag={fixed:!tex[at],x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY,far:false}; vy=vp=0; stage.setPointerCapture(e.pointerId) });
stage.addEventListener('pointermove',e=>{ if(drag){ const k=lens(), a=2*k.x/W, b=2*k.y/H; if(!drag.fixed){ vy=-(e.clientX-drag.x)*a; vp=(e.clientY-drag.y)*b } yaw+=vy; pitch=clampP(pitch+vp); drag.x=e.clientX; drag.y=e.clientY; drag.t=e.timeStamp; if(hypot(e.clientX-drag.x0,e.clientY-drag.y0)>6){ drag.far=true; stage.classList.add('drag') } dirty=true }
  else if(!busy&&started&&e.pointerType==='mouse'&&!e.target.closest('button')){ const h=pick(e.clientX,e.clientY); stage.classList.toggle('hit',!!(h&&h.n)); if((h&&h.n||null)!==hover){ hover=h&&h.n||null; const w=hover&&ITEMS[base(hover)]; if(w&&!deck.some(c=>c.b===hover)) tip(w[0],1500); dirty=true } } });
stage.addEventListener('pointerup',e=>{ if(!drag) return; const d=drag; drag=null; stage.classList.remove('drag'); if(e.timeStamp-(d.t||0)>80) vy=vp=0; if(!d.far) tap(pick(e.clientX,e.clientY)) }); stage.addEventListener('pointercancel',()=>{drag=null;stage.classList.remove('drag')});
stage.addEventListener('keydown',e=>{ if(busy||!started||document.querySelector('dialog[open]')||(e.key!=='ArrowLeft'&&e.key!=='ArrowRight')) return; swing(yaw+(e.key==='ArrowLeft'?-.5:.5),pitch,350); e.preventDefault() }); // up and down scroll the page, which is the walk
// quiet when the walk is scrolled away or the tab is hidden
let seen=true; const hush=()=>{ if(!ac) return; const on=seen&&!document.hidden; on?ac.resume():ac.suspend() }; document.addEventListener('visibilitychange',hush); new IntersectionObserver(([e])=>{ seen=e.isIntersecting; if(seen) dirty=true; hush() },{threshold:.15}).observe(stage);

// ---- close-ups, menu, order
function open(n){ near0=n; const [t,d]=ITEMS[n]; $('pic').src='/walk/c/'+n+'.webp'; $('pic').alt=t+', up close'; $('name').textContent=t; $('desc').textContent=d; if(!$('near').open) $('near').showModal() }
const flip=d=>open(ORDER[(ORDER.indexOf(near0)+d+ORDER.length)%ORDER.length]);
function ask(n,mine){ for(const d of document.querySelectorAll('dialog[open]')) d.close(); const m=$('mine'); m.hidden=!mine?.picture; if(mine){ $('what').value=mine.what; if(mine.picture) m.src=mine.picture; for(const [k,v] of [['flavor',mine.flavor],['occasion',mine.occasion]]){ const o=v&&[...$('f').elements[k].options].find(o=>o.text.toLowerCase()===v.toLowerCase()); if(o) o.selected=true } } else if(n) $('what').value=ITEMS[n][0]; fresh(); $('order').showModal() }
addEventListener('order',e=>ask(null,e.detail)); // from the cake studio
// every "Order" link on this page opens the order form here
document.addEventListener('click',e=>{ const a=e.target.closest(`a[href="${stage.dataset.order}"]`); if(!a||e.ctrlKey||e.metaKey||e.shiftKey) return; e.preventDefault(); a.closest('details')?.removeAttribute('open'); ask() });
for(const b of document.querySelectorAll('[data-item]')) b.addEventListener('click',()=>open(b.dataset.item));
$('prev').onclick=()=>flip(-1); $('next').onclick=()=>flip(1); $('shut').onclick=()=>$('near').close(); $('want').onclick=()=>ask(near0);
$('near').addEventListener('keydown',e=>{ if(e.key==='ArrowLeft') flip(-1); if(e.key==='ArrowRight') flip(1) });
for(const d of document.querySelectorAll('dialog')) d.addEventListener('click',e=>{ if(e.target===d&&(e.clientX||e.clientY)){ const b=d.getBoundingClientRect(); if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom) d.close() } });
for(const b of document.querySelectorAll('[data-close]')) b.onclick=()=>b.closest('dialog').close();
const noise=on=>{ muted=!on; if(on&&!ac) sound(); $('mute').textContent=on?'Sound on':'Sound off'; $('mute').setAttribute('aria-pressed',on); if(master) master.gain.setTargetAtTime(on?1:0,ac.currentTime,.03) };
$('mute').onclick=()=>noise(muted);
$('go').onclick=()=>{ noise(true); walk('shop') };

async function begin(){ if(gl) setup(); here=min(LEGS.length-1,where(scrollPos()).i); film(here); film(here+1); // the first steps before anything else
  // while the way in plays: light copies of the whole walk, then the first stretch in full HD. The numbers are megabytes
  if(entering()){ const want=LEGS.map((n,i)=>[fetchFilm(i,'l'),[.41,.17,.36,.25,.26,.28,.27][i]]); want.push([fetchFilm(0,'m'),2.4]); const all=want.reduce((s,w)=>s+w[1],0); let got=0, near2=0; want.forEach(([p,w],i)=>p.catch(()=>{}).then(()=>{ got+=w; if(i<3) near2++; dispatchEvent(new CustomEvent('loading',{detail:{share:got/all,enough:near2===3}})) })) }
  T=JSON.parse(await (await get('/walk/tour.json',()=>-1)).text()); addEventListener('resize',()=>{ fit(); draw() }); pos=target=last=scrollPos(); at=EDGE[where(pos).i]; started=true; wrap.dataset.walking=''; if(!navigator.connection?.saveData) LEGS.forEach((n,i)=>fetchFilm(i,'m').catch(()=>{})); if(!calm) push(1+.4*pos); fit(); settle(EDGE.indexOf(at)); draw(); requestAnimationFrame(tick); $('go').disabled=false; $('go').textContent='Come in' }
begin().catch(()=>{ $('go').textContent='The walk could not load here'; wrap.classList.add('walk--still') });
