// The cake that puts itself together: scrolling turns the film, the finished cake moves into the designer, and the order card swings in beside it.
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { film } from './film.js';
import { FRAMES, TURN } from '../data/scenes.js';
import { jump } from './page.js';
gsap.registerPlugin(ScrollTrigger); ScrollTrigger.config({ignoreMobileResize:true});
const make=document.querySelector('[data-make]'), $=s=>make.querySelector(s), calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
if(make&&!calm){
  make.classList.add('make--on','make--building');
  const run=$('.make__run'), at=$('.make__at'), studio=$('.studio'), cv=$('.studio__film'), rig=$('.studio__rig'), side=$('.studio__side'), F=film(cv,'cake',FRAMES.cake), wide=()=>innerWidth>960;
  const place=()=>{ at.style.top=run.offsetHeight+'px' }; place(); new ResizeObserver(place).observe(run);
  // where the film canvas sits in the designer, measured without any transform on it
  const seat=()=>{ const v=$('.studio__view'), s=studio.getBoundingClientRect(), b=v.getBoundingClientRect(); return {x:b.left-s.left+b.width/2,y:b.top-s.top+b.height/2,w:cv.offsetWidth} };
  const big=()=>wide()?Math.min(innerHeight*.95,innerWidth*.7):Math.min(innerHeight*.62,innerWidth*1.16), off={x:()=>innerWidth/2-seat().x,y:()=>innerHeight*(wide()?.525:.49)-seat().y,s:()=>big()/seat().w};
  const reel={f:0}, berries=[...make.querySelectorAll('.berry')];
  const tl=gsap.timeline({defaults:{ease:'none'},scrollTrigger:{trigger:make,start:'top 92%',end:()=>'+='+(run.offsetHeight+innerHeight*.92),scrub:.7,invalidateOnRefresh:true}});
  const step=()=>F.to(reel.f);
  tl.fromTo(rig,{x:off.x,y:off.y,scale:off.s},{x:off.x,y:off.y,scale:off.s,duration:60},0)
    .to(reel,{f:22,duration:22,onUpdate:step},0).to(reel,{f:40,duration:22,onUpdate:step},22).to(reel,{f:FRAMES.cake-1,duration:36,onUpdate:step},44)
    .fromTo('.layers__big span:first-child',{xPercent:-70,rotate:-9},{xPercent:0,rotate:0,duration:22,ease:'power2.out'},2).fromTo('.layers__big span:last-child',{xPercent:70,rotate:9},{xPercent:0,rotate:0,duration:22,ease:'power2.out'},2)
    .to('.layers__big span:first-child',{xPercent:()=>wide()?-115:-190,rotate:7,duration:13,ease:'power2.in'},21).to('.layers__big span:last-child',{xPercent:()=>wide()?115:190,rotate:-7,duration:13,ease:'power2.in'},21);
  $('.layers__notes').querySelectorAll('li').forEach((li,i)=>{ const t=31+(4-i)*1.3; tl.fromTo(li,{autoAlpha:0,scaleX:.2,y:18},{autoAlpha:1,scaleX:1,y:0,duration:5,ease:'power3.out'},t).to(li,{autoAlpha:0,y:-34,duration:4,ease:'power2.in'},45+(4-i)*1.1) });
  berries.forEach((b,i)=>{ const z=+b.dataset.z, o={k:0}; tl.fromTo(b,{y:()=>innerHeight*.75*z,rotate:-40+i*30},{y:()=>-innerHeight*1.05*z,rotate:60-i*50,duration:70},0).to(o,{k:TURN.n-1,duration:70,onUpdate(){ const f=Math.round(o.k); b.style.backgroundPosition=`${f%TURN.cols/(TURN.cols-1)*100}% ${Math.floor(f/TURN.cols)/(TURN.rows-1)*100}%` }},0) });
  tl.to(rig,{x:0,y:0,scale:1,duration:28,ease:'power2.inOut'},63)
    .fromTo(side,{x:()=>wide()?innerWidth*.46:0,y:()=>wide()?60:innerHeight*.95,rotateY:()=>wide()?-46:0,rotateZ:()=>wide()?5:0,transformPerspective:1300,transformOrigin:'0% 50%'},{x:0,y:0,rotateY:0,rotateZ:0,duration:24,ease:'power3.out'},74)
    .to({},{duration:2},98);
  // the real designer takes over from the film once both show the same cake
  const over=()=>{ const p=tl.progress(); make.classList.toggle('make--building',p<.8); gsap.set(cv,{autoAlpha:p<.8?1:Math.max(0,1-(p-.8)/.025)}) }; tl.eventCallback('onUpdate',over);
  new IntersectionObserver(([e],o)=>{ if(e.isIntersecting){ o.disconnect(); F.load(); step() } },{rootMargin:'-2% 0px'}).observe(make); addEventListener('near',()=>F.load(),{once:true}); // the opening is all in, so get this ready too
  side.addEventListener('focusin',()=>{ if(tl.progress()<.9) jump('design') });
  // the cake leans a little towards the pointer
  if(matchMedia('(hover:hover)').matches){ const cake=$('.studio__cake'), rx=gsap.quickTo(cake,'rotationX',{duration:.9,ease:'power3'}), ry=gsap.quickTo(cake,'rotationY',{duration:.9,ease:'power3'}); studio.addEventListener('pointermove',e=>{ ry((e.clientX/innerWidth-.4)*13); rx((.5-e.clientY/innerHeight)*7) }) }
}
