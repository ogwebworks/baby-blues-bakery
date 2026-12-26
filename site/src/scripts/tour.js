// The guided tour of the shop. An arrow plays the walk to the next place as an ordinary film, so the graphics card does the work.
// Between walks you stand in a 360 picture: drag to look around, click anything to see it up close.
import { fresh } from './order.js';
import { jump } from './page.js';
import { pour } from './pour.js';
import { ITEMS } from '../data/walk.js';
import { TOUR } from '../data/tour.js';
const $=i=>document.getElementById(i), {atan2,asin,sin,cos,tan,PI,min,max,abs,hypot,exp,round}=Math, calm=matchMedia('(prefers-reduced-motion:reduce)').matches, coarse=matchMedia('(pointer:coarse)').matches;
const root=$('shop'), stage=$('tour-stage'), cv=$('tour-c'), films=$('tour-films'), next=$('tour-next'), back=$('tour-back'), hero=$('tour-hero'), here=$('tour-here'), LAST=TOUR.length-1, OUT=['street'], sleep=ms=>new Promise(r=>setTimeout(r,ms));
let T, i=0, trip=null, more=false, muted=true, seen=true, W=1, H=1;

// ---- sound
let ac, master; const bufs={}, loops={};
async function sound(){ ac=new (window.AudioContext||window.webkitAudioContext)(); ac.resume(); master=ac.createGain(); master.gain.value=muted?0:1; master.connect(ac.destination);
  await Promise.all(['bell_open','bell_close','door_open','door_close','street','shop','step'].map(async n=>{ try{ bufs[n]=await ac.decodeAudioData(await (await fetch('/walk/s/'+n+'.mp3')).arrayBuffer()) }catch(e){} }));
  for(const n of ['street','shop']) if(bufs[n]){ const s=ac.createBufferSource(), v=ac.createGain(), lp=ac.createBiquadFilter(); lp.type='lowpass'; s.buffer=bufs[n]; s.loop=true; s.loopStart=.06; s.loopEnd=s.buffer.duration-.08; v.gain.value=0; s.connect(lp).connect(v).connect(master); s.start(); loops[n]={v,lp} } mix(place()) }
function play(n,vol=1,delay=0){ if(!ac||!bufs[n]) return; const s=ac.createBufferSource(), v=ac.createGain(); s.buffer=bufs[n]; v.gain.value=vol; s.connect(v).connect(master); s.start(ac.currentTime+delay) }
let inside=null; function mix(at){ inside=!OUT.includes(at); if(!loops.street||!loops.shop) return; const t=ac.currentTime; loops.street.v.gain.setTargetAtTime(inside?.16:1,t,.4); loops.street.lp.frequency.setTargetAtTime(inside?650:18000,t,.4); loops.shop.v.gain.setTargetAtTime(inside?1:0,t,.4) }
function noise(on){ muted=!on; if(on&&!ac) sound(); const b=$('tour-sound'); b.hidden=false; b.textContent=on?'Sound is on':'Sound is off'; b.setAttribute('aria-pressed',on); if(master) master.gain.setTargetAtTime(on?1:0,ac.currentTime,.03) }
$('tour-sound').onclick=()=>noise(muted);
const hush=()=>{ if(ac) seen&&!document.hidden?ac.resume():ac.suspend(); if(trip?.v?.paused&&!document.hidden&&!trip.v.ended) trip.v.play().catch(()=>{}) };
document.addEventListener('visibilitychange',hush);

// ---- downloads: one big file at a time, what you will want next first; small ones alongside
const jobs=[], entering=()=>document.documentElement.classList.contains('intro'); let big=0, small=0, spared=false;
function get(url,rank,light){ return new Promise((res,rej)=>{ jobs.push({url,rank,light,res,rej,k:0}); pump() }) }
function pump(){ jobs.sort((a,b)=>a.rank()-b.rank()); for(let k=0;k<jobs.length;k++){ const j=jobs[k]; if(j.light?small>1:big>0) continue; jobs.splice(k--,1); j.light?small++:big++; let slow=false; const tm=setTimeout(()=>{ if(!j.light){ slow=true; big--; pump() } },12000); // one that hangs stops holding up the rest
    load(j).then(j.res,()=>{ if(++j.k<3) setTimeout(()=>{ jobs.push(j); pump() },600*j.k); else j.rej(new Error(j.url)) }).finally(()=>{ clearTimeout(tm); if(j.light) small--; else if(!slow) big--; pump(); if(!big&&!small&&!jobs.length&&!spared&&!entering()){ spared=true; dispatchEvent(new Event('spare')) } }) } }
async function load(j){ const r=await fetch(j.url); if(!r.ok) throw 0; const all=+r.headers.get('content-length'); if(!entering()||!all||!r.body) return r.blob(); // while the entrance plays, its icing follows the bytes
  const rd=r.body.getReader(), parts=[]; let n=0; for(;;){ const {done,value}=await rd.read(); if(done) break; parts.push(value); n+=value.length; share(j.url,n/all) } return new Blob(parts,{type:r.headers.get('content-type')}) }

// ---- films. t: H.264, which every graphics card decodes. ta: AV1, half the size, only where the card decodes that too. tl: small copies, so nobody waits on a slow line
let full='t', light='tl', rough=false; const reel={}, stand=new Map();
async function choose(){ const can=(c,bitrate)=>navigator.mediaCapabilities?.decodingInfo({type:'file',video:{contentType:`video/mp4; codecs="${c}"`,width:1920,height:1080,bitrate,framerate:60}}).catch(()=>null), v=document.createElement('video'), h=v.canPlayType('video/mp4; codecs="avc1.64002A"'), a=await Promise.race([can('av01.0.09M.08',9e6),sleep(400)]); if(a?.supported&&a.smooth&&a.powerEfficient||!h&&a?.supported) full='ta'; if(!h) light=full }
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
function prepare(){ const want=[way(i,1),way(i,-1)].filter(Boolean); for(const n of [...stand.keys()]) if(!want.includes(n)&&stand.get(n).v!==top) quit(n); for(const n of want) player(n); if(!navigator.connection?.saveData) for(const s of TOUR) if(s.film) for(const n of [s.film,s.film+'-back']) if(far(n)<1.3) fetchFilm(n,full).wait.then(()=>{ if(!trip&&[way(i,1),way(i,-1)].includes(n)) player(n) },()=>{}); clearTimeout(prepare.t); const p=place(); Promise.all([pano(p),new Promise(r=>prepare.t=setTimeout(r,700))]).then(()=>{ if(!trip&&place()===p&&hang(p)&&!drag&&top&&(top.videoWidth<1900||tex[p].texel<1/5000)) look() }) } // you walk in the film and stand in the sharper picture

// ---- walking
const place=()=>TOUR[i].at, facing=n=>{ const d=T.stops[n].look; return [atan2(d[0],d[1]),asin(d[2])] };
function step(d){ if(!T) return; if(d<0&&!i&&!trip) return; if(trip){ if(d===trip.d){ more=true; if(trip.v) trip.v.playbackRate=1.7 } else turnBack(); return } if(d>0&&i===LAST) return leave(); if(d>0&&!i&&!ac) noise(true); walk(d) }
function turnBack(){ const {v,d,to}=trip; v?.pause(); const left=v&&v.duration?v.duration-v.currentTime:0; more=false; i=to; walk(-d,left) } // the same way back, from where you are
async function walk(d,from=0){ const me=trip={d,to:i+d,v:null}, n=way(i,d); root.dataset.moving=root.dataset.quiet=''; signs(me.to); clearTimeout(prepare.t); hover(null);
  if(!best(n)){ const [a,b]=[fetchFilm(n,full),fetchFilm(n,light)], slow=setTimeout(()=>{ if(trip===me){ root.classList.add('waiting'); say('One moment',''); } },900); pump(); await Promise.race([Promise.any([a.wait,b.wait]).catch(()=>{}),sleep(15000)]); clearTimeout(slow); if(trip!==me) return; root.classList.remove('waiting') }
  await square(); if(trip!==me) return; const P=player(n); if(!P) return still(me);
  const v=me.v=P.v; v.playbackRate=more?1.7:1; try{ if(from||v.currentTime) v.currentTime=from; if(calm){ await ready(v); v.currentTime=max(0,v.duration-.02); await painted(v); if(trip===me){ raise(v); clear(); arrive() } return } v.onended=()=>trip===me&&arrive(); await v.play(); await painted(v) }catch(e){ if(trip===me) still(me); return }
  if(trip!==me) return; raise(v); clear(); run() }
const ready=v=>v.readyState>1?Promise.resolve():new Promise((r,x)=>{ v.addEventListener('loadeddata',r,{once:true}); v.addEventListener('error',x,{once:true}); setTimeout(x,6000) });
async function still(me){ const n=TOUR[me.to].at; try{ await Promise.race([pano(n),sleep(6000)]) }catch(e){} if(trip!==me) return; if(hang(n)){ [yaw,pitch]=facing(n); shown=n; draw(); cv.classList.add('on') } arrive() } // no film could be played: cut to the picture of the next place
function arrive(){ const P=trip, v=P.v; i=P.to; trip=null; const n=place(); if(!cv.classList.contains('on')) [yaw,pitch]=facing(n); mix(n); if(v&&!calm&&v.getVideoPlaybackQuality){ const q=v.getVideoPlaybackQuality(); if(q.totalVideoFrames>40&&q.droppedVideoFrames>q.totalVideoFrames*.3) rough=light!==full } // this computer can't keep up: smaller films from here on
  root.dataset.at=n; if(more&&TOUR[i+P.d]&&(P.d>0||i)){ more=false; prepare(); return walk(P.d) } more=false; delete root.dataset.moving; if('quiet' in root.dataset) caption(); prepare() }
// sounds and words follow the film while it runs
let was=0, foot=0;
function follow(v,d){ const len=v.duration, t=d>0?v.currentTime:len-v.currentTime, M=T.films?.enter?.marks; if(M&&(d>0?trip.to===1:trip.to===0)){ const [,a,b]=M, x=(s,c)=>d>0?was<s&&t>=s&&c():was>s&&t<=s&&c(); if(d>0){ x(a+.05,()=>{ play('door_open',.9); play('bell_open',.8,.3) }); x(b,()=>mix('shop')) } else { x(b,()=>{ play('door_open',.9); play('bell_open',.7,.2) }); x(a+.2,()=>{ play('door_close',.95); mix('street') }) } if(t>a&&t<b) foot=t }
  if(abs(t-foot)>.52&&v.currentTime>.35&&len-v.currentTime>.4){ foot=t; play('step',.4) } was=t; if(len-v.currentTime<.42*v.playbackRate&&!more&&'quiet' in root.dataset) caption(trip.to) }

// ---- words and arrows
function signs(k){ const s=TOUR[k]; next.style.setProperty('--turn',s.turn+'deg'); next.firstElementChild.textContent=s.go; back.hidden=!s.back; if(s.back) back.lastElementChild.textContent=s.back }
function caption(k=i){ const s=TOUR[k]; hero.hidden=!!s.title; here.hidden=!s.title; if(s.title) say(s.title,s.line.length>1?s.line[0]+' '+s.line[coarse?2:1]:s.line[0]); void here.offsetWidth; delete root.dataset.quiet }
function say(t,l){ hero.hidden=true; here.hidden=false; const h=document.createElement('span'); h.textContent=t; here.firstElementChild.replaceChildren(h); const p=here.lastElementChild; p.textContent=l; p.style.minHeight=''; p.classList.remove('pointing'); line=l; if(t==='One moment') delete root.dataset.quiet }
let line='', pointed=null, backT; const words=(s,on)=>{ if(here.hidden) return; const p=here.lastElementChild; if(on) p.style.minHeight=p.offsetHeight+'px'; p.textContent=s; p.classList.toggle('pointing',on) };
function hover(w){ if(w===pointed) return; pointed=w; clearTimeout(backT); if(w) words(w,true); else backT=setTimeout(()=>words(line,false),260) } // what is under the pointer takes the line's place
function remark(s){ hover(s); clearTimeout(remark.t); remark.t=setTimeout(()=>pointed===s&&hover(null),2600) }
next.onclick=()=>step(1); back.onclick=()=>step(-1);
addEventListener('keydown',e=>{ const d={ArrowRight:1,ArrowLeft:-1}[e.key]; if(!d||!seen||e.altKey||e.ctrlKey||e.metaKey||document.querySelector('dialog[open]')||e.target.closest('input,select,textarea,[role=tablist],[data-fly]')) return; e.preventDefault(); step(d) });
function leave(){ pour(()=>{ jump('design',true); setTimeout(()=>Object.assign(root.dataset,{tone:'photo',under:''}),800) },()=>tone('ink','var(--tint)')) }
const tone=(t,under)=>{ root.dataset.tone=t; root.dataset.under=under; dispatchEvent(new Event('tone')) }; // icing runs down over the shop, and behind it is the cake designer

// ---- the 360 picture, drawn only while you look around
let gl=null, U, yaw=0, pitch=0, vy=0, vp=0, drag=null, shown=''; const tex={}, pics={}, wait={};
cv.addEventListener('webglcontextlost',()=>{ gl=null });
function setup(){ gl=cv.getContext('webgl',{antialias:false,alpha:false}); if(!gl) return; const sh=(t,s)=>{ const o=gl.createShader(t); gl.shaderSource(o,s); gl.compileShader(o); return o }, p=gl.createProgram();
  gl.attachShader(p,sh(gl.VERTEX_SHADER,'attribute vec2 a;varying vec2 q;void main(){q=a;gl_Position=vec4(a,0.,1.);}'));
  gl.attachShader(p,sh(gl.FRAGMENT_SHADER,'precision highp float;varying vec2 q;uniform vec3 r,u,f;uniform vec2 k;uniform float e;uniform sampler2D a;void main(){vec3 d=normalize(f+r*q.x*k.x+u*q.y*k.y);vec2 c=vec2(.5+atan(d.x,d.y)*.15915494,.5-asin(clamp(d.z,-1.,1.))*.31830989);vec3 o=texture2D(a,c).rgb,n=texture2D(a,c+vec2(e,0.)).rgb+texture2D(a,c-vec2(e,0.)).rgb+texture2D(a,c+vec2(0.,e+e)).rgb+texture2D(a,c-vec2(0.,e+e)).rgb;gl_FragColor=vec4(clamp(o+(o-n*.25)*.9,0.,1.),1.);}'));
  gl.linkProgram(p); gl.useProgram(p); gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW); const a=gl.getAttribLocation(p,'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
  U=Object.fromEntries(['r','u','f','k','e','a'].map(n=>[n,gl.getUniformLocation(p,n)])); gl.uniform1i(U.a,0) }
const lesser=()=>gl.getParameter(gl.MAX_TEXTURE_SIZE)<8192||coarse&&min(screen.width,screen.height)<900;
function pano(n){ if(!gl||tex[n]||pics[n]) return Promise.resolve(); return wait[n]??=(async()=>{ const b=await get(`/walk/p/${n}${T.small&&lesser()?'-s':''}.webp`,()=>n!==place()?30:OUT.includes(n)?8:.9); pics[n]=await createImageBitmap(b) })().catch(()=>{}).finally(()=>{ delete wait[n] }) }
function hang(n){ if(!gl) return false; if(tex[n]) return true; const im=pics[n]; if(!im) return false; for(const o in tex){ gl.deleteTexture(tex[o]); delete tex[o] } const t=gl.createTexture(); t.texel=1/im.width; gl.bindTexture(gl.TEXTURE_2D,t); gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im); for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D,k,v); im.close(); delete pics[n]; tex[n]=t; return true }
function basis(){ return {f:[sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)],r:[cos(yaw),-sin(yaw),0],u:[-sin(yaw)*sin(pitch),-cos(yaw)*sin(pitch),cos(pitch)]} }
function lens(){ const t=tan(T.fov*PI/360), a=W/H; return a>16/9?{x:t*16/9,y:t*16/9/a}:{x:t*a,y:t} } // the same crop as the films, so they line up
function draw(){ const t=gl&&tex[shown]; if(!t) return; const {f,r,u}=basis(), k=lens(); gl.uniform3fv(U.f,f); gl.uniform3fv(U.r,r); gl.uniform3fv(U.u,u); gl.uniform2f(U.k,k.x,k.y); gl.uniform1f(U.e,t.texel); gl.drawArrays(gl.TRIANGLES,0,3) }
function fit(){ W=stage.clientWidth; H=stage.clientHeight; if(!gl) return; const d=min(devicePixelRatio||1,1.5); cv.width=round(W*d); cv.height=round(H*d); gl.viewport(0,0,cv.width,cv.height); if(cv.classList.contains('on')) draw() }
const clear=()=>cv.classList.remove('on'), turn=(a,b)=>{ let d=(b-a)%(2*PI); return d>PI?d-2*PI:d<-PI?d+2*PI:d };
function look(){ if(cv.classList.contains('on')) return true; if(!hang(place())) return false; shown=place(); draw(); cv.classList.add('on'); return true }
// face the way ahead again before setting off
function square(){ vy=vp=0; if(!cv.classList.contains('on')||!T) return Promise.resolve(); const [y,p]=facing(place()), y0=yaw, p0=pitch, dy=turn(yaw,y), dp=p-pitch, ms=calm?0:min(700,(abs(dy)+abs(dp)>.004?180:0)+abs(dy)*330), t0=performance.now(); return new Promise(done=>{ (function f(t){ const k=ms?min(1,max(0,(t-t0)/ms)):1, e=1-(1-k)**3; yaw=y0+dy*e; pitch=p0+dp*e; draw(); k<1?requestAnimationFrame(f):done() })(t0) }) }
// the clock only runs while something moves
let going=false; function run(){ if(!going){ going=true; requestAnimationFrame(tick) } }
function tick(){ const v=trip?.v; if(v&&!v.paused) follow(v,trip.d); if(!drag&&(abs(vy)>2e-5||abs(vp)>2e-5)){ yaw+=vy; pitch=bound(pitch+vp); vy*=.93; vp*=.93; draw() } else if(drag?.dirty){ drag.dirty=false; draw() } if(v&&!v.ended||drag||abs(vy)>2e-5||abs(vp)>2e-5) requestAnimationFrame(tick); else going=false }
const bound=p=>min(1.2,max(-1.2,p));
stage.addEventListener('pointerdown',e=>{ if(e.button||trip||!T) return; drag={x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY,far:false,t:0}; vy=vp=0; stage.setPointerCapture(e.pointerId); if(!tex[place()]) pano(place()) });
stage.addEventListener('pointermove',e=>{ if(!T||trip) return; if(drag){ if(!drag.far){ if(hypot(e.clientX-drag.x0,e.clientY-drag.y0)<7) return; drag.far=true; drag.x=e.clientX; drag.y=e.clientY; hover(null); stage.classList.add('drag') } if(!look()) return; const k=lens(); vy=-(e.clientX-drag.x)*2*k.x/W; vp=(e.clientY-drag.y)*2*k.y/H; yaw+=vy; pitch=bound(pitch+vp); drag.x=e.clientX; drag.y=e.clientY; drag.t=e.timeStamp; drag.dirty=true; run() }
  else if(e.pointerType==='mouse'){ const n=pick(e.clientX,e.clientY); stage.classList.toggle('hit',!!n); hover(n&&ITEMS[base(n)]?ITEMS[base(n)][0]:null) } });
stage.addEventListener('pointerup',e=>{ if(!drag) return; const d=drag; drag=null; stage.classList.remove('drag'); if(e.timeStamp-d.t>80) vy=vp=0; if(!d.far) press(pick(e.clientX,e.clientY)) });
stage.addEventListener('pointercancel',()=>{ drag=null; vy=vp=0; stage.classList.remove('drag') }); stage.addEventListener('pointerleave',()=>{ if(!drag) hover(null) });

// ---- what is under the pointer: a ray from the eye through every box
const base=n=>n.split('#')[0], OUTSIDE=new Set(['bell','sandwich','table','neon','window','card']);
function pick(cx,cy){ const o=stage.getBoundingClientRect(), {f,r,u}=basis(), k=lens(), a=((cx-o.left)/W*2-1)*k.x, b=(1-(cy-o.top)/H*2)*k.y, d=[0,1,2].map(j=>f[j]+r[j]*a+u[j]*b), e=T.stops[place()].at, out=OUT.includes(place()); let best=null, bd=1e9;
  for(const n in T.items){ if(out!==OUTSIDE.has(n)&&n!=='doorway') continue; const B=T.items[n]; let lo=0, hi=1e9; for(let j=0;j<3;j++){ const w=max(B[j+3],.02), q=1/(d[j]||1e-9), s=(B[j]-w-e[j])*q, t=(B[j]+w-e[j])*q; lo=max(lo,min(s,t)); hi=min(hi,max(s,t)) } if(hi>lo&&lo<bd){ bd=lo; best=n } } return best }
function press(n){ if(!n) return; if(ITEMS[base(n)]) return open(base(n)); if(n==='doorway') return i?walkOut():step(1); if(n==='bell') return play('bell_open',.8); if(n==='card'||n==='welcome') return ask(); if(n.startsWith('board')) return leave(); if(n==='print') return remark('The secret ingredient is love'); if(!i) step(1) }
const walkOut=()=>{ if(i===1) step(-1) };

// ---- a closer look, and the order form
const ORDER=Object.keys(ITEMS), near=$('near'); let now=null;
const beside=d=>ORDER[(ORDER.indexOf(now)+d+ORDER.length)%ORDER.length];
function fill(n){ now=n; const [t,d]=ITEMS[n], im=$('near-pic'); im.src='/walk/c/'+n+'.webp'; im.alt=t+', up close'; $('near-name').textContent=t; $('near-desc').textContent=d; $('near-prev').lastElementChild.textContent=ITEMS[beside(-1)][0]; $('near-next').firstElementChild.textContent=ITEMS[beside(1)][0] }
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

// ---- begin
const got={}; function share(url,k){ got[url]=k; if(!entering()) return; const a=got[`/walk/${light}/enter.mp4`]||0, b=got[`/walk/${full}/enter.mp4`]||0; dispatchEvent(new CustomEvent('loading',{detail:{share:light===full?b:a*.15+b*.85,enough:a>=1||b>=1}})) }
new IntersectionObserver(([e])=>{ seen=e.intersectionRatio>.4; hush() },{threshold:[0,.4,.41]}).observe(root);
(async()=>{ await choose(); if(light!==full) for(const s of TOUR) if(s.film) fetchFilm(s.film,light); fetchFilm('enter',full); T=JSON.parse(await (await get('/walk/tour.json',()=>-20,true)).text()); setup(); fit(); new ResizeObserver(fit).observe(stage); [yaw,pitch]=facing('street'); root.dataset.at='street'; prepare(); addEventListener('entered',()=>pump()) })().catch(()=>{ next.hidden=true });
