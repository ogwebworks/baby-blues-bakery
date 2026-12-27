// The opening plays by itself: storefront, in through the door, up to the case, cakes, and round again. Every moving part is one long animation with the same clock,
// so the browser can run them away from the page's own work, and "go to the cakes" is only a matter of setting the time. The big button lifts it all like an awning, and the tour is underneath.
import { live } from './eye.js';
import { all, go, wake } from './tour.js';
import { BACK, CAKE, CAKES, DOOR, FRONT, INSIDE, LOOP, REEL, SCENES } from '../data/hero.js';
const $=i=>document.getElementById(i), root=document.documentElement, hero=$('hero'), shop=$('shop'), stage=hero.querySelector('.hero__stage'), btn=$('hero-go'), hold=$('hero-hold'), ticks=[...hero.querySelectorAll('[data-scene]')], part={}, {min,max,abs,pow,exp}=Math;
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches, coarse=matchMedia('(pointer:coarse)').matches, sleep=ms=>new Promise(r=>setTimeout(r,ms)), frame=()=>new Promise(r=>requestAnimationFrame(r));
for(const e of hero.querySelectorAll('[data-part]')) (part[e.dataset.part]??=[]).push(e);
const OUT='cubic-bezier(.16,1,.3,1)', RISE='cubic-bezier(.3,.86,.24,1)', POP='cubic-bezier(.2,1.18,.34,1)', IN0=DOOR+.25, IN1=INSIDE+1.25;
let anims=[], held=calm, away=false, opened=false, gone=false, start=0;

// ---- the clock
const now=()=>((anims[0]?.currentTime??start)/1000)%LOOP, running=()=>!held&&!away&&opened&&!gone;
function track(el,keys){ const K=keys.map(([t,k,easing='linear'])=>({offset:min(1,t/LOOP),easing,...k})); if(K[0].offset>0) K.unshift({...K[0],offset:0,easing:'linear'}); if(K.at(-1).offset<1) K.push({...K.at(-1),offset:1}); return el.animate(K,{duration:LOOP*1000,iterations:Infinity,fill:'both'}) }
/** Sets every part to the same moment, still or moving */
function seek(t){ const at=t*1000, base=document.timeline.currentTime; for(const a of anims){ if(running()&&base!==null){ a.play(); a.startTime=base-at } else { a.pause(); a.currentTime=at } } start=at; run() }

// ---- what moves where. Everything is worked out from the size of the picture, and again when that changes
function build(){ const at=now(), W=hero.clientWidth, H=hero.clientHeight, S=part.shop[0], L=S.offsetLeft, T=S.offsetTop, pw=S.offsetWidth, ph=S.offsetHeight, [dx,dy,dw,dh]=FRONT.door; if(!W||!pw) return; for(const a of anims) a.cancel(); anims=[];
  const D=[L+(dx+dw/2)*pw,T+(dy+dh/2)*ph], C=[W/2,H/2], hw=dw*pw, hh=dh*ph, roof=T+FRONT.roof*ph, S0=1.03, S1=max(W/hw,H/hh)*1.05>9?9:max(W/hw,H/hh)*1.05, s0=max(hh*1.1/H,hw*1.1/W), add=(n,keys,i=0)=>part[n]?.[i]&&anims.push(track(part[n][i],keys));
  const place=(P,k)=>`translate(${(P[0]-L-k*(D[0]-L)).toFixed(2)}px,${(P[1]-T-k*(D[1]-T)).toFixed(2)}px) scale(${k.toFixed(4)})`, room=(P,k)=>`translate(${(P[0]-k*W/2).toFixed(2)}px,${(P[1]-k*H/2).toFixed(2)}px) scale(${k.toFixed(4)})`;
  // through the door: the storefront grows by the same factor each moment, and the room behind it with it until it fills the screen
  const shopK=[[0,{transform:place(D,1)},'ease-in-out'],[IN0,{transform:place(D,S0)}]], roomK=[[0,{transform:room(D,s0)}],[IN0,{transform:room(D,s0)}]], skyK=[[0,{transform:'translateY(0px) scale(1)'},'ease-in-out'],[IN0,{transform:`translateY(${((roof-D[1])*(S0-1)).toFixed(2)}px) scale(${S0})`}]], N=26, full=Math.log(1/s0*S0/S0)/Math.log(S1/S0);
  for(let j=1;j<=N;j++){ const u=j/N, e=u*u*(3-2*u), k=S0*pow(S1/S0,e), m=min(1,e/max(.2,full*.94)), q=m*m*(3-2*m), P=[D[0]+(C[0]-D[0])*q,D[1]+(C[1]-D[1])*q], t=IN0+(IN1-IN0)*u; shopK.push([t,{transform:place(P,k)}]); roomK.push([t,{transform:room(P,min(1,s0*k/S0))}]); skyK.push([t,{transform:`translateY(${(P[1]+(roof-D[1])*k-roof).toFixed(2)}px) scale(${pow(k,.4).toFixed(4)})`}]) }
  add('shop',[...shopK,[IN1+.2,{transform:place(D,1)}]]); add('sky',[...skyK,[IN1+.2,{transform:'translateY(0px) scale(1)'}]]);
  const swing=a=>`perspective(${(pw*.32).toFixed(0)}px) rotateY(${a}deg)`; add('door',[[0,{transform:swing(0)}],[DOOR-.1,{transform:swing(0)},'cubic-bezier(.5,.05,.3,1)'],[DOOR+.95,{transform:swing(80)}],[IN1+.15,{transform:swing(80)}],[IN1+.2,{transform:swing(0)}]]);
  add('out',[[0,{transform:'translateY(0)',opacity:1}],[IN1-.32,{transform:'translateY(0)',opacity:1}],[IN1,{transform:'translateY(0)',opacity:0}],[IN1+.1,{transform:'translateY(108%)',opacity:0}],[IN1+.3,{transform:'translateY(108%)',opacity:1}],[BACK,{transform:'translateY(108%)',opacity:1},RISE],[BACK+.95,{transform:'translateY(0)',opacity:1}]]);
  add('in',[...roomK,[CAKE[0],{transform:room(C,1)},RISE],[CAKE[0]+.9,{transform:room([C[0],C[1]-H*.14],1)}],[CAKE[0]+1.2,{transform:room(D,s0)}]]);
  part.love?.forEach((_,j)=>add('love',[[0,{transform:'translateY(120%) rotate(6deg)'}],[5.75+j*.09,{transform:'translateY(120%) rotate(6deg)'},OUT],[6.55+j*.09,{transform:'translateY(0) rotate(0)'}],[CAKE[0]+1,{transform:'translateY(0) rotate(0)'}],[CAKE[0]+1.2,{transform:'translateY(120%) rotate(6deg)'}]],j));
  CAKES.forEach((_,j)=>{ const c=CAKE[j], next=CAKE[j+1]??BACK, off={transform:'translateY(110%)'};
    add('treat'+j,[[0,off],[c,off,RISE],[c+.9,{transform:'translateY(0)'}],[next,{transform:'translateY(0)'},RISE],[next+.92,{transform:'translateY(-14%)'}],[min(LOOP,next+.98),off]]);
    add('a'+j,[[0,{transform:'translateX(-115%)'}],[c+.18,{transform:'translateX(-115%)'},OUT],[c+1.15,{transform:'translateX(0)'}],[next+.9,{transform:'translateX(1.6%)'}],[min(LOOP,next+1),{transform:'translateX(-115%)'}]]);
    add('b'+j,[[0,{transform:'translateX(115%)'}],[c+.26,{transform:'translateX(115%)'},OUT],[c+1.25,{transform:'translateX(0)'}],[next+.9,{transform:'translateX(-1.6%)'}],[min(LOOP,next+1),{transform:'translateX(115%)'}]]);
    add('cake'+j,[[0,{transform:'translateY(58%) rotate(-13deg) scale(.66)'}],[c+.12,{transform:'translateY(58%) rotate(-13deg) scale(.66)'},POP],[c+1.15,{transform:'translateY(0) rotate(0) scale(1)'}],[next+.9,{transform:'translateY(-1%) rotate(0) scale(1.035)'}],[min(LOOP,next+1),{transform:'translateY(58%) rotate(-13deg) scale(.66)'}]]) });
  const bar=k=>({transform:`scaleX(${k})`}), head=.5/(INSIDE+.5); add('bar0',[[0,bar(head)],[INSIDE,bar(1)],[INSIDE+.05,bar(0)],[BACK+.5,bar(0)],[LOOP,bar(head)]]); add('bar1',[[0,bar(0)],[INSIDE,bar(0)],[CAKE[0]+.35,bar(1)],[CAKE[0]+.4,bar(0)]]); add('bar2',[[0,bar(0)],[CAKE[0]+.35,bar(0)],[BACK+.45,bar(1)],[BACK+.5,bar(0)]]);
  seek(at) }

// ---- which of the three is on, for the colours and the buttons under the pictures. A new one comes up from below, so it is behind the buttons well before it is behind the menu
const sceneAt=(t,late)=>t<INSIDE+.2?0:t<CAKE[0]+late?1:t<BACK+late?2:0; let scene=-1, high=-1;
function show(t){ const k=sceneAt(t,.13), h=sceneAt(t,.52); if(k!==scene){ scene=k; hero.dataset.on=['outside','inside','cakes'][k]; ticks.forEach((b,j)=>b.setAttribute('aria-pressed',j===k)) } if(h!==high){ high=h; shop.dataset.tone=h===1?'photo':'clear'; dispatchEvent(new Event('tone')) } }

// ---- the films: the way in, and the cakes turning. Without them the pictures underneath do the job
const film=hero.querySelector('.hero__in video'), reel=document.createElement('video'), portrait=()=>hero.clientWidth<=hero.clientHeight; reel.muted=reel.playsInline=true; reel.preload='none'; for(const a of ['muted','playsinline']) reel.setAttribute(a,''); reel.className='hero__reel'; reel.style.cssText='position:absolute;left:0;top:0;width:2px;height:2px;opacity:.01;pointer-events:none'; reel.tabIndex=-1; reel.setAttribute('aria-hidden','true');
const seeked=(v,t)=>new Promise(r=>{ v.addEventListener('seeked',r,{once:true}); setTimeout(r,1500); v.currentTime=t }), urls=[];
async function load(v,src){ try{ const r=await fetch(src); if(!r.ok) return false; const u=URL.createObjectURL(await r.blob()); urls.push(u); return await new Promise(ok=>{ v.addEventListener('canplaythrough',()=>ok(true),{once:true}); v.addEventListener('error',()=>ok(false),{once:true}); v.preload='auto'; v.src=u; v.load(); setTimeout(()=>ok(v.readyState>2),12000) }) }catch(e){ return false } }
async function films(){ hero.append(reel); await load(film,portrait()?'/hero/way-s.mp4':'/hero/way.mp4'); if(gone) return; await load(reel,coarse?'/hero/cakes-s.mp4':'/hero/cakes.mp4')&&await prime() }
/** Every cake stands ready on its first picture before it comes into view */
let priming=false; async function prime(){ if(priming||gone) return; priming=true; reel.pause(); for(let k=0;k<CAKES.length&&!gone;k++){ await seeked(reel,k*REEL+.01); draw() } await seeked(reel,0); priming=false }
/** Keeps a film in step with the clock: v plays from second a to b of the loop. Small differences are made up by speed, only a big one by a jump, and never twice in a row */
function step(v,t,a,b){ if(v.readyState<1) return false; if(v===reel&&priming) return t>=a&&t<=b; if(t<a||t>b){ if(!v.paused) v.pause(); if(v.currentTime>.05&&!v.seeking) v===reel?prime():v.currentTime=0; return false } const w=min(t-a,v.duration-.03), off=w-v.currentTime, at=performance.now(), may=!v.seeking&&at-(v.jumped||0)>(running()?1500:120), hop=x=>{ v.jumped=at; v.currentTime=x };
  if(running()&&w<v.duration-.05){ if(v.paused) v.play().catch(()=>{}); if(abs(off)>.6){ if(may) hop(w+.12) } else v.playbackRate=1+max(-.2,min(.25,off*.7)) } else { if(!v.paused) v.pause(); if(abs(off)>.05&&may) hop(w) } return v.readyState>1 }
// the cakes come as one ordinary film with their outline underneath; here the two are put together
let gl=null, sheet; const plates=[...hero.querySelectorAll('.treat__cake')].map(e=>({e,cv:e.querySelector('canvas'),cx:null}));
function glass(){ sheet=document.createElement('canvas'); sheet.width=sheet.height=coarse?720:1080; gl=sheet.getContext('webgl',{alpha:true,premultipliedAlpha:true,antialias:false}); if(!gl) return gl=false; const sh=(k,s)=>{ const o=gl.createShader(k); gl.shaderSource(o,s); gl.compileShader(o); return o }, p=gl.createProgram();
  gl.attachShader(p,sh(gl.VERTEX_SHADER,'attribute vec2 a;varying vec2 v;void main(){v=a*.5+.5;gl_Position=vec4(a,0.,1.);}')); gl.attachShader(p,sh(gl.FRAGMENT_SHADER,'precision mediump float;varying vec2 v;uniform sampler2D s;void main(){float y=(1.-v.y)*.5;vec3 c=texture2D(s,vec2(v.x,min(y,.4990))).rgb;float a=smoothstep(.04,.96,texture2D(s,vec2(v.x,max(y+.5,.5010))).g);gl_FragColor=vec4(min(c,vec3(1.))*a,a);}')); gl.linkProgram(p); gl.useProgram(p);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW); const a=gl.getAttribLocation(p,'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0); gl.bindTexture(gl.TEXTURE_2D,gl.createTexture()); for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D,k,v); sheet.addEventListener('webglcontextlost',()=>{ gl=false; for(const q of plates) q.e.classList.remove('live') }) }
let shown=-1; function draw(){ const t=reel.currentTime; if(t===shown||reel.seeking) return; const k=min(CAKES.length-1,Math.floor((t+.004)/REEL)), P=plates[k]; if(gl===null) glass(); if(!gl) return; shown=t; try{ gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,reel) }catch(e){ return } gl.drawArrays(gl.TRIANGLES,0,3); if(!P.cx){ P.cv.width=P.cv.height=sheet.width; P.cx=P.cv.getContext('2d') } P.cx.clearRect(0,0,sheet.width,sheet.width); P.cx.drawImage(sheet,0,0); P.e.classList.add('live') }

// ---- once a frame, only while there is something to do
let going=false; function run(){ if(!going&&!gone){ going=true; requestAnimationFrame(tick) } }
function tick(){ going=false; if(gone) return; const t=now(); show(t); if(!calm){ film.classList.toggle('on',step(film,t,IN0-.1,CAKE[0]+1.1)&&(film.currentTime>0||film.classList.contains('on'))); if(step(reel,t,CAKE[0],BACK+1)&&!priming) draw() } lean(); if(running()||leaning||film.seeking||reel.seeking) run() }

// ---- the layers shift a little against each other as the pointer moves
let px=0, py=0, tx=0, ty=0, leaning=false; const layers=[['.hero__name',11,7],['.hero__clouds',5,3],['.hero__shop',-9,-3],['.treat__cake > div',-15,-8],['.treat__a',12,6],['.treat__b',12,6]].flatMap(([s,x,y])=>[...hero.querySelectorAll(s)].map(e=>({e,x,y})));
function lean(){ leaning=abs(tx-px)+abs(ty-py)>.002; if(!leaning) return; px+=(tx-px)*.07; py+=(ty-py)*.07; for(const l of layers) l.e.style.translate=`${(px*l.x).toFixed(2)}px ${(py*l.y).toFixed(2)}px` }
if(!calm&&matchMedia('(hover:hover)').matches) hero.addEventListener('pointermove',e=>{ if(e.pointerType!=='mouse') return; tx=e.clientX/innerWidth*2-1; ty=e.clientY/innerHeight*2-1; run() });

// ---- the buttons under the pictures
ticks.forEach((b,k)=>b.addEventListener('click',()=>{ const to=()=>{ const t=SCENES[k][held?2:1]; seek(t); show(t) }; !calm&&document.startViewTransition&&k!==scene?document.startViewTransition(async()=>{ to(); await sleep(60) }):to() }));
const settle=()=>seek(now()); hold.addEventListener('click',()=>{ held=!held; hold.toggleAttribute('data-held',held); hold.setAttribute('aria-label',held?'Play the pictures':'Pause the pictures'); settle() });
new IntersectionObserver(([e])=>{ const a=!e.isIntersecting; if(a!==away&&!gone){ away=a; settle() } }).observe(hero);
let W0=0, H0=0; new ResizeObserver(()=>{ if(gone||hero.clientWidth===W0&&hero.clientHeight===H0) return; W0=hero.clientWidth; H0=hero.clientHeight; build() }).observe(hero);

// ---- into the tour
async function leave(quiet){ if(leave.on||gone) return; leave.on=true; btn.setAttribute('aria-busy','true'); skip(); const under=new Promise(r=>shop.addEventListener('underway',r,{once:true})); go(quiet); await Promise.race([under,sleep(14000)]); if(!root.classList.contains('intro')) lift() }
function lift(){ hero.style.setProperty('--hem',scene===2?getComputedStyle(plates[max(0,CAKE.findLastIndex(c=>now()>=c))].e.parentElement).getPropertyValue('--field'):'#141a3c'); hero.inert=true; const end=()=>{ gone=true; for(const a of anims) a.cancel(); for(const v of [film,reel]){ v.pause(); v.removeAttribute('src'); v.load() } urls.forEach(u=>URL.revokeObjectURL(u)); hero.hidden=true; delete shop.dataset.front; shop.tabIndex=-1; if(document.activeElement===document.body) shop.focus({preventScroll:true}); try{ sessionStorage.setItem('been-in','1') }catch(e){} };
  setTimeout(()=>{ shop.dataset.tone='photo'; dispatchEvent(new Event('tone')) },calm?0:480); hero.animate(calm?{opacity:[1,0]}:{transform:['translateY(0)','translateY(calc(-100% - 40px))']},{duration:calm?200:950,easing:'cubic-bezier(.66,0,.2,1)',fill:'forwards'}).finished.then(end,end) }
btn.addEventListener('click',()=>leave());
document.addEventListener('click',e=>{ if(!gone&&e.target.closest?.('a[href$="#shop"]')) leave() }); // "Tour the shop" in the menu

// ---- the opening: the name fills with icing while the storefront arrives, the eye wakes, and the shop comes up from below
let skip=()=>{}; const front=hero.querySelector('.hero__front'), doorway=hero.querySelector('.hero__door'), here=Promise.race([Promise.all([front,doorway].map(i=>i.decode().catch(()=>{}))),sleep(6000)]);
async function open(){ const names=[...hero.querySelectorAll('.hero__name svg.hero__baby, .hero__name svg.hero__blues')], name=hero.querySelector('.hero__name'), rise=hero.querySelector('.hero__rise'), foot=hero.querySelector('.hero__foot'), head=document.querySelector('[data-header]'), shade=hero.querySelector('.hero__shade'), clouds=hero.querySelector('.hero__clouds'), sky=hero.querySelector('.hero__sky');
  root.dataset.entering=''; hero.classList.add('hero--opening'); scrollTo(0,0); let up, wide=()=>{ const b=name.getBoundingClientRect(); return hero.clientHeight*.47-(b.top+b.height/2) }, dy=max(0,wide()), stop=false, hurry=false; const wait=[rise.animate({transform:'translateY(100%)'},{duration:1,fill:'forwards'}),name.animate({transform:`translateY(${dy}px)`},{duration:1,fill:'forwards'}),shade.animate({opacity:0},{duration:1,fill:'forwards'}),clouds.animate({opacity:0},{duration:1,fill:'forwards'}),head.animate({transform:'translateY(-110%)'},{duration:1,fill:'forwards'})];
  foot.animate({opacity:[0,1],transform:['translateY(46px)','none']},{duration:700,delay:650,easing:OUT,fill:'backwards'}); foot.style.setProperty('color','var(--ink)');
  let loaded=false, level=0, last=performance.now(); const born=last; here.then(()=>loaded=true); skip=()=>{ hurry=true };
  await new Promise(done=>{ (function f(t){ const dt=min(50,max(0,t-last))/1000, age=t-born; last=t; const goal=loaded&&age>450?1.02:.82*(1-exp(-age/700)); level+=(goal-level)*(1-exp(-dt*(goal>1?8:6))); for(const n of names) n.style.setProperty('--full',level.toFixed(4)); if(hurry||level>.985&&age>1000) done(); else requestAnimationFrame(f) })(last) });
  for(const n of names) n.style.setProperty('--full','1.1'); wake1(); await sleep(hurry?0:330); root.classList.remove('intro'); history.scrollRestoration='auto'; foot.style.removeProperty('color'); const o={duration:1250,easing:OUT};
  rise.animate({transform:['translateY(100%)','translateY(0)']},o); name.animate({transform:[`translateY(${dy}px)`,'translateY(0)']},{...o,duration:1050}); shade.animate({opacity:[0,1]},{duration:700,delay:300,fill:'backwards'}); clouds.animate({opacity:[0,1]},{duration:900}); head.animate({transform:['translateY(-110%)','none']},{duration:700,easing:OUT}); for(const a of wait) a.cancel(); setTimeout(()=>hero.classList.remove('hero--opening'),1300); await sleep(hurry?0:900) }
let wake1; const awake=new Promise(r=>wake1=r), eye=hero.querySelector('[data-eye]');

// ---- begin
(async()=>{ const first=root.classList.contains('intro'); shop.dataset.front=''; for(const n of hero.querySelectorAll('.hero__baby, .hero__blues')) if(!first) n.style.setProperty('--full','1.1'); if(!calm) live(eye,awake); build(); show(0);
  if(location.hash==='#shop'){ wake1(); return leave(true) }
  if(first) await open(); else { wake1(); await here } opened=true; if(!gone) seek(first?.35:0); try{ sessionStorage.setItem('been-in','1') }catch(e){} if(leave.on){ if(!('front' in shop.dataset)) return; if('moving' in shop.dataset) lift(); }
  // what you will want next, a little at a time: first the films of the opening, then the tour. A phone keeps most of that for when you press the button
  if(navigator.connection?.saveData) return; if(!calm) await films(); if(gone||leave.on) return; await sleep(400); await wake(); dispatchEvent(new Event('near')); if(!coarse){ await sleep(300); all() } })();
