// The sign's eye: opens as you reach it, looks where you point, blinks now and then.
import { IRIS, almond, lashes, lid, line, skin } from '../data/mark.js';
const eye=document.querySelector('[data-eye]');
if(eye&&!matchMedia('(prefers-reduced-motion:reduce)').matches){
  const $=s=>eye.querySelector(s), A=$('[data-almond]'), L=[...eye.querySelectorAll('[data-lidline]')], S=$('[data-skin]'), H=$('[data-lashes]'), I=$('[data-iris]'), P=$('[data-pupil]'), G=$('[data-shine]');
  let open=0, want=0, vel=0, drawn=-1, x=0, y=0, tx=0, ty=0, wide=1, twide=1, on=false, last=0, next=0, idle=0, shut=0;
  function lids(k){ if(Math.abs(k-drawn)<.002) return; drawn=k; const p=lid(k), d=line(p); A.setAttribute('d',almond(p)); for(const l of L) l.setAttribute('d',d); S.setAttribute('d',k>.985?'':skin(p)); H.setAttribute('d',lashes(p,38,46,-1,7,-.55+1.55*k)) }
  function look(cx,cy,reach){ const b=eye.getBoundingClientRect(), dx=cx-(b.left+b.width*.5), dy=cy-(b.top+b.height*.58), n=Math.hypot(dx,dy)||1, r=Math.min(1,n/(b.width*reach)); tx=dx/n*r*78; ty=dy/n*r*30; twide=1+.24*Math.max(0,1-n/(b.width*.55)); idle=performance.now() }
  function frame(t){ if(!on) return; const dt=Math.min(40,t-last)/1000; last=t;
    if(t-idle>5200){ idle=t-1900-Math.random()*1500; const g=[[0,0],[-52,6],[48,-4],[0,18],[-30,-12]][Math.random()*5|0]; tx=g[0]; ty=g[1]; twide=1 } // nobody pointing: look about
    if(t>next&&want){ shut=t+90; next=t+3200+Math.random()*4200 }
    const goal=t<shut?0:want, k=goal<open?620:210; vel+=((goal-open)*k-vel*2*Math.sqrt(k)*.86)*dt; open+=vel*dt; lids(Math.max(0,Math.min(1.03,open)));
    const q=1-Math.exp(-dt*9); x+=(tx-x)*q; y+=(ty-y)*q; wide+=(twide-wide)*q*.6; I.setAttribute('transform',`translate(${(IRIS.x+x).toFixed(2)} ${(IRIS.y+y).toFixed(2)})`); G.setAttribute('transform',`translate(${(x*.86).toFixed(2)} ${(y*.86).toFixed(2)})`); P.setAttribute('r',(27*wide).toFixed(2)); requestAnimationFrame(frame) }
  lids(0);
  new IntersectionObserver(([e])=>{ const was=on; on=e.isIntersecting; if(on&&!was){ last=performance.now(); idle=last; next=last+2600; requestAnimationFrame(frame) } }).observe(eye);
  new IntersectionObserver(([e])=>{ if(e.isIntersecting) want=1 },{threshold:.55}).observe(eye);
  addEventListener('pointermove',e=>{ if(on) look(e.clientX,e.clientY,1.1) },{passive:true}); addEventListener('pointerdown',e=>{ if(on) look(e.clientX,e.clientY,1.1) },{passive:true});
  eye.addEventListener('click',()=>{ shut=performance.now()+260 }); // a wink back
}
