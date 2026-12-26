// What's in the case. Each kind stands at its own depth; an arrow or a sideways swipe flies the camera on to the next one. Nothing runs while nothing moves.
import { FLY, TURN } from '../data/scenes.js';
import { arrive } from './film.js';
import { jump } from './page.js';
const root=document.querySelector('[data-fly]'), stage=root.querySelector('.fly__stage'), foot=root.querySelector('.fly__foot'), burst=root.querySelector('.fly__burst'), next=root.querySelector('[data-next]'), back=root.querySelector('[data-back]'), calm=matchMedia('(prefers-reduced-motion:reduce)').matches, {min,max,abs,round,ceil,sin,PI}=Math;
root.classList.add('fly--on'); const F=1000, GAP=2600, END=FLY.length-1;
const things=[...root.querySelectorAll('[data-group]')].flatMap((g,k)=>[{el:g.querySelector('[data-word]'),k,word:1,x:0,y:0,d0:0},...[...g.querySelectorAll('li')].map((el,n)=>({el,k,n,i:el.querySelector('i'),x:0,y:0,d0:0}))]);
const sheet=t=>{ if(t.i&&!t.i.style.backgroundImage) t.i.style.backgroundImage=`url(${t.i.dataset.sheet})` }, S=(a,b,x)=>{ x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x) };
let W=1, H=1, at=0, cam=-GAP*.62, vel=0, goal=0, started=false, drag=null, px=0, mx=0, going=false, was=0;

// the word on top, its bakes below in as few rows as let them be large
function fit(){ W=stage.clientWidth; H=stage.clientHeight; const top=W>860?64:58, low=H-foot.offsetHeight-(W>860?10:4), small=H<520;
  FLY.forEach((g,k)=>{ const mine=things.filter(t=>t.k===k), n=mine.length-1, wide=min(W*(W>H?.6:.9),(low-top)*(small?.2:.32)*3.71,1080), tall=wide/3.71, y0=top+tall*(small?.1:.92), room=low-y0, label=W>860?34:38; let best={size:0};
    for(let cols=1;cols<=n;cols++){ const rows=ceil(n/cols), cell=min(W*.94/cols,420), size=min(cell*.96,room/rows-label,360); if(size>best.size*1.04) best={size,cols,rows,cell} }
    const {size,cols,rows,cell}=best, line=size+label, y1=y0+(room-line*rows)/2; for(const t of mine){ if(t.word){ t.x=0; t.y=top+tall/2+(small?0:tall*.06)-H/2; t.el.style.setProperty('--wide',wide+'px'); continue } const r=t.n/cols|0, inRow=min(cols,n-r*cols), c=t.n%cols; t.x=(c-(inRow-1)/2)*min(cell,W*.94/max(inRow,1)); t.y=y1+line*(r+.5)-H/2+(rows===1?(t.n%2?.5:-.5)*min(26,(room-line)*.3):0); t.el.style.setProperty('--size',size+'px'); t.el.style.setProperty('--cell',cell+'px') } }); draw() }
function draw(){ const p=min(END,max(0,cam/GAP)), k=min(END,p|0), m=p-k, B=FLY[k+1], grow=B?min(1,max(0,(m-.06)/.66)):0; // the next colour bursts from behind its word
  paint(k,m>.42&&B?k+1:k); if(B){ if(burst.dataset.c!==B.color) burst.style.fill=burst.dataset.c=B.color; burst.style.transform=`scale(${(grow*grow*(.55+.5*grow)).toFixed(4)}) rotate(${(grow*70).toFixed(1)}deg)` } else burst.style.transform='scale(0)';
  for(const t of things){ const d=t.k*GAP-cam+t.d0, on=d<2300&&d>-620; if(d<GAP*1.4) sheet(t); const fade=on?S(2300,1200,d)*S(-600,-190,d):0; if(fade<.01){ if(t.on!==false){ t.on=false; t.el.style.visibility='hidden' } continue } if(t.on!==true){ t.on=true; t.el.style.visibility='visible' }
    const s=F/(F+d), X=t.x*s-px*26*(t.word?1.5:1)*s, Y=t.y*s, tilt=t.word?0:d*.007*(t.x>0?1:-1); t.el.style.transform=`translate(-50%,-50%) translate3d(${X.toFixed(1)}px,${Y.toFixed(1)}px,0) scale(${s.toFixed(4)}) rotate(${tilt.toFixed(2)}deg)`; t.el.style.opacity=fade.toFixed(3); t.el.style.zIndex=round(4000-d); t.el.inert=abs(d)>900;
    if(t.i){ const f=min(TURN.n-1,max(0,8-round(d/2300*8+px*1.4*(t.n%2?1:-1)))); if(f!==t.f){ t.f=f; t.i.style.backgroundPosition=`${f%TURN.cols/(TURN.cols-1)*100}% ${(f/TURN.cols|0)/(TURN.rows-1)*100}%` } } } }
let shown='', toned=''; function paint(k,over){ const c=FLY[k].color, t=FLY[over]; if(shown!==c){ shown=c; root.style.setProperty('--edge',c) } if(toned!==t.color){ toned=t.color; root.dataset.tone=t.tone; root.dataset.under=t.color; dispatchEvent(new Event('tone')) } }
function tick(now){ let dt=min(40,now-was)/1000; was=now; const w=2*PI/.92; // a spring without bounce: it keeps its speed when you change your mind
  if(!drag) for(let n=0;n<4;n++){ const h=dt/4; vel+=(-w*w*(cam-goal)-2*w*vel)*h; cam+=vel*h } px+=(mx-px)*(1-Math.exp(-dt*5)); draw();
  if(!drag&&abs(cam-goal)<.6&&abs(vel)<4&&abs(mx-px)<.004){ cam=goal; vel=0; px=mx; draw(); going=false } else requestAnimationFrame(tick) }
function run(){ if(going||!started) return; going=true; was=performance.now(); requestAnimationFrame(tick) }
function go(k,keep){ at=min(END,max(0,k)); goal=at*GAP; const last=at===END; next.firstElementChild.textContent=last?'The full list':FLY[at+1].word; next.style.setProperty('--turn',last?'90deg':'0deg'); back.hidden=!at; if(at) back.lastElementChild.textContent=FLY[at-1].word; if(calm){ cam=goal; draw() } else run() }
next.onclick=()=>at===END?jump('list'):go(at+1); back.onclick=()=>go(at-1);
let seen=false; new IntersectionObserver(([e])=>seen=e.intersectionRatio>.6,{threshold:[.59,.61]}).observe(stage);
addEventListener('keydown',e=>{ const d={ArrowRight:1,ArrowLeft:-1}[e.key]; if(!d||!seen||e.altKey||e.ctrlKey||e.metaKey||document.querySelector('dialog[open]')||e.target.closest('input,select,textarea,[role=tablist]')) return; e.preventDefault(); go(at+d) });
// a sideways swipe takes the camera along and throws it on
const PULL=()=>GAP/(W*.9); stage.addEventListener('pointerdown',e=>{ if(e.button||!started) return; drag=null; const x0=e.clientX, y0=e.clientY, c0=cam, trail=[]; let far=false;
  const move=v=>{ if(v.pointerId!==e.pointerId) return; const dx=v.clientX-x0; if(!far){ if(abs(dx)<10||abs(dx)<abs(v.clientY-y0)) return; far=true; drag=1; vel=0; stage.setPointerCapture(e.pointerId); run() } let c=c0-dx*PULL(); if(c<0) c*=.35; if(c>END*GAP) c=END*GAP+(c-END*GAP)*.35; cam=c; trail.push([v.timeStamp,c]); if(trail.length>6) trail.shift() };
  const up=v=>{ if(v.pointerId!==e.pointerId) return; stage.removeEventListener('pointermove',move); for(const n of ['pointerup','pointercancel']) stage.removeEventListener(n,up); if(!far) return; drag=null; const [a]=trail, b=trail.at(-1), s=b&&v.timeStamp-b[0]<80&&b[0]>a[0]?(b[1]-a[1])/(b[0]-a[0])*1000:0; vel=max(-9000,min(9000,s)); const to=round((cam+s*.28)/GAP); go(max(at-1,min(at+1,to))); run(); stage.addEventListener('click',x=>{ x.stopPropagation(); x.preventDefault() },{capture:true,once:true}); setTimeout(()=>stage.dispatchEvent(new Event('click')),0) };
  stage.addEventListener('pointermove',move); for(const n of ['pointerup','pointercancel']) stage.addEventListener(n,up) });
if(!calm&&matchMedia('(hover:hover)').matches) stage.addEventListener('pointermove',e=>{ if(e.pointerType==='mouse'&&!drag){ mx=e.clientX/W*2-1; run() } });
new ResizeObserver(fit).observe(stage); fit(); document.fonts?.ready.then(fit);
arrive(stage,()=>things.filter(t=>t.k<2).forEach(sheet),()=>{ started=true; if(calm){ cam=0; draw() } go(0) },.4);
