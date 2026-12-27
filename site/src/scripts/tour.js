// The guided tour of the shop. Arrows in the picture show where to click. One that leads somewhere plays the walk there as an ordinary film,
// so the graphics card does the work. Between walks you stand in a 360 picture, wrapped around you as the six sides of a cube: hold and drag to look around.
import { fresh } from './order.js';
import { jump } from './page.js';
import { pour } from './pour.js';
import { ITEMS, MENU } from '../data/menu.js';
import { SHORT, TOUR } from '../data/tour.js';
const $=i=>document.getElementById(i), {atan2,asin,sin,cos,tan,exp,PI,min,max,abs,hypot,round,sign}=Math, calm=matchMedia('(prefers-reduced-motion:reduce)').matches, coarse=matchMedia('(pointer:coarse)').matches;
const root=$('shop'), view=$('tour-view'), stage=$('tour-stage'), cv=$('tour-c'), films=$('tour-films'), signs=$('tour-marks'), hero=$('tour-hero'), here=$('tour-here'), cue=$('tour-cue'), dial=$('tour-dial'), out=$('tour-out'), tip=$('tour-tip'), LAST=TOUR.length-1, OUT=['street'], sleep=ms=>new Promise(r=>setTimeout(r,ms));
let T, i=0, trip=null, goal=0, muted=true, seen=true, W=1, H=1;

// ---- sound
let ac, master; const bufs={}, loops={};
async function sound(){ ac=new (window.AudioContext||window.webkitAudioContext)(); ac.resume(); master=ac.createGain(); master.gain.value=muted?0:1; master.connect(ac.destination);
  await Promise.all(['bell_open','bell_close','door_open','door_close','street','shop','step'].map(async n=>{ try{ bufs[n]=await ac.decodeAudioData(await (await fetch('/walk/s/'+n+'.mp3')).arrayBuffer()) }catch(e){} }));
  for(const n of ['street','shop']) if(bufs[n]){ const s=ac.createBufferSource(), v=ac.createGain(), lp=ac.createBiquadFilter(); lp.type='lowpass'; s.buffer=bufs[n]; s.loop=true; s.loopStart=.06; s.loopEnd=s.buffer.duration-.08; v.gain.value=0; s.connect(lp).connect(v).connect(master); s.start(); loops[n]={v,lp} } mix(place()) }
function play(n,vol=1,delay=0){ if(!ac||!bufs[n]) return; const s=ac.createBufferSource(), v=ac.createGain(); s.buffer=bufs[n]; v.gain.value=vol; s.connect(v).connect(master); s.start(ac.currentTime+delay) }
let inside=null; function mix(at){ inside=!OUT.includes(at); if(!loops.street||!loops.shop) return; const t=ac.currentTime; loops.street.v.gain.setTargetAtTime(inside?.16:1,t,.4); loops.street.lp.frequency.setTargetAtTime(inside?650:18000,t,.4); loops.shop.v.gain.setTargetAtTime(inside?1:0,t,.4) }
function noise(on){ muted=!on; if(on&&!ac) sound(); const b=$('tour-sound'); b.hidden=false; b.lastElementChild.textContent=on?'Sound is on':'Sound is off'; b.setAttribute('aria-pressed',on); if(master) master.gain.setTargetAtTime(on?1:0,ac.currentTime,.03) }
$('tour-sound').onclick=()=>noise(muted);
const hush=()=>{ if(ac) seen&&!document.hidden?ac.resume():ac.suspend(); if(trip?.v?.paused&&!document.hidden&&!trip.v.ended) trip.v.play().catch(()=>{}) };
document.addEventListener('visibilitychange',hush);

// ---- downloads: one big file at a time, what you will want next first; small ones alongside
const jobs=[]; let big=0, small=0, spared=false, lean=true;
function get(url,rank,light){ return new Promise((res,rej)=>{ jobs.push({url,rank,light,res,rej,k:0}); pump() }) }
function pump(){ jobs.sort((a,b)=>a.rank()-b.rank()); for(let k=0;k<jobs.length;k++){ const j=jobs[k]; if(j.light?small>1:big>0) continue; jobs.splice(k--,1); j.light?small++:big++; let slow=false; const tm=setTimeout(()=>{ if(!j.light){ slow=true; big--; pump() } },12000); // one that hangs stops holding up the rest
    load(j).then(j.res,()=>{ if(++j.k<3) setTimeout(()=>{ jobs.push(j); pump() },600*j.k); else j.rej(new Error(j.url)) }).finally(()=>{ clearTimeout(tm); if(j.light) small--; else if(!slow) big--; pump(); if(!big&&!small&&!jobs.length&&!spared&&!lean&&!coarse){ spared=true; dispatchEvent(new Event('spare')) } }) } }
async function load(j){ const one=async u=>{ const r=await fetch(u); if(!r.ok) throw 0; return r.blob() }; return Array.isArray(j.url)?Promise.all(j.url.map(one)):one(j.url) }

// ---- films. t: H.264, which every graphics card decodes. ta: AV1, half the size, only where the card decodes that too. tl: small copies, so nobody waits on a slow line. tp, tpl: the same two cut to the shape of a phone held upright, a third of the size
let full='t', light='tl', rough=false; const upright=matchMedia('(max-aspect-ratio:3/5)'); const reel={}, stand=new Map();
async function choose(){ const can=(c,bitrate)=>navigator.mediaCapabilities?.decodingInfo({type:'file',video:{contentType:`video/mp4; codecs="${c}"`,width:1920,height:1080,bitrate,framerate:60}}).catch(()=>null), v=document.createElement('video'), h=v.canPlayType('video/mp4; codecs="avc1.64002A"'), a=await Promise.race([can('av01.0.09M.08',9e6),sleep(400)]); if(a?.supported&&a.smooth&&a.powerEfficient||!h&&a?.supported) full='ta'; if(!h) light=full; else if(coarse){ const wide=[full,light], turn=()=>[full,light]=upright.matches?['tp','tpl']:wide; turn(); upright.addEventListener('change',()=>{ turn(); prepare() }) } }
const film=k=>TOUR[k]?.film, way=(from,d)=>d>0?film(from+1):film(from)&&film(from)+'-back';
const far=n=>{ const b=n.endsWith('-back'), k=TOUR.findIndex(s=>s.film===n.replace('-back','')), d=b?i-k:k-1-i; return d<0?-d+1.5:d+(b?1.2:0) }; // how many steps until you could want this one
const fetchFilm=(n,kind)=>{ const key=kind+'/'+n; return reel[key]??=(()=>{ const o={url:null}; o.wait=get(`/walk/${kind}/${n}.mp4`,()=>far(n)+(kind===light&&light!==full?(far(n)<1?-9:1.5):0),kind===light&&light!==full).then(b=>o.url=URL.createObjectURL(b)); o.wait.catch(()=>{}); return o })() };
const best=n=>[rough?light:full,light,full].map(k=>reel[k+'/'+n]).find(r=>r?.url);
// a player standing on the first picture of a film, under whatever is on show
function player(n){ const r=best(n); if(!r) return null; let P=stand.get(n); if(P&&(P.r===r||P.v===top)) return P; if(P) quit(n);
  const v=document.createElement('video'); v.muted=v.playsInline=true; for(const a of ['muted','playsinline','disablepictureinpicture']) v.setAttribute(a,''); v.preload='auto'; v.tabIndex=-1; v.src=r.url; films.append(v); P={v,r,n}; stand.set(n,P); return P }
function quit(n){ const P=stand.get(n); if(!P) return; stand.delete(n); P.v.pause(); P.v.remove(); P.v.removeAttribute('src'); P.v.load() }
let top=null; function raise(v){ if(top===v) return; top?.classList.remove('top'); top=v; v.classList.add('top'); films.classList.add('on') }
const painted=v=>new Promise(r=>{ let done=false; const ok=()=>{ if(!done){ done=true; r() } }; if(v.requestVideoFrameCallback) v.requestVideoFrameCallback(ok); else v.addEventListener('timeupdate',ok,{once:true}); setTimeout(ok,900) });
function prepare(){ if(lean) return; const want=[way(i,1),way(i,-1)].filter(Boolean), n=place(); for(const f of [...stand.keys()]) if(!want.includes(f)&&stand.get(f).v!==top) quit(f);
  bring(n).then(()=>hang(n)).then(()=>{ if(!trip&&place()===n) look() },()=>{}).finally(()=>{ if(!trip&&place()===n) want.forEach(player) }); // first what you are looking at, then the films that may come next
  if(!navigator.connection?.saveData){ for(const s of TOUR) if(s.film) for(const f of [s.film,s.film+'-back']) if(far(f)<1.3) fetchFilm(f,full).wait.then(()=>{ if(!trip&&sharp[place()]&&[way(i,1),way(i,-1)].includes(f)) player(f) },()=>{}); for(const k of [i+1,i-1]) if(TOUR[k]) bring(TOUR[k].at).catch(()=>{}) } }

// ---- walking
const place=()=>TOUR[i].at, facing=n=>{ const d=T.stops[n].look; return [atan2(d[0],d[1]),asin(d[2])] };
const pace=()=>trip&&(goal-trip.to)*trip.d>0?1.7:1;
function step(d){ if(!T||i+d<0&&!trip) return; if(trip){ if(d===trip.d){ goal=min(LAST,max(0,goal+d)); if(trip.v) trip.v.playbackRate=pace() } else turnBack(); return } if(d>0&&i===LAST) return leave(); headFor(i+d) }
const under=()=>root.dispatchEvent(new Event('underway')); // you are on your way: whatever lay over the tour can go
function headFor(k){ if(!T||trip||k===i) return; goal=k; if(!i&&!ac) noise(true); walk(sign(k-i)) }
function turnBack(){ const {v,d,to}=trip; v?.pause(); const left=v&&v.duration?v.duration-v.currentTime:0; goal=to-d; i=to; walk(-d,left) } // the same way back, from where you are
async function walk(d,from=0){ const me=trip={d,to:i+d,v:null}, n=way(i,d), at=TOUR[me.to].at; root.dataset.moving=root.dataset.quiet=''; unmark(); out.hidden=true; cue.hidden=true; if(me.to===goal) bring(at).then(()=>hang(at)).catch(()=>{}); // the picture you will stand in is put up while you walk
  if(!best(n)){ const [a,b]=[fetchFilm(n,full),fetchFilm(n,light)], slow=setTimeout(()=>{ if(trip===me){ root.classList.add('waiting'); say('One moment',''); } },900); pump(); await Promise.race([Promise.any([a.wait,b.wait]).catch(()=>{}),sleep(15000)]); clearTimeout(slow); if(trip!==me) return; root.classList.remove('waiting') }
  const P=player(n); await square(); if(trip!==me) return; if(!P) return still(me);
  const v=me.v=P.v; v.playbackRate=pace(); try{ if(from||v.currentTime) v.currentTime=from; if(calm){ await ready(v); v.currentTime=max(0,v.duration-.02); await painted(v); if(trip===me){ raise(v); clear(); under(); arrive() } return } v.onended=()=>trip===me&&arrive(); await v.play(); await painted(v) }catch(e){ if(trip===me) still(me); return }
  if(trip!==me) return; raise(v); clear(); run(); under(); if(me.to!==goal) player(way(me.to,d)) }
const ready=v=>v.readyState>1?Promise.resolve():new Promise((r,x)=>{ v.addEventListener('loadeddata',r,{once:true}); v.addEventListener('error',x,{once:true}); setTimeout(x,6000) });
async function still(me){ const n=TOUR[me.to].at; try{ await Promise.race([bring(n).then(()=>hang(n)),sleep(6000)]) }catch(e){} if(trip!==me) return; if(cube(n)){ [yaw,pitch]=facing(n); shown=n; draw(); cv.classList.add('on') } under(); arrive() } // no film could be played: cut to the picture of the next place
function arrive(){ const P=trip, v=P.v; i=P.to; trip=null; const n=place(); if(!cv.classList.contains('on')){ [yaw,pitch]=facing(n); zoom=1 } mix(n); if(v&&!calm&&v.getVideoPlaybackQuality){ const q=v.getVideoPlaybackQuality(); if(q.totalVideoFrames>40&&q.droppedVideoFrames>q.totalVideoFrames*.3) rough=light!==full } // this computer can't keep up: smaller films from here on
  root.dataset.at=n; if(goal!==i&&TOUR[goal]) return walk(sign(goal-i)); delete root.dataset.moving; if('quiet' in root.dataset) caption(); out.hidden=i!==LAST; if(sharp[n]) look(); mark(); teach(); prepare() }
// sounds and words follow the film while it runs
let was=0, foot=0;
function follow(v,d){ const len=v.duration, t=d>0?v.currentTime:len-v.currentTime, M=T.films?.enter?.marks; if(M&&(d>0?trip.to===1:trip.to===0)){ const [,a,b]=M, x=(s,c)=>d>0?was<s&&t>=s&&c():was>s&&t<=s&&c(); if(d>0){ x(a+.05,()=>{ play('door_open',.9); play('bell_open',.8,.3) }); x(b,()=>mix('shop')) } else { x(b,()=>{ play('door_open',.9); play('bell_open',.7,.2) }); x(a+.2,()=>{ play('door_close',.95); mix('street') }) } if(t>a&&t<b) foot=t }
  if(abs(t-foot)>.52&&v.currentTime>.35&&len-v.currentTime>.4){ foot=t; play('step',.4) } was=t; if(len-v.currentTime<.42*v.playbackRate&&trip.to===goal&&'quiet' in root.dataset) caption(trip.to) }

// ---- words
function caption(k=i){ const s=TOUR[k]; hero.hidden=!!s.title; here.hidden=!s.title; if(s.title) say(s.title,s.line); void here.offsetWidth; delete root.dataset.quiet }
function say(t,l){ hero.hidden=true; here.hidden=false; const h=document.createElement('span'); h.textContent=t; here.firstElementChild.replaceChildren(h); here.lastElementChild.textContent=l; if(t==='One moment') delete root.dataset.quiet }
addEventListener('keydown',e=>{ const d={ArrowRight:1,ArrowLeft:-1}[e.key]; if(!d||!seen||'front' in root.dataset||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||document.querySelector('dialog[open]')||e.target.closest('input,select,textarea,[role=tablist],[data-menu]')) return; e.preventDefault(); step(d) });
out.onclick=()=>leave();
function leave(){ pour(()=>{ jump('design',true); setTimeout(()=>tone('photo'),800) },()=>tone('ink')) }
const tone=t=>{ root.dataset.tone=t; dispatchEvent(new Event('tone')) }; // icing runs down over the shop, and behind it is the cake designer

// ---- the arrows in the picture. Each one belongs to a point in the shop and is moved along as you look around
let marks=[], lit=null; const base=n=>n.split('#')[0], OUTSIDE=new Set(['bell','sandwich','table','neon','window','card']), tpl=$('tour-mark');
const off=(p,n)=>{ const e=T.stops[n].at; return [p[0]-e[0],p[1]-e[1],p[2]-e[2]] };
let home; function homes(){ home={}; for(const s of TOUR) home[s.at]=[]; for(const n in T.items) if(ITEMS[base(n)]){ const s=TOUR.find(s=>T.items[n][0]<s.till).at; if(!home[s].some(m=>base(m)===base(n))) home[s].push(n) } } // which bakes get an arrow at which stop
function unmark(){ marks=[]; lit=null; signs.replaceChildren() }
function mark(){ unmark(); textH=root.querySelector('.tour__foot').offsetHeight; const n=place(), add=(kind,p,text,go,more)=>{ const el=tpl.content.firstElementChild.cloneNode(true); el.classList.add('mark--'+kind); el.firstElementChild.textContent=text; el.style.setProperty('--i',marks.length); signs.append(el); const m={el,kind,p,label:el.firstElementChild,...more}; el.onclick=()=>{ if(!slid) go() }; el.onfocus=()=>{ if(el.matches(':focus-visible')) turnTo(m) }; marks.push(m) };
  TOUR.forEach((s,k)=>{ if(k===i||i===0&&k!==1||k===1&&i>1) return; add('way',s.spot,s.name,()=>headFor(k),{near:abs(k-i)===1&&k!==0||i===1&&k>1}) });
  for(const b of home[n]){ const B=T.items[b]; add('item',[B[0],B[1],B[2]+B[5]*.85],SHORT[base(b)]||ITEMS[base(b)][0],()=>open(base(b)),{n:b}) }
  for(const m of marks){ m.w=m.label.offsetWidth; m.h=m.el.offsetHeight; m.a=m.el.lastElementChild.offsetHeight } pin(); names() }
const top0=()=>parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--header-h'))||72;
let roof=72, textH=0; function pin(){ if(!marks.length) return; const {f,r,u}=basis(), k=lens(), n=place(), edge={l:[],r:[]}, low=H>W&&i>1?min(H*.76,H-textH-36):H*.5; for(const m of marks){ const d=off(m.p,n), z=d[0]*f[0]+d[1]*f[1]+d[2]*f[2], x=(d[0]*r[0]+d[1]*r[1])/z/k.x, y=(d[0]*u[0]+d[1]*u[1]+d[2]*u[2])/z/k.y; let sx=(x+1)/2*W, sy=(1-y)/2*H, side='', show=z>.05&&sx>(m.kind==='way'?18:-10)&&sx<W-(m.kind==='way'?18:-10);
    if(m.kind==='way'){ if(show) sy=min(H*.74,max(roof+m.h,sy)); else if(m.near){ side=turn(yaw,atan2(d[0],d[1]))<0?'l':'r'; sy=low; edge[side].push(m); show=true } }
    else show&&=sy>roof+20&&sy<H+20; m.x=sx; m.y=sy; m.side=side; m.show=show }
  for(const s in edge) edge[s].sort((a,b)=>abs(turn(yaw,bearing(a)))-abs(turn(yaw,bearing(b)))).forEach((m,j,A)=>{ if(j) m.y=A[j-1].y+A[j-1].el.offsetHeight+10 });
  for(const m of marks){ const s=m.el.style; if(m.on!==m.show){ m.on=m.show; m.el.classList.toggle('off',!m.show) } if(!m.show) continue; if(m.was!==m.side){ if(m.was!==undefined&&!calm) m.el.animate({opacity:[0,1]},260); m.was=m.side; m.el.dataset.side=m.side }
    if(m.side) s.transform=m.side==='l'?`translate3d(var(--gutter),${m.y.toFixed(1)}px,0) translateY(-50%)`:`translate3d(calc(${W}px - var(--gutter)),${m.y.toFixed(1)}px,0) translate(-100%,-50%)`; else { s.transform=`translate3d(${m.x.toFixed(1)}px,${m.y.toFixed(1)}px,0) translate(-50%,-100%)`; if(m.kind==='way') s.setProperty('--s',(max(m.w/2+12-m.x,0)+min(W-m.w/2-12-m.x,0)).toFixed(0)+'px') } } }
const bearing=m=>{ const d=off(m.p,place()); return atan2(d[0],d[1]) };
// names stand over the bakes where there is room for them. Where there is none, the one nearest the middle still gets its name
function names(){ const taken=marks.filter(m=>m.kind==='way'&&m.show).map(m=>{ const b=m.el.getBoundingClientRect(), o=view.getBoundingClientRect(); return [b.left-o.left,b.top-o.top,b.right-o.left,b.bottom-o.top] }), I=marks.filter(m=>m.kind==='item'); I.sort((a,b)=>hypot(a.x-W/2,a.y-H/2)-hypot(b.x-W/2,b.y-H/2));
  for(const m of I){ const h=m.h-m.a, B=[m.x-m.w/2-5,m.y-m.h,m.x+m.w/2+5,m.y-m.a+4], A=[m.x-m.a*.3,m.y-m.a,m.x+m.a*.3,m.y], hit=R=>taken.some(q=>q.m!==m&&R[0]<q[2]&&R[2]>q[0]&&R[1]<q[3]&&R[3]>q[1]); m.A=A; const ok=m.show&&B[0]>4&&B[2]<W-4&&!hit(B)&&!I.some(o=>o!==m&&o.show&&o.x+o.a*.3>B[0]&&o.x-o.a*.3<B[2]&&o.y>B[1]&&o.y-o.a<B[3]); m.el.classList.toggle('named',ok); if(ok) taken.push(B) } }
function glow(n){ const m=n?marks.find(m=>m.n===n)||marks.find(m=>m.n&&base(m.n)===base(n)):null; if(m===lit) return; lit?.el.classList.remove('on'); lit=m; m?.el.classList.add('on') }
function turnTo(m){ if(!look()) return; const d=off(m.p,place()); if(!m.show||m.side||m.x<60||m.x>W-60) glide(atan2(d[0],d[1]),bound(atan2(d[2],hypot(d[0],d[1]))*.6),zoom,620) }

// ---- "you can look all the way around": the picture swings a little by itself, until you have done it once
let taught=false, swing=0; try{ taught=!!sessionStorage.looked }catch(e){}
function teach(){ tip.hidden=taught||i===1||!gl||i>1&&innerWidth<861; if(taught||i!==1||!gl) return; cue.hidden=false; if(calm||swing) return; swing=-1; const n=place(), go=()=>{ if(swing!==-1||trip||drag||taught||place()!==n) return; if(!look()) return setTimeout(go,150); swing=performance.now()+500; run() }; setTimeout(go,700) }
function learned(){ if(taught) return; taught=true; swing=0; tip.hidden=true; cue.classList.add('done'); setTimeout(()=>cue.hidden=true,500); try{ sessionStorage.looked=1 }catch(e){} }

// ---- the 360 picture, drawn only while something in it moves
let gl=null, U, yaw=0, pitch=0, zoom=1, vy=0, vp=0, drag=null, slid=false, shown='', res=1, glideId=0; const soft={}, sharp={}, blobs={}, hanging={}, plain={premultiplyAlpha:'none',colorSpaceConversion:'none'};
cv.addEventListener('webglcontextlost',()=>{ gl=null; clear() });
function setup(){ const o={antialias:false,alpha:false,depth:false,stencil:false,powerPreference:'high-performance'}; gl=cv.getContext('webgl2',o)||cv.getContext('webgl',o); if(!gl) return; const sh=(t,s)=>{ const o=gl.createShader(t); gl.shaderSource(o,s); gl.compileShader(o); return o }, p=gl.createProgram();
  gl.attachShader(p,sh(gl.VERTEX_SHADER,'attribute vec2 a;uniform vec3 r,u,f;uniform vec2 k;varying vec3 d;void main(){d=(f+r*a.x*k.x+u*a.y*k.y).xzy;gl_Position=vec4(a,0.,1.);}'));
  gl.attachShader(p,sh(gl.FRAGMENT_SHADER,'precision highp float;varying vec3 d;uniform samplerCube s;void main(){gl_FragColor=vec4(textureCube(s,d).rgb,1.);}'));
  gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW); const a=gl.getAttribLocation(p,'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
  U=Object.fromEntries(['r','u','f','k'].map(n=>[n,gl.getUniformLocation(p,n)])) }
const lesser=()=>gl.getParameter(gl.MAX_CUBE_MAP_TEXTURE_SIZE)<2048||coarse&&min(screen.width,screen.height)<900;
function box(size){ const t=gl.createTexture(); gl.bindTexture(gl.TEXTURE_CUBE_MAP,t); if(gl.texStorage2D) gl.texStorage2D(gl.TEXTURE_CUBE_MAP,1,gl.RGBA8,size,size); else for(let k=0;k<6;k++) gl.texImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X+k,0,gl.RGBA,size,size,0,gl.RGBA,gl.UNSIGNED_BYTE,null); for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_CUBE_MAP,k,v); return t }
function paste(t,side,y,im){ gl.bindTexture(gl.TEXTURE_CUBE_MAP,t); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE); gl.texSubImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X+side,0,0,y,gl.RGBA,gl.UNSIGNED_BYTE,im); im.close() }
// a tiny copy of every place is there from the start, so there is always something to turn
async function hint(n){ if(!gl||soft[n]) return; const b=await get(`/walk/p/${n}/low.webp`,()=>-15,true), im=await createImageBitmap(b,plain), s=im.width, six=await Promise.all([0,1,2,3,4,5].map(k=>createImageBitmap(im,0,k*s,s,s,plain))); im.close(); if(!gl) return; const t=box(s); six.forEach((p,k)=>paste(t,k,0,p)); soft[n]=t }
const near1=n=>{ const k=TOUR.findIndex(s=>s.at===n); return trip?(k===trip.to?-5:9):k===i?(i?-1:.5):abs(k-i)+.3 };
function bring(n){ if(!gl) return Promise.reject(); return blobs[n]??=get([0,1,2,3,4,5].map(k=>`/walk/p/${n}/${lesser()?'s':''}${k}.webp`),()=>near1(n)).catch(e=>{ delete blobs[n]; throw e }) }
// the sharp one goes up in slices, one to a frame, so nothing ever waits for it
function hang(n){ if(sharp[n]) return Promise.resolve(); return hanging[n]??=(async()=>{ const B=await blobs[n], size=lesser()?1280:2048, cut=size>1500?2:1, h=size/cut, live=()=>gl&&(n===(trip?TOUR[goal].at:place())); if(!live()) return; for(const o in sharp) if(o!==shown&&o!==n){ gl.deleteTexture(sharp[o]); delete sharp[o] }
  const parts=[4,0,1,5,3,2].flatMap(k=>Array.from({length:cut},(_,c)=>({k,y:c*h,im:cut>1?createImageBitmap(B[k],0,c*h,size,h,plain):createImageBitmap(B[k],plain)}))), t=box(size); for(const p of parts) p.im.catch(()=>{}); for(const p of parts){ const im=await p.im; await new Promise(r=>requestAnimationFrame(r)); if(drag) await new Promise(r=>requestAnimationFrame(r)); if(!live()){ im.close(); if(gl) gl.deleteTexture(t); return } paste(t,p.k,p.y,im) } sharp[n]=t; if(shown===n&&cv.classList.contains('on')) draw() })().finally(()=>{ delete hanging[n] }) }
const cube=n=>gl&&(sharp[n]||soft[n]);
function basis(){ return {f:[sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)],r:[cos(yaw),-sin(yaw),0],u:[-sin(yaw)*sin(pitch),-cos(yaw)*sin(pitch),cos(pitch)]} }
function crop(){ const t=tan(T.fov*PI/360), a=W/H; return a>16/9?{x:t*16/9,y:t*16/9/a}:{x:t*a,y:t} } // the same crop as the films, so they line up
function lens(){ const c=crop(); return {x:c.x*zoom,y:c.y*zoom} }
const wide=()=>{ const c=crop(); return max(1,min(.36/c.x,.76/c.y)) }; // on a tall screen you see more of the room once you stand still
function draw(){ const t=cube(shown); if(t){ const {f,r,u}=basis(), k=lens(); gl.bindTexture(gl.TEXTURE_CUBE_MAP,t); gl.uniform3fv(U.f,f); gl.uniform3fv(U.r,r); gl.uniform3fv(U.u,u); gl.uniform2f(U.k,k.x,k.y); gl.drawArrays(gl.TRIANGLES,0,3) } if(!trip) pin(); if(T) dial.style.setProperty('--at',(turn(facing(place())[0],yaw)*180/PI).toFixed(1)+'deg') }
function fit(){ W=view.clientWidth; H=view.clientHeight; roof=top0(); if(gl){ const d=min(devicePixelRatio||1,2,Math.sqrt(3.2e6/(W*H)))*res; cv.width=round(W*d); cv.height=round(H*d); gl.viewport(0,0,cv.width,cv.height) } if(!T) return; if(cv.classList.contains('on')&&!trip){ glideId++; zoom=wide() } draw(); if(!trip) names() }
const clear=()=>cv.classList.remove('on'), turn=(a,b)=>{ let d=(b-a)%(2*PI); return d>PI?d-2*PI:d<-PI?d+2*PI:d }, bound=p=>min(1.15,max(-1.15,p));
function look(){ if(cv.classList.contains('on')) return true; if(!cube(place())) return false; shown=place(); draw(); cv.classList.add('on'); const z=wide(); if(z-zoom>.02) calm?(zoom=z,draw()):glide(null,null,z,1100).then(names); return true }
/** Turns the view smoothly. Taking hold of the picture stops it at once */
function glide(y,p,z,ms){ const id=++glideId, y0=yaw, p0=pitch, z0=zoom, dy=y===null?0:turn(yaw,y), dp=p===null?0:p-pitch, t0=performance.now(); vy=vp=0; return new Promise(done=>{ (function f(t){ if(id!==glideId) return done(); const k=ms?min(1,max(0,(t-t0)/ms)):1, e=k<.5?4*k*k*k:1-(2-2*k)**3/2; if(y!==null&&!drag){ yaw=y0+dy*e; pitch=p0+dp*e } zoom=z0+(z-z0)*e; draw(); k<1?requestAnimationFrame(f):done() })(t0) }) }
function square(){ swing=swing&&1; vy=vp=0; if(!cv.classList.contains('on')||!T) return Promise.resolve(); const [y,p]=facing(place()), a=abs(turn(yaw,y))+abs(p-pitch), b=abs(zoom-1); return glide(y,p,1,calm?0:a>.004||b>.01?min(760,240+a*300+b*260):0) } // face the way ahead again before setting off
dial.onclick=()=>{ if(!trip&&look()) glide(...facing(place()),zoom,calm?0:700).then(names) };

// the clock only runs while something moves
let going=false, last=0, slowly=0, frames=0; function run(){ if(!going){ going=true; last=0; requestAnimationFrame(tick) } }
function tick(t){ const v=trip?.v, dt=last?min(60,t-last):16.7; last=t; let moved=false; if(v&&!v.paused) follow(v,trip.d);
  if(drag?.far){ const dx=drag.nx-drag.x, dy=drag.ny-drag.y; if(dx||dy){ const k=lens(); yaw-=dx*2*k.x/W*GRIP; pitch=bound(pitch+dy*2*k.y/H*GRIP); drag.x=drag.nx; drag.y=drag.ny; moved=true } }
  else if(vy||vp){ yaw+=vy*dt; pitch=bound(pitch+vp*dt); const e=exp(-dt/380); vy*=e; vp*=e; moved=true; if(hypot(vy,vp)<4e-6){ vy=vp=0; names() } }
  else if(swing>1&&!trip&&!drag){ const s=(t-swing)/3600; if(s>=1){ swing=1; names() } else if(s>0){ const e=x=>sin(2*PI*x)*(1-x*.35), [y]=facing(place()); yaw=y+.36*e(s*s*(3-2*s)); moved=true } }
  if(moved){ draw(); frames++; slowly+=dt>24; if(frames===24){ if(slowly>12&&res>.6){ res*=.8; const z=zoom; fit(); zoom=z; draw() } frames=slowly=0 } } // a computer that can't keep up gets fewer dots to fill
  if(v&&!v.ended||drag?.far||vy||vp||swing>1&&!trip) requestAnimationFrame(tick); else going=false }

// ---- hold anywhere and drag
const GRIP=coarse?1.6:1.25; let mouse=null;
view.addEventListener('pointerdown',e=>{ slid=false; if(e.button||trip||!T||!e.isPrimary) return; if(swing>1) swing=1; vy=vp=0; if(zoom===wide()) glideId++; drag={id:e.pointerId,x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY,nx:e.clientX,ny:e.clientY,far:false,log:[],on:e.target.closest('.mark')} });
view.addEventListener('pointermove',e=>{ if(!T||trip) return; if(!drag){ if(e.pointerType==='mouse'&&!mouse) requestAnimationFrame(()=>{ const m=mouse; mouse=null; if(!m||trip||drag) return; const n=m.target.closest?.('.mark')?null:pick(m.clientX,m.clientY); view.classList.toggle('hit',!!n); glow(n&&ITEMS[base(n)]?n:null) }); if(e.pointerType==='mouse') mouse=e; return }
  if(e.pointerId!==drag.id) return; if(!drag.far){ if(hypot(e.clientX-drag.x0,e.clientY-drag.y0)<(e.pointerType==='mouse'?4:7)||!look()) return; drag.far=slid=true; drag.x=e.clientX; drag.y=e.clientY; view.setPointerCapture(e.pointerId); glow(null); root.dataset.looking=''; run() }
  drag.nx=e.clientX; drag.ny=e.clientY; drag.log.push([e.timeStamp,e.clientX,e.clientY]); if(drag.log.length>8) drag.log.shift() });
function drop(e,thrown){ if(!drag||e.pointerId!==drag.id) return; const d=drag; drag=null; delete root.dataset.looking; if(d.far){ const L=d.log.filter(p=>e.timeStamp-p[0]<90), a=L[0], b=L.at(-1); if(thrown&&!calm&&L.length>1&&b[0]>a[0]){ const k=lens(), s=b[0]-a[0]; vy=-(b[1]-a[1])/s*2*k.x/W*GRIP; vp=(b[2]-a[2])/s*2*k.y/H*GRIP } else names(); if(abs(d.nx-d.x0)>40) learned(); run() } else if(thrown&&!d.on) press(pick(e.clientX,e.clientY)) }
view.addEventListener('pointerup',e=>drop(e,true)); view.addEventListener('pointercancel',e=>drop(e,false)); view.addEventListener('pointerleave',()=>{ if(!drag) glow(null) }); view.addEventListener('contextmenu',e=>{ if(coarse) e.preventDefault() }); // holding a finger down must not open a menu

// ---- what is under the pointer: a ray from the eye through every box
function pick(cx,cy){ const o=view.getBoundingClientRect(), {f,r,u}=basis(), k=lens(), a=((cx-o.left)/W*2-1)*k.x, b=(1-(cy-o.top)/H*2)*k.y, d=[0,1,2].map(j=>f[j]+r[j]*a+u[j]*b), e=T.stops[place()].at, away=OUT.includes(place()); let best=null, bd=1e9;
  for(const n in T.items){ if(away!==OUTSIDE.has(n)&&n!=='doorway') continue; const B=T.items[n]; let lo=0, hi=1e9; for(let j=0;j<3;j++){ const w=max(B[j+3],.02), q=1/(d[j]||1e-9), s=(B[j]-w-e[j])*q, t=(B[j]+w-e[j])*q; lo=max(lo,min(s,t)); hi=min(hi,max(s,t)) } if(hi>lo&&lo<bd){ bd=lo; best=n } } return best }
function press(n){ if(!n) return; if(ITEMS[base(n)]) return open(base(n)); if(n==='doorway') return headFor(i?0:1); if(n==='bell') return play('bell_open',.8); if(n==='card'||n==='welcome') return ask(); if(n.startsWith('board')) return leave(); if(!i&&n!=='print') headFor(1) }

// ---- a closer look, and the order form
const ORDER=MENU.flatMap(g=>g.items), near=$('near'); let now=null;
const beside=d=>ORDER[(ORDER.indexOf(now)+d+ORDER.length)%ORDER.length];
function fill(n){ now=n; const [t,d]=ITEMS[n], im=$('near-pic'); im.src='/walk/c/'+n+'.webp'; im.alt=t+', up close'; $('near-name').textContent=t; $('near-desc').textContent=d; $('near-kinds').textContent=ITEMS[n][2]||''; $('near-prev').lastElementChild.textContent=ITEMS[beside(-1)][0]; $('near-next').firstElementChild.textContent=ITEMS[beside(1)][0] }
function open(n){ fill(n); if(!near.open) near.showModal() }
let flips=0; async function flip(d){ const n=beside(d), me=++flips, im=new Image(); im.src='/walk/c/'+n+'.webp'; now=n; near.classList.add('swap'); await Promise.all([im.decode().catch(()=>{}),sleep(calm?0:120)]); if(me!==flips) return; fill(n); near.classList.remove('swap') }
$('near-prev').onclick=()=>flip(-1); $('near-next').onclick=()=>flip(1); $('near-shut').onclick=()=>near.close(); $('near-want').onclick=()=>ask(now);
near.addEventListener('keydown',e=>{ if(e.key==='ArrowLeft') flip(-1); if(e.key==='ArrowRight') flip(1) });
function ask(n,mine){ for(const d of document.querySelectorAll('dialog[open]')) d.close(); const m=$('walk-mine'), what=$('walk-what'); m.hidden=!mine?.picture; if(mine){ what.value=mine.what; if(mine.picture) m.src=mine.picture; for(const [k,v] of [['flavor',mine.flavor],['occasion',mine.occasion]]){ const o=v&&[...$('walk-f').elements[k].options].find(o=>o.text.toLowerCase()===v.toLowerCase()); if(o) o.selected=true } } else if(n) what.value=ITEMS[n][0]; fresh(); $('walk-order').showModal() }
addEventListener('order',e=>ask(null,e.detail)); // from the cake studio
document.addEventListener('click',e=>{ const a=e.target.closest(`a[href="${root.dataset.order}"]`); if(!a||e.ctrlKey||e.metaKey||e.shiftKey) return; e.preventDefault(); ask() }); // every "Order" link on this page opens the form here
for(const b of document.querySelectorAll('[data-item]')) b.addEventListener('click',()=>open(b.dataset.item));
$('walk-order').addEventListener('click',e=>{ if(e.target!==e.currentTarget||!e.clientX&&!e.clientY) return; const b=e.target.getBoundingClientRect(); if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom) e.target.close() });
for(const b of document.querySelectorAll('[data-close]')) b.onclick=()=>b.closest('dialog').close();

// ---- begin. `wake` gets ready what the first step needs, `all` the rest; the opening of the page (hero.js) decides when
new IntersectionObserver(([e])=>{ seen=e.intersectionRatio>.4; hush() },{threshold:[0,.4,.41]}).observe(root);
let begun; export const wake=()=>begun??=(async()=>{ await choose(); fetchFilm('enter',light).wait.then(()=>{ if(!i&&!trip) player('enter') },()=>{}); T=JSON.parse(await (await get('/walk/tour.json',()=>-20,true)).text()); homes(); setup(); [yaw,pitch]=facing('street'); fit(); new ResizeObserver(fit).observe(view); root.dataset.at='street'; dial.hidden=!gl; teach(); mark(); for(const n of ['shop','street']) hint(n).catch(()=>{}) })();
export async function all(){ if(!lean) return begun; lean=false; await wake(); if(light!==full) for(const s of TOUR) if(s.film) fetchFilm(s.film,light); fetchFilm('enter',full); for(const s of TOUR) hint(s.at).catch(()=>{}); prepare() }
/** Sets off through the front door. Called from a press, so the sound may start */
export async function go(quiet){ if(!quiet&&!ac) noise(true); try{ await all(); await Promise.race([fetchFilm('enter',full).wait,sleep(7000)]) }catch(e){} if(T&&!trip&&!i){ goal=1; walk(1) } else under() }
