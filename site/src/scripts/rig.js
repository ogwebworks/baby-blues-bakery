// Handles on one drawing of the eye: how far open, where it looks, how wide the pupil is.
import { IRIS, almond, lashes, lid, line, skin } from '../data/mark.js';
export function rig(eye){ const $=s=>eye.querySelector(s), A=$('[data-almond]'), L=[...eye.querySelectorAll('[data-lidline]')], S=$('[data-skin]'), H=$('[data-lashes]'), I=$('[data-iris]'), P=$('[data-pupil]'), G=$('[data-shine]'); let drawn=-1;
  return { lids(k){ if(Math.abs(k-drawn)<.002) return; drawn=k; const p=lid(k), d=line(p); A.setAttribute('d',almond(p)); for(const l of L) l.setAttribute('d',d); S.setAttribute('d',k>.985?'':skin(p)); H.setAttribute('d',lashes(p,38,46,-1,7,-.55+1.55*k)) },
    look(x,y){ I.setAttribute('transform',`translate(${(IRIS.x+x).toFixed(2)} ${(IRIS.y+y).toFixed(2)})`); G.setAttribute('transform',`translate(${(x*.86).toFixed(2)} ${(y*.86).toFixed(2)})`) },
    pupil(r){ P.setAttribute('r',r.toFixed(2)) } } }
