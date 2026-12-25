// Runs the way in: icing level follows the real loading, then the eye wakes and the view goes through its pupil into the street.
import { rig } from './rig.js';
import { IRIS } from '../data/mark.js';
const root=document.documentElement, box=document.getElementById('intro');
if(root.classList.contains('intro')) enter(); 
function enter(){
  const $=s=>box.querySelector(s), eye=$('[data-eye]'), sign=$('.intro__sign'), lash=$('.intro__big'), word=$('.intro__word'), shop=$('.intro__shop'), rim=$('.intro__rim'), R=rig(eye), {min,max,exp,pow,hypot,sin,PI}=Math, clamp=(v,a=0,b=1)=>min(b,max(a,v));
  const born=performance.now(), LEAST=1400, MOST=3200, BIG=2.6; let loaded=0, enough=false, level=0, open=0, vel=0, want=0, lx=0, ly=8, tx=0, ty=8, wide=27, twide=27, woke=0, hurry=false, last=born, geo=null, trip=0, gone=false;
  root.dataset.entering=''; scrollTo(0,0); R.lids(0); R.look(0,8);
  addEventListener('loading',e=>{ loaded=e.detail.share; enough=e.detail.enough });
  // scrolling or tapping means "let me in": go as soon as the first stretch is there
  const hold=e=>{ if(e.cancelable) e.preventDefault(); hurry=true }, keys=e=>{ if(e.key==='Tab') hurry=true; else if(/^(Arrow|Page|Home|End|Enter|Escape| )/.test(e.key)) hold(e) };
  for(const e of ['wheel','touchmove','pointerdown']) addEventListener(e,hold,{passive:false}); addEventListener('keydown',keys);
  function measure(){ const m=eye.getScreenCTM(), p=new DOMPoint(IRIS.x,IRIS.y).matrixTransform(m), W=box.clientWidth, H=box.clientHeight, r0=36*m.a, ox=(IRIS.x+108)/618*lash.offsetWidth, oy=(IRIS.y+84)/316*lash.offsetHeight; lash.style.transformOrigin=`${ox}px ${oy}px`; return {x:p.x,y:p.y,W,H,r0,r1:hypot(W,H)/2*1.04,ox:ox*(1-1/BIG),oy:oy*(1-1/BIG)} }
  function frame(t){ if(gone) return; const dt=min(50,t-last)/1000, age=t-born; last=t;
    // icing: never ahead of what has loaded, and always a little alive
    const goal=woke?1:min(1,loaded/.9)*.9+.06*(1-exp(-age/900)); level+=(goal-level)*(1-exp(-dt*(woke?9:5))); word.style.setProperty('--full',level.toFixed(4));
    if(!woke){ const doze=age/1000; want=doze>1.1&&doze%2.6<.75?.2:0; tx=want?(doze%5.2<2.6?-46:46):0; // peeks while it waits
      if((age>LEAST&&(loaded>=.999||(loaded>.89&&age>2000)))||(enough&&(hurry&&age>700||age>MOST))||age>9500){ woke=t; want=1.03; tx=0; ty=30 } }
    const k=want<open?520:260; vel+=((want-open)*k-vel*2*Math.sqrt(k)*.8)*dt; open+=vel*dt; R.lids(clamp(open,0,1.05));
    const s=woke?t-woke:0;
    if(woke){ if(s>330){ ty=0 } if(s>560&&s<650&&!hurry) want=0; else if(s>=650) want=1.03; if(s>(hurry?300:760)) twide=36 }
    const q=1-exp(-dt*11); lx+=(tx-lx)*q; ly+=(ty-ly)*q; wide+=(twide-wide)*q; R.look(lx,ly); R.pupil(wide);
    if(s>(hurry?360:900)||trip) through(trip+=dt/(hurry?.95:1.4)); if(gone) return; requestAnimationFrame(frame) }
  // the zoom grows by the same factor each moment, so it feels like moving forward at a steady speed
  function through(k){ if(!geo){ geo=measure(); for(const e of [shop,rim]) e.style.visibility='visible' } const {x,y,W,H,r0,r1,ox,oy}=geo, u=clamp(k), e=u<.12?-1.6*u*(.12-u)*4:pow((u-.12)/.88,2)*(3-2*(u-.12)/.88), Z=pow(r1/r0,e), r=r0*Z, move=clamp(e*1.25), cx=x+(W/2-x)*move, cy=y+(H/2-y)*move;
    lash.style.transform=`translate(${cx-x-ox}px,${cy-y-oy}px) scale(${Z/BIG})`; word.style.transform=`translateY(${e*H*1.1}px) scale(${1+e*1.6})`; word.style.opacity=1-clamp(e*3.4);
    const fill=r/(min(W,H)/2)*1.04, over=1.1, z=fill<over?fill:over-(over-1)*clamp((e-geo.at)/(1-geo.at)); if(fill<over) geo.at=e; const grow=fill<over?fill:z;
    shop.style.transform=`translate(${cx-W/2}px,${cy-H/2}px) scale(${grow})`; shop.style.clipPath=`circle(${r/grow}px at 50% 50%)`; shop.style.opacity=clamp(u*9);
    rim.style.transform=`translate(${cx}px,${cy}px) scale(${r/99})`; rim.style.opacity=clamp(u*9)*(1-clamp((e-.55)*2.6));
    if(u>=1) done() }
  function done(){ gone=true; for(const e of ['wheel','touchmove','pointerdown']) removeEventListener(e,hold); removeEventListener('keydown',keys); try{ sessionStorage.setItem('been-in','1') }catch(e){} history.scrollRestoration='auto';
    box.style.background='none'; sign.remove(); rim.remove(); box.style.pointerEvents='none'; box.animate({opacity:[1,0]},{duration:450,easing:'ease-out'}).finished.finally(()=>box.remove()); root.classList.remove('intro'); box.style.display='block'; dispatchEvent(new Event('entered')) }
  requestAnimationFrame(frame) }
