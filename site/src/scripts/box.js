// When you get here the cake is lowered into its box, the lid folds and the ribbon ties itself, while the three steps light up in turn.
import { gsap } from 'gsap';
import { arrive, film } from './film.js';
import { FRAMES } from '../data/scenes.js';
const root=document.querySelector('[data-box]');
if(root&&!matchMedia('(prefers-reduced-motion:reduce)').matches){ root.classList.add('box--on'); const cv=root.querySelector('.box__film'), F=film(cv,'box',FRAMES.box), o={f:0}, steps=root.querySelectorAll('.box__steps li');
  const tl=gsap.timeline({paused:true}).fromTo(cv,{yPercent:-14,rotate:-4,autoAlpha:0},{yPercent:0,rotate:0,autoAlpha:1,duration:.9,ease:'expo.out'},0).to(o,{f:FRAMES.box-1,duration:3.2,ease:'sine.inOut',onUpdate:()=>F.to(o.f)},.15).fromTo(steps,{opacity:.38,x:-14},{opacity:1,x:0,duration:.7,stagger:1,ease:'expo.out'},.5);
  arrive(root,()=>{ F.load(); F.to(0) },async()=>{ await Promise.race([F.ready,new Promise(r=>setTimeout(r,2500))]); tl.play() },.5); addEventListener('spare',()=>setTimeout(()=>F.load(),2500),{once:true}) }
