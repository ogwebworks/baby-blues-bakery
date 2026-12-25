// The order form. With a sending address it posts; without one it writes the order out so it can be read over the phone.
const box=document.querySelector('[data-order-box]'), f=box.querySelector('form'), sent=box.querySelector('[role=status]'), call=box.querySelector('[data-call]'), text=box.querySelector('[data-order-text]'), note=box.querySelector('[data-day-note]'), copy=box.querySelector('[data-copy]');
const iso=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`, today=new Date();
f.elements.date.min=iso(today);
const nice=v=>new Date(v+'T12:00').toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'});
f.elements.date.addEventListener('change',()=>{ const v=f.elements.date.value, d=v&&new Date(v+'T12:00'), w=d?d.getDay():9; note.hidden=w>1; if(w<2){ d.setDate(d.getDate()-1-w); note.textContent=iso(d)<iso(today)?'We’re closed Sundays and Mondays, so please pick another day.':`We’re closed Sundays and Mondays, so plan to pick it up on ${nice(iso(d))}.` } });
const say=()=>{ const v=n=>f.elements[n].value.trim(); return [v('order'),`For: ${v('occasion').toLowerCase()}, about ${v('people')} people`,`Flavor: ${v('flavor').toLowerCase()}`,`Needed: ${nice(v('date'))}`,v('notes')&&`Notes: ${v('notes')}`,`Name: ${v('name')}, ${v('contact')}`].filter(Boolean).join('\n') };
function step(done){ f.hidden=done; call.hidden=!done; if(done){ text.textContent=say(); copy.textContent='Copy my order'; call.querySelector('h3').focus({preventScroll:true}); (box.closest('dialog')||{}).scrollTop=0; if(!box.closest('dialog')&&box.getBoundingClientRect().top<0) scrollTo({top:box.getBoundingClientRect().top+scrollY-110,behavior:'instant'}) } }
export const fresh=()=>{ step(false); f.hidden=false; sent.textContent='' };
box.querySelector('[data-back]').onclick=()=>{ fresh(); f.elements.order.focus() };
copy.onclick=async()=>{ try{ await navigator.clipboard.writeText(text.textContent); copy.textContent='Copied' }catch(e){ const r=document.createRange(); r.selectNodeContents(text); const s=getSelection(); s.removeAllRanges(); s.addRange(r); copy.textContent='Selected, now copy it' } };
f.addEventListener('submit',async e=>{ e.preventDefault(); const to=f.dataset.endpoint, b=f.querySelector('[type=submit]'); if(!to) return step(true);
  b.disabled=true; sent.textContent='Sending…';
  try{ const r=await fetch(to,{method:'POST',body:new FormData(f),headers:{Accept:'application/json'}}); if(!r.ok) throw 0; f.hidden=true; f.reset(); sent.textContent='Thank you, we have your order request. We’ll get back to you with a price.' }catch(x){ sent.textContent='That didn’t send. Your answers are still here, so please try again, or call us.' } b.disabled=false });
