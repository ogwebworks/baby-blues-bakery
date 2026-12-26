// Scrolling lowers the cake into its box, folds the lid and ties the ribbon.
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { film } from './film.js';
import { FRAMES } from '../data/scenes.js';
gsap.registerPlugin(ScrollTrigger);
const root=document.querySelector('[data-box]');
if(root&&!matchMedia('(prefers-reduced-motion:reduce)').matches){ root.classList.add('box--on'); const cv=root.querySelector('.box__film'), F=film(cv,'box',FRAMES.box), o={f:0}, steps=[...root.querySelectorAll('.box__steps li')], ask=root.querySelector('.box__ask');
  const tl=gsap.timeline({defaults:{ease:'none'},scrollTrigger:{trigger:root,start:'top 60%',end:'bottom bottom',scrub:.7}});
  tl.to(o,{f:FRAMES.box-1,duration:88,onUpdate:()=>F.to(o.f)},0).fromTo(cv,{yPercent:24,rotate:-5},{yPercent:0,rotate:0,duration:24,ease:'power2.out'},0);
  steps.forEach((s,i)=>{ const t=8+i*24; tl.fromTo(s,{autoAlpha:0,y:110,rotate:4},{autoAlpha:1,y:0,rotate:0,duration:8,ease:'power3.out'},t).to(s,{autoAlpha:0,y:-90,rotate:-3,duration:6,ease:'power2.in'},t+19) });
  tl.fromTo(ask,{autoAlpha:0,y:120},{autoAlpha:1,y:0,duration:11,ease:'power3.out'},80).to({},{duration:7},93);
  new IntersectionObserver(([e],q)=>{ if(e.isIntersecting){ q.disconnect(); F.load(); F.to(0) } },{rootMargin:'250% 0px'}).observe(root); addEventListener('spare',()=>setTimeout(()=>F.load(),2500),{once:true});
  ask.addEventListener('focusin',()=>{ if(tl.progress()<.9) scrollTo({top:root.offsetTop+root.offsetHeight-innerHeight,behavior:'instant'}) }) }
