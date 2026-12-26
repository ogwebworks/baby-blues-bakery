// Plays a folder of see-through pictures on a canvas, one for each step of scrolling.
// Rough steps load first, so it can be scrubbed early and gets smoother as the rest arrives.
export function film(cv,dir,n){
  const cx=cv.getContext('2d'), blob=[], pic=new Map(), busy=new Set(); let want=0, drawn=-1, going=false, first;
  const ready=new Promise(r=>first=r), url=i=>`/film/${dir}/${String(i).padStart(3,'0')}.webp`;
  async function load(){ if(going) return; going=true; const seen=new Set(), list=[]; for(const s of [n-1,24,8,4,2,1]) for(let i=0;i<n;i+=s) if(!seen.has(i)){ seen.add(i); list.push(i) }
    await Promise.all([0,1,2,3,4,5].map(async()=>{ while(list.length){ const i=list.shift(); for(let k=0;k<3&&!blob[i];k++) try{ const r=await fetch(url(i)); if(!r.ok) throw 0; blob[i]=await r.blob() }catch(e){ await new Promise(r=>setTimeout(r,400*(k+1))) } if(blob[i]){ first(); if(Math.abs(i-want)<=Math.abs(near(want)-want)) ask() } } })) }
  const near=i=>{ for(let d=0;d<n;d++){ if(blob[i-d]) return i-d; if(blob[i+d]) return i+d } return -1 };
  async function decode(i){ if(i<0||pic.has(i)||busy.has(i)||!blob[i]) return; busy.add(i); try{ const p=await createImageBitmap(blob[i]); pic.set(i,p); if(pic.size>16){ let far=-1; for(const k of pic.keys()) if(far<0||Math.abs(k-want)>Math.abs(far-want)) far=k; pic.get(far).close(); pic.delete(far) } paint() }catch(e){} busy.delete(i) }
  function ask(){ const i=near(want); decode(i); for(const d of [1,-1,2,-2,3]) decode(i+d) }
  function paint(){ let b=-1; for(const k of pic.keys()) if(b<0||Math.abs(k-want)<Math.abs(b-want)) b=k; if(b<0||b===drawn) return; const p=pic.get(b); if(cv.width!==p.width){ cv.width=p.width; cv.height=p.height } cx.clearRect(0,0,cv.width,cv.height); cx.drawImage(p,0,0); drawn=b }
  return {load,ready,to(f){ const i=Math.max(0,Math.min(n-1,Math.round(f))); if(i===want&&drawn===i) return; want=i; paint(); ask() }} }
