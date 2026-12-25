// Flying through the pastries. Everything sits at a depth; scrolling moves the camera forward, and each piece turns as it goes by.
import { FLY, TURN } from '../data/scenes.js';
const root=document.querySelector('[data-fly]'), stage=root.querySelector('.fly__stage'), calm=matchMedia('(prefers-reduced-motion:reduce)').matches, {min,max,sin,cos,exp,abs,round}=Math, sheet=i=>{ if(!i.style.backgroundImage) i.style.backgroundImage=`url(${i.dataset.sheet})` };
if(calm){ new IntersectionObserver(([e],o)=>{ if(e.isIntersecting){ o.disconnect(); root.querySelectorAll('[data-sheet]').forEach(sheet) } },{rootMargin:'100% 0px'}).observe(root) }
else{
  root.classList.add('fly--on'); const F=1000, things=[], marks=[], burst=root.querySelector('.fly__burst'); let z=1550;
  things.push({el:root.querySelector('[data-title]'),z:300,x:0,y:0,word:1});
    FLY.forEach((g,i)=>{ z+=700; marks.push({z,c:g.color,tone:g.tone}); things.push({el:root.querySelector(`[data-word="${i}"]`),z,x:0,y:0,word:1}); z+=650;
    root.querySelectorAll(`[data-fly-item="${i}"]`).forEach((el,k)=>{ const a=k*2.4+i*1.1+.5; things.push({el,b:el.firstElementChild,i:el.querySelector('i'),z,a,x:cos(a),y:sin(a),f:-1,seed:k*1.7+i}); z+=430 }) });
  const END=z-250; let W=1,H=1,cam=0,mx=0,my=0,px=0,py=0,on=false,was=0,start=true;
  const fit=()=>{ W=stage.clientWidth; H=stage.clientHeight }; new ResizeObserver(fit).observe(stage); fit();
  const goal=()=>{ const r=root.getBoundingClientRect(); return -900+(END+900)*min(1,max(0,(H*.35-r.top)/(root.offsetHeight-H*.75))) };
  const show=(t,v)=>{ if(t.on!==v){ t.on=v; t.el.style.visibility=v?'visible':'hidden' } }, S=(a,b,x)=>{ x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x) };
  function tick(now){ if(!on) return; const dt=min(80,now-was); was=now; const g=goal(); cam=start?g:cam+(g-cam)*(1-exp(-dt/110)); start=false; px+=(mx-px)*(1-exp(-dt/220)); py+=(my-py)*(1-exp(-dt/220));
    // the next color bursts from behind its word, and the word flies out of it
    let k=0; while(k<marks.length-1&&cam>marks[k+1].z-1150) k++; const A=marks[k], B=marks[k+1], m=B?max(0,min(1,(cam-B.z+2650)/1500)):0, set=(e,p,v)=>{ if(e.dataset[p]!==v){ e.dataset[p]=v; return true } }; if(set(stage,'c',A.c)) stage.style.backgroundColor=A.c; if(B&&set(burst,'c',B.c)) burst.style.fill=B.c; burst.style.transform=`scale(${(m*m*(.6+.4*m)).toFixed(4)}) rotate(${(m*70).toFixed(1)}deg)`; const tn=m>.72?B.tone:A.tone; if(set(root,'tone',tn)) dispatchEvent(new Event('tone'));
    const tall=W<H, ax=W*(tall?.34:.31), ay=H*(tall?.4:.27);
    for(const t of things){ const d=t.z-cam; if(d>4200||d<-640){ show(t,false); continue } if(t.i&&d<6500) sheet(t.i);
      const s=F/(F+d), fade=t.word?S(2100,1300,d)*S(-560,-240,d):S(4100,2500,d)*S(-600,-330,d); if(fade<=.01){ show(t,false); continue } show(t,true);
      const bob=t.word?0:sin(now/1700+t.seed)*12, X=(t.x*ax-px*46)*s, Y=(t.y*ay+bob-py*34)*s, tilt=t.word?`rotateX(${(d/F*16).toFixed(2)}deg) rotateY(${(px*5).toFixed(2)}deg)`:`rotate(${(sin(t.seed*3)*10+d*.006*(t.x>0?1:-1)).toFixed(2)}deg)`;
      t.el.style.transform=`translate(-50%,-50%) translate(${X.toFixed(1)}px,${Y.toFixed(1)}px) perspective(1200px) scale(${s.toFixed(4)}) ${tilt}`; t.el.style.opacity=fade.toFixed(3); t.el.style.zIndex=round(9000-d);
      if(t.i){ const f=min(TURN.n-1,max(0,round((1-(d+350)/2700)*(TURN.n-1)+px*1.6))); if(f!==t.f){ t.f=f; t.i.style.backgroundPosition=`${f%TURN.cols/(TURN.cols-1)*100}% ${(f/TURN.cols|0)/(TURN.rows-1)*100}%` }
        const L=S(tall?950:1500,tall?600:1000,d)*S(-420,-230,d); if(L>0) t.b.style.setProperty('--k',max(1,min(tall?1.3:2,.95/s)).toFixed(3)); if(abs(L-(t.l??-1))>.02){ t.l=L; t.b.style.setProperty('--label',L.toFixed(2)); t.b.style.pointerEvents=L>.4?'':'none' } } }
    requestAnimationFrame(tick) }
  new IntersectionObserver(([e])=>{ const v=e.isIntersecting; if(v&&!on){ on=true; was=performance.now(); start=true; requestAnimationFrame(tick) } else if(!v) on=false }).observe(root);
  new IntersectionObserver(([e],o)=>{ if(e.isIntersecting){ o.disconnect(); things.slice(0,9).forEach(t=>t.i&&sheet(t.i)) } },{rootMargin:'200% 0px'}).observe(root);
  if(matchMedia('(hover:hover)').matches) stage.addEventListener('pointermove',e=>{ mx=e.clientX/W*2-1; my=e.clientY/H*2-1 });
}
