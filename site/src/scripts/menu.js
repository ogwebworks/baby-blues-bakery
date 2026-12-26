// The menu: bakes turn as they pass, or under the pointer, and the bar shows which kind you are looking at.
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { TURN } from '../data/scenes.js';
gsap.registerPlugin(ScrollTrigger); ScrollTrigger.config({ignoreMobileResize:true});
const root=document.querySelector('[data-menu]'), calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
if(root){ const bar=root.querySelector('.menu__tabs ul'), tabs=[...bar.querySelectorAll('a')], bands=tabs.map(a=>document.getElementById(a.hash.slice(1)));
  // which kind is on screen
  let now=null; const at=k=>{ if(now===k) return; now=k; tabs.forEach((a,j)=>j===k?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current')); const a=tabs[k], x=a.offsetLeft-(bar.clientWidth-a.offsetWidth)/2; bar.scrollTo({left:x,behavior:calm?'instant':'smooth'}) };
  const io=new IntersectionObserver(es=>{ for(const e of es) if(e.isIntersecting) at(bands.indexOf(e.target)) },{rootMargin:'-42% 0px -57% 0px'}); bands.forEach(b=>io.observe(b)); at(0);
  // the pictures turn with the page. Only the ones on screen are touched, and only when their next picture is due
  const rows=[...root.querySelectorAll('.row')].map(el=>({el,img:el.querySelector('img'),y:0,h:1,f:-1,spin:null})), live=new Set();
  const show=(r,f)=>{ if(r.f===f) return; r.f=f; r.img.style.transform=`translate(${-25*(f%TURN.cols)}%,${-100/TURN.rows*Math.floor(f/TURN.cols)}%)` };
  if(!calm){ const measure=()=>{ const s=scrollY; for(const r of rows){ const b=r.el.getBoundingClientRect(); r.y=b.top+s; r.h=b.height } }, turn=()=>{ const s=scrollY, H=innerHeight; for(const r of live) if(!r.spin) show(r,Math.min(TURN.n-1,Math.max(0,Math.round((1-(r.y+r.h/2-s)/H)*(TURN.n-1))))) };
    let q=0; const ask=()=>{ q||=requestAnimationFrame(()=>{ q=0; if(live.size) turn() }) }; addEventListener('scroll',ask,{passive:true}); new ResizeObserver(()=>{ measure(); ask() }).observe(document.body);
    const near=new IntersectionObserver(es=>{ for(const e of es){ const r=rows.find(r=>r.el===e.target); e.isIntersecting?live.add(r):live.delete(r) } ask() },{rootMargin:'10% 0px'}); rows.forEach(r=>near.observe(r.el));
    if(matchMedia('(hover:hover)').matches) for(const r of rows){ r.el.addEventListener('pointerenter',()=>{ const o={f:r.f}; r.spin?.kill(); const up=r.f<TURN.n/2; r.spin=gsap.timeline({onUpdate:()=>show(r,Math.round(o.f))}).to(o,{f:up?TURN.n-1:0,duration:.75,ease:'sine.inOut'}).to(o,{f:up?0:TURN.n-1,duration:1.3,ease:'sine.inOut'}).to(o,{f:r.f,duration:.7,ease:'sine.inOut'}) }); r.el.addEventListener('pointerleave',()=>{ const o={f:r.f}; r.spin?.kill(); r.spin=null; ask() }) }
    // each kind's name rolls in, and its bakes pop up one after another
    for(const w of root.querySelectorAll('.band__head h3 img')) gsap.fromTo(w,{xPercent:-34,rotate:-7},{xPercent:0,rotate:0,ease:'power2.out',scrollTrigger:{trigger:w,start:'top 100%',end:'top 48%',scrub:.6}});
    gsap.set(rows.map(r=>r.img.parentElement),{scale:.4,rotate:-18,autoAlpha:0}); ScrollTrigger.batch(rows.map(r=>r.el),{start:'top 94%',once:true,onEnter:B=>gsap.to(B.map(b=>b.firstElementChild),{scale:1,rotate:0,autoAlpha:1,duration:.9,ease:'back.out(1.6)',stagger:.07,clearProps:'transform,opacity,visibility'})}) } }
