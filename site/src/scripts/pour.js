// Pink icing runs down over the shop at the end of the walk and becomes the next room.
const cv=document.getElementById('walk-pour'), wrap=cv?.closest('.walk'), pin=wrap?.querySelector('.walk__pin'), calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const FS=`precision highp float;uniform vec2 R;uniform float t;uniform vec3 C;uniform vec4 D[14];
float smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}
/* x: distance to the icing's edge, y: how thick it is there */
vec2 ice(vec2 p){float L=-.16+t*1.25,y0=p.y-L,d=y0-.022*sin(p.x*4.+1.)-.012*sin(p.x*11.+t*3.),top=0.;
 for(int i=0;i<14;i++){vec4 q=D[i];if(q.z<=0.||abs(p.x-q.x)>.17)continue;float y=L+q.y*smoothstep(q.w,q.w+.62,t)*(1.-.55*smoothstep(.72,1.,t)),c=min(p.y,y),r=q.z*(.68+.32*smoothstep(y-.26,y-.01,c)),o=length(vec2(p.x-q.x,p.y-c));
  d=smin(d,o-r,.055);float k=o/r;if(k<1.)top=max(top,r*sqrt(1.-k*k)*smoothstep(-.05,.09,y0));}
 float e=1.-clamp(-d/.05,0.,1.),flat_=.05*sqrt(1.-e*e)*(1.-.62*smoothstep(.0,.12,y0));return vec2(d,pow(pow(flat_,5.)+pow(top,5.),.2));}
void main(){vec2 p=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y)/R.y;float at=p.y+.16-t*1.25;if(at<-.13){gl_FragColor=vec4(C,1.);return;}if(at>.86){gl_FragColor=vec4(0.);return;} /* solid icing above, clear shop below */
 vec2 m=ice(p);float px=1.5/R.y,A=1.-smoothstep(-px,px,m.x),s=ice(p-vec2(.012,.026)).x,sh=.42*(1.-smoothstep(-.02,.055,s))*(1.-A);
 float e=.0022;vec2 g=vec2(ice(p+vec2(e,0.)).y-ice(p-vec2(e,0.)).y,ice(p+vec2(0.,e)).y-ice(p-vec2(0.,e)).y)/(2.*e);vec3 n=normalize(vec3(-g,.95)),z=vec3(0.,0.,1.);
 vec3 l=normalize(vec3(-.45,-.62,.75));float f=dot(n,l),f0=l.z;vec3 c=mix(C,C*C*vec3(1.,.9,.93),clamp((f0-f)*.7,0.,.85))+max(0.,f-f0)*.12;
 vec3 w=normalize(vec3(-.6,-.2,.74));c=mix(c,vec3(1.),smoothstep(.93,.985,dot(reflect(-w,n),z))*.8);c+=.1*pow(1.-n.z,2.);
 gl_FragColor=vec4(min(c,1.)*A,A+sh);}`;
if(cv){ const gl=cv.getContext('webgl',{alpha:true,premultipliedAlpha:true,antialias:false}); let U, last=-1, W=0, HH=0, color=[];
  if(gl){ const mk=(k,s)=>{ const o=gl.createShader(k); gl.shaderSource(o,s); gl.compileShader(o); if(!gl.getShaderParameter(o,gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(o)); return o }, P=gl.createProgram(); gl.attachShader(P,mk(gl.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}')); gl.attachShader(P,mk(gl.FRAGMENT_SHADER,FS)); gl.linkProgram(P); gl.useProgram(P);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW); const a=gl.getAttribLocation(P,'a'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0); U=Object.fromEntries(['R','t','C','D'].map(n=>[n,gl.getUniformLocation(P,n)])) }
  function fit(){ const q=Math.min(devicePixelRatio||1,1.25); W=Math.round(cv.clientWidth*q); HH=Math.round(cv.clientHeight*q); if(!gl||!W||(cv.width===W&&cv.height===HH)) return; cv.width=W; cv.height=HH; gl.viewport(0,0,W,HH); gl.uniform2f(U.R,W,HH);
    const w=W/HH, n=Math.min(14,Math.max(5,Math.round(w*7))), D=new Float32Array(56), r=k=>{ const x=Math.sin(k*127.1+3)*43758.5; return x-Math.floor(x) }; for(let i=0;i<n;i++) D.set([(i+.5+(r(i)-.5)*.55)/n*w,.14+.62*r(i+20)*(i%3?.75:1.1),.026+.022*r(i+40),.02+.24*r(i+60)],i*4); gl.uniform4fv(U.D,D); last=-1 }
  const tint=()=>{ const m=getComputedStyle(document.documentElement).getPropertyValue('--tint').match(/[\d.]+/g); return m&&m.length>2?m.slice(0,3).map(v=>v/255):[.792,.894,.965] };
  function draw(){ const end=wrap.offsetTop+wrap.offsetHeight-pin.clientHeight, run=pin.clientHeight*1.05, t=Math.min(1,Math.max(0,(scrollY-(end-run))/run)); const k=t>.16?'ink':'photo'; if(wrap.dataset.tone!==k){ wrap.dataset.tone=k; dispatchEvent(new Event('tone')) }; if(t===last) return; last=t; pin.classList.toggle('pouring',t>.02);
    if(!gl||calm){ cv.style.background='var(--tint)'; cv.style.opacity=t; return } if(t<=0){ cv.style.visibility='hidden'; return } cv.style.visibility=''; const c=tint(); gl.uniform1f(U.t,t); gl.uniform3f(U.C,...c); gl.drawArrays(gl.TRIANGLES,0,3) }
  let q=0; const ask=()=>{ q||=requestAnimationFrame(()=>{ q=0; draw() }) }; new ResizeObserver(()=>{ fit(); ask() }).observe(cv); addEventListener('scroll',ask,{passive:true}); addEventListener('tint',()=>{ last=-1; ask() }); fit(); draw() }
