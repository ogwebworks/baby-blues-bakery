// The sign's eye: opens as you reach it, looks where you point, blinks now and then.
import { rig } from './rig.js';
const here=document.querySelector('[data-eye="eye"]'); if(here&&!matchMedia('(prefers-reduced-motion:reduce)').matches) live(here);
/** Brings one drawing of the eye to life. It stays shut until `ready` */
export function live(eye,ready=Promise.resolve()){
  const {lids,look:turn,pupil}=rig(eye);
  let open=0, want=0, vel=0, x=0, y=0, tx=0, ty=0, wide=1, twide=1, on=false, last=0, next=0, idle=0, shut=0;
  function look(cx,cy,reach){ const b=eye.getBoundingClientRect(), dx=cx-(b.left+b.width*.5), dy=cy-(b.top+b.height*.58), n=Math.hypot(dx,dy)||1, r=Math.min(1,n/(b.width*reach)); tx=dx/n*r*78; ty=dy/n*r*30; twide=1+.24*Math.max(0,1-n/(b.width*.55)); idle=performance.now() }
  function frame(t){ if(!on) return; const dt=Math.min(40,t-last)/1000; last=t;
    if(t-idle>5200){ idle=t-1900-Math.random()*1500; const g=[[0,0],[-52,6],[48,-4],[0,18],[-30,-12]][Math.random()*5|0]; tx=g[0]; ty=g[1]; twide=1 } // nobody pointing: look about
    if(t>next&&want){ shut=t+90; next=t+3200+Math.random()*4200 }
    const goal=t<shut?0:want, k=goal<open?620:210; vel+=((goal-open)*k-vel*2*Math.sqrt(k)*.86)*dt; open+=vel*dt; lids(Math.max(0,Math.min(1.03,open)));
    const q=1-Math.exp(-dt*9); x+=(tx-x)*q; y+=(ty-y)*q; wide+=(twide-wide)*q*.6; turn(x,y); pupil(27*wide); requestAnimationFrame(frame) }
  lids(0);
  new IntersectionObserver(([e])=>{ const was=on; on=e.isIntersecting; if(on&&!was){ last=performance.now(); idle=last; next=last+2600; requestAnimationFrame(frame) } }).observe(eye);
  new IntersectionObserver(([e],o)=>{ if(e.isIntersecting){ o.disconnect(); ready.then(()=>want=1) } },{threshold:.55}).observe(eye);
  addEventListener('pointermove',e=>{ if(on) look(e.clientX,e.clientY,1.1) },{passive:true}); addEventListener('pointerdown',e=>{ if(on) look(e.clientX,e.clientY,1.1) },{passive:true});
  eye.addEventListener('click',()=>{ shut=performance.now()+260 }); // a wink back
}
