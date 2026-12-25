// Draws a cake from white, separately rendered parts: each one is coloured, shaded by what sits on it, and stacked.
import INFO from '../data/cake.json';
const {min,max,hypot}=Math, rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255);
const VS='attribute vec4 p;attribute vec2 t;varying vec2 u;void main(){u=t;gl_Position=p;}';
const FS=`precision highp float;varying vec2 u;uniform sampler2D a,g,s0,s1,s2,s3;uniform vec4 sh;uniform vec3 c,c2;uniform vec4 om;uniform float k,mode;uniform vec2 px;
float S(sampler2D s,float w){return mix(1.,texture2D(s,u).r,w);}
void main(){vec4 t=texture2D(a,u);
 if(mode>1.5){float h=t.r,A=smoothstep(.26,.50,h);float dx=texture2D(a,u+vec2(px.x,0.)).r-texture2D(a,u-vec2(px.x,0.)).r,dy=texture2D(a,u+vec2(0.,px.y)).r-texture2D(a,u-vec2(0.,px.y)).r;
  vec3 n=normalize(vec3(-dx,dy,.55));float d=clamp(dot(n,normalize(vec3(-.55,.5,.75))),0.,1.);float q=pow(clamp(dot(n,normalize(vec3(-.35,.55,.9))),0.,1.),36.);
  float w=smoothstep(.0,.6,texture2D(a,u+vec2(-px.x*1.5,-px.y*1.5)).r)*.26;vec3 C=c*(.60+.44*d)+q*.16;float B=A+(1.-A)*w;gl_FragColor=vec4(C*A,B)*k;return;}
 vec3 T=c;if(om.w>0.){float e=clamp((u.x-.5)/om.z,-1.,1.);float y=u.y+om.y*(1.-sqrt(1.-e*e));T=mix(c2,c,smoothstep(0.,1.,clamp((y-om.x)/om.w,0.,1.)));}
 vec3 r=t.rgb*T;float M=max(r.r,max(r.g,r.b));r*=min(1.13,mix(1.,M,.35)/max(M,.001));if(mode>.5)r+=texture2D(g,u).rgb*.85;
 r*=S(s0,sh.x)*S(s1,sh.y)*S(s2,sh.z)*S(s3,sh.w);gl_FragColor=vec4(r*t.a,t.a)*k;}`;

export function cakeView(cv){
  const gl=cv.getContext('webgl',{alpha:true,premultipliedAlpha:true,antialias:false}); if(!gl) return null;
  const mk=(t,s)=>{const o=gl.createShader(t); gl.shaderSource(o,s); gl.compileShader(o); if(!gl.getShaderParameter(o,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o)); return o}, P=gl.createProgram();
  gl.attachShader(P,mk(gl.VERTEX_SHADER,VS)); gl.attachShader(P,mk(gl.FRAGMENT_SHADER,FS)); gl.bindAttribLocation(P,0,'p'); gl.bindAttribLocation(P,1,'t'); gl.linkProgram(P); gl.useProgram(P);
  const U={}; for(const n of ['a','g','s0','s1','s2','s3','sh','c','c2','om','k','mode','px']) U[n]=gl.getUniformLocation(P,n); ['a','g','s0','s1','s2','s3'].forEach((n,i)=>gl.uniform1i(U[n],i));
  const buf=gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER,buf); gl.enableVertexAttribArray(0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(0,4,gl.FLOAT,false,24,0); gl.vertexAttribPointer(1,2,gl.FLOAT,false,24,16);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
  const FULL=new Float32Array([-1,1,0,1,0,0, -1,-1,0,1,0,1, 1,1,0,1,1,0, 1,-1,0,1,1,1]);
  const up=(src,t=gl.createTexture())=>{ gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D,t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false); gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src); for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D,k,v); return t };
  const white=up(new ImageData(new Uint8ClampedArray([255,255,255,255]),1,1)), none=up(new ImageData(new Uint8ClampedArray([0,0,0,0]),1,1)), tex={}, wait={};
  const part=n=>tex[n]?Promise.resolve(tex[n]):wait[n]??=fetch('/cake/'+n+'.webp').then(r=>{ if(!r.ok) throw Error(n); return r.blob() }).then(b=>createImageBitmap(b,{premultiplyAlpha:'none',colorSpaceConversion:'none'})).then(i=>{ tex[n]=up(i); i.close(); return tex[n] }).finally(()=>delete wait[n]);

  // icing writing: letters drawn once, softened into a rounded ridge, then laid on the cake top in perspective
  const pad=document.createElement('canvas'); pad.width=1024; pad.height=384; const cx=pad.getContext('2d',{willReadFrequently:false}); let words=null, said='';
  function letter(s){ if(s===said&&words) return; said=s; cx.filter='none'; cx.fillStyle='#000'; cx.fillRect(0,0,1024,384); if(!s) return; let lines=[s]; const L=s.split(/\s+/);
    if(s.length>11&&L.length>1){ let best=1e9; for(let i=1;i<L.length;i++){ const a=L.slice(0,i).join(' '), b=L.slice(i).join(' '); if(max(a.length,b.length)<best){ best=max(a.length,b.length); lines=[a,b] } } }
    let z=lines.length>1?168:230; cx.font=`700 ${z}px Caveat`; const w=max(...lines.map(l=>cx.measureText(l).width)); if(w>930) z*=930/w; cx.font=`700 ${z}px Caveat`; cx.textAlign='center'; cx.textBaseline='middle'; cx.lineJoin=cx.lineCap='round'; cx.fillStyle=cx.strokeStyle='#fff'; cx.lineWidth=z*.045; cx.filter='blur(5px)'; lines.forEach((l,i)=>{ const y=192+(i-(lines.length-1)/2)*z*.98; cx.strokeText(l,512,y); cx.fillText(l,512,y) }); words=up(pad,words||undefined) }
  function project(I,p){ const e=I.cam, t=I.at, f=[0,1,2].map(i=>t[i]-e[i]), l=hypot(...f), F=f.map(v=>v/l), R=[F[1],-F[0],0], n=hypot(...R), r=R.map(v=>v/n), u=[r[1]*F[2]-r[2]*F[1],r[2]*F[0]-r[0]*F[2],r[0]*F[1]-r[1]*F[0]], d=[0,1,2].map(i=>p[i]-e[i]), dot=a=>a[0]*d[0]+a[1]*d[1]+a[2]*d[2], z=dot(F); return [dot(r)/I.k,dot(u)/I.k,0,z] }
  const LAY={round1:[.76,-.26,0],round2:[.72,-.24,0],round3:[.72,-.24,0],heart:[.56,.10,0],square:[.58,-.12,.42],sheet:[.72,-.13,.16]}; // width, how far forward, turn: clear of borders and candles
  const plate=I=>{ const [ww,yy,a]=LAY[I.shape]||LAY.round1, w=I.R*ww, h=w*(I.shape==='heart'?.46:.52), z=I.top+.0022, c=Math.cos(a), n=Math.sin(a); return new Float32Array([[-w,h,0,0],[-w,-h,0,1],[w,h,1,0],[w,-h,1,1]].flatMap(([x,y,s,t])=>{ y+=yy*I.R; return [...project(I,[x*c-y*n,x*n+y*c,z]),s,t] })) };

  let cur=null, goal=null, raf=0, token=0; const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
  const one=(n,o={})=>({n,c:rgb(o.c||'#ffffff'),c2:rgb(o.c2||o.c||'#ffffff'),om:o.om,k:1,sh:o.sh||[],mode:o.mode||0,gl:o.gl,words:o.words,add:o.add});
  function plan(d){ const s=d.shape, L=[]; const p=(n,o)=>L.push(one(s+'/'+n,o)); 
    if(d.kind==='cups'){ p('stage'); p('liner',{c:d.liner}); p('crumb',{c:d.sponge}); p('f_'+d.pipe,{c:d.icing}); if(d.cuptop) p(`t_${d.cuptop}_${d.pipe}`); return L }
    if(d.kind==='slice'){ p('stage'); p('icing',{c:d.icing}); p('sponge',{c:d.sponge,add:1}); p('filling',{c:d.filling,add:1}); return L }
    const sh=[d.border&&'b_'+d.border,d.drip&&'drip',d.top&&'d_'+d.top,d.candles&&'candles'].map(n=>n&&s+'/'+n+'_shadow'), I=INFO[s], om=d.finish==='ombre'&&(()=>{ const T=I.tiers, a=project(I,[0,-T[0][0],T[0][2]]), b=project(I,[T[0][0],0,T[0][2]]), t=project(I,[0,-I.R,I.top]), y=v=>.5-v[1]/v[3]/2, x=v=>v[0]/v[3]/2; return [y(t),y(a)-y(b),x(b)*1.02,y(a)-y(t)] })();
    p('stage'); p(d.finish==='rustic'?'rustic':'smooth',{c:d.icing,c2:om?light(d.icing):d.icing,om,sh}); if(d.drip) p('drip',{c:d.drip,mode:1,gl:s+'/drip_gloss',sh:[sh[0],0,sh[2],sh[3]]}); if(d.msg.trim()) L.push(one('words',{c:d.mcol,words:d.msg.trim(),mode:2})); if(d.border) p('b_'+d.border,{c:d.bcol});
    if(d.top){ if(!['berries','sprinkles'].includes(d.top)) p('d_'+d.top,{c:d.tcol}); p('d_'+d.top+'_fixed') } if(d.candles) p('candles_fixed'); return L }
  const light=h=>'#'+rgb(h).map(v=>Math.round((v+(1-v)*.78)*255).toString(16).padStart(2,'0')).join('');
  function paint(L,I){ gl.viewport(0,0,cv.width,cv.height); gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT); gl.bufferData(gl.ARRAY_BUFFER,FULL,gl.DYNAMIC_DRAW);
    for(const l of L){ const T=(i,t)=>{ gl.activeTexture(gl.TEXTURE0+i); gl.bindTexture(gl.TEXTURE_2D,t) }; if(l.words){ letter(l.words); if(!words) continue; gl.bufferData(gl.ARRAY_BUFFER,plate(I),gl.DYNAMIC_DRAW) } T(0,l.words?words:tex[l.n]||none); T(1,l.gl?tex[l.gl]||none:none); const w=[0,1,2,3].map(i=>{ const t=l.sh[i]&&tex[l.sh[i]]; T(2+i,t||white); return t?1:0 });
      gl.uniform4fv(U.sh,w); gl.uniform3fv(U.c,l.c); gl.uniform3fv(U.c2,l.c2); gl.uniform4fv(U.om,l.om||[0,0,1,0]); gl.uniform1f(U.k,l.k); gl.uniform1f(U.mode,l.mode); gl.uniform2f(U.px,3.2/1024,3.2/384); if(l.add) gl.blendFuncSeparate(gl.ONE,gl.ONE,gl.ZERO,gl.ONE); gl.drawArrays(gl.TRIANGLE_STRIP,0,4); if(l.add) gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA); if(l.words) gl.bufferData(gl.ARRAY_BUFFER,FULL,gl.DYNAMIC_DRAW) } }
  const redraw=()=>cur&&paint(cur.L,cur.I);
  function size(){ const b=cv.getBoundingClientRect(), n=Math.round(min(1200,max(b.width,b.height)*min(devicePixelRatio||1,2))); if(n&&cv.width!==n){ cv.width=cv.height=n; redraw() } }
  new ResizeObserver(size).observe(cv); cv.addEventListener('webglcontextlost',e=>{ e.preventDefault(); cv.dispatchEvent(new Event('lost')) });
  /** Show a design. Resolves once it is on screen; colours glide from the last one. */
  async function show(d){ const my=++token, L=plan(d), I={...INFO[d.shape],shape:d.shape}, need=[...new Set(L.flatMap(l=>[l.words?0:l.n,l.gl,...l.sh]).filter(Boolean))]; if(d.msg) await document.fonts.load('700 100px Caveat',d.msg).catch(()=>{});
    await Promise.all(need.map(part)); if(my!==token) return false; size(); const old=cur; cancelAnimationFrame(raf);
    const from=L.map(l=>old&&old.L.find(o=>o.n===l.n)), swap=!old||old.I.shape!==I.shape; cur={L,I};
    if(calm||swap){ redraw(); return swap?'new':true } const go=L.map(l=>({c:l.c,c2:l.c2})), t0=performance.now();
    (function f(t){ const k=1-(1-min(1,max(0,(t-t0)/320)))**3; L.forEach((l,i)=>{ const o=from[i]; if(o){ l.c=go[i].c.map((v,j)=>(o.c0||o.c)[j]*(1-k)+v*k); l.c2=go[i].c2.map((v,j)=>o.c2[j]*(1-k)+v*k) } else l.k=k }); redraw(); if(k<1&&my===token) raf=requestAnimationFrame(f) })(t0); from.forEach(o=>{ if(o) o.c=[...o.c] }); return true }
  return {show, warm:n=>part(n).catch(()=>{}), shot:()=>{ redraw(); return cv.toDataURL('image/webp',.85) }} }
