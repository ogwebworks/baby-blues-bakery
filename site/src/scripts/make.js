// The cake that puts itself together when you get here. The finished cake moves into the designer, and the order card swings in beside it.
import { gsap } from 'gsap';
import { arrive, film } from './film.js';
import { FRAMES, TURN } from '../data/scenes.js';
const make=document.querySelector('[data-make]'), $=s=>make.querySelector(s), calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
if(make&&!calm){
  make.classList.add('make--on','make--building');
  const studio=$('.studio'), cv=$('.studio__film'), rig=$('.studio__rig'), side=$('.studio__side'), F=film(cv,'cake',FRAMES.cake), wide=()=>innerWidth>960;
  // where the film canvas sits in the designer, measured without any transform on it
  const seat=()=>{ const v=$('.studio__view'), s=studio.getBoundingClientRect(), b=v.getBoundingClientRect(); return {x:b.left-s.left+b.width/2,y:b.top-s.top+b.height/2,w:cv.offsetWidth} };
  const big=()=>wide()?Math.min(innerHeight*.95,innerWidth*.7):Math.min(innerHeight*.62,innerWidth*1.16), off={x:()=>innerWidth/2-seat().x,y:()=>innerHeight*(wide()?.525:.49)-seat().y,s:()=>big()/seat().w};
  let tl=null, over=false;
  function build(){ const reel={f:0}, step=()=>F.to(reel.f); tl=gsap.timeline({paused:true,defaults:{ease:'none'},onComplete:done});
    tl.fromTo(rig,{x:off.x,y:off.y,scale:off.s},{x:off.x,y:off.y,scale:off.s,duration:60},0).to(reel,{f:FRAMES.cake-1,duration:70,ease:'sine.inOut',onUpdate:step},0)
      .fromTo('.layers__big span:first-child',{xPercent:-70,rotate:-9,autoAlpha:0},{xPercent:0,rotate:0,autoAlpha:1,duration:16,ease:'expo.out'},1).fromTo('.layers__big span:last-child',{xPercent:70,rotate:9,autoAlpha:0},{xPercent:0,rotate:0,autoAlpha:1,duration:16,ease:'expo.out'},4)
      .to('.layers__big span:first-child',{xPercent:()=>wide()?-115:-190,rotate:7,duration:11,ease:'power3.in'},50).to('.layers__big span:last-child',{xPercent:()=>wide()?115:190,rotate:-7,duration:11,ease:'power3.in'},50);
    make.querySelectorAll('.berry').forEach((b,i)=>{ const z=+b.dataset.z, o={k:0}; tl.fromTo(b,{y:()=>innerHeight*.75*z,rotate:-40+i*30},{y:()=>-innerHeight*1.05*z,rotate:60-i*50,duration:74,ease:'sine.inOut'},0).to(o,{k:TURN.n-1,duration:74,onUpdate(){ const f=Math.round(o.k); b.style.backgroundPosition=`${f%TURN.cols/(TURN.cols-1)*100}% ${Math.floor(f/TURN.cols)/(TURN.rows-1)*100}%` }},0) });
    tl.to(rig,{x:0,y:0,scale:1,duration:26,ease:'expo.inOut'},58)
      .fromTo(side,{x:()=>wide()?innerWidth*.46:0,y:()=>wide()?60:innerHeight*.95,rotateY:()=>wide()?-46:0,rotateZ:()=>wide()?5:0,transformPerspective:1300,transformOrigin:'0% 50%'},{x:0,y:0,rotateY:0,rotateZ:0,duration:30,ease:'expo.out'},70);
    tl.timeScale(tl.duration()/4.6) }
  function done(){ if(over) return; over=true; make.classList.remove('make--building'); gsap.to(cv,{autoAlpha:0,duration:.25,delay:.08}); gsap.set([rig,side],{clearProps:'transform,willChange'}); make.classList.add('make--done') } // the real designer takes over from the film: both show the same cake
  build(); let waiting=true, was=innerWidth; addEventListener('resize',()=>{ if(over||innerWidth===was) return; was=innerWidth; if(waiting){ tl.revert(); build() } else { tl.progress(1); done() } }); // a phone's address bar folding away changes the height only: carry on
  arrive(make,()=>{ F.load(); F.to(0) },async()=>{ await Promise.race([F.ready,new Promise(r=>setTimeout(r,2500))]); if(over) return; waiting=false; tl.play() }); addEventListener('spare',()=>F.load(),{once:true}); // the tour is in, so get this ready too
  // in a hurry: a press or a key brings the designer at once
  const now=()=>{ if(!over){ waiting=false; tl.timeScale(tl.timeScale()*3.5).play() } }; studio.addEventListener('pointerdown',now); side.addEventListener('focusin',()=>{ if(!over){ waiting=false; tl.progress(1); done() } });
  // the cake leans a little towards the pointer
  if(matchMedia('(hover:hover)').matches){ const cake=$('.studio__cake'), rx=gsap.quickTo(cake,'rotationX',{duration:.9,ease:'power3'}), ry=gsap.quickTo(cake,'rotationY',{duration:.9,ease:'power3'}); studio.addEventListener('pointermove',e=>{ if(!over) return; ry((e.clientX/innerWidth-.4)*13); rx((.5-e.clientY/innerHeight)*7) }) }
}
