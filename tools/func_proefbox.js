/* Scripted check of the ProefBox builder (v2 S6; v2 PRD R13, AC10; plan S6 gate). Run on /proefbox/ (or the homepage):
   python3 -I tools/check.py <url>/proefbox/ 390 "$(cat tools/func_proefbox.js)"   -> ok   (or a JSON list of failures)
   Navigation is intercepted through the test seam of js/forms.js (GroMushForms.navigate), as in tools/func.js.
   Steps: the running total starts at "0 van 500 g"; a valid request without grams is refused (the builder error,
   focus on the first select, no mail); five varieties at 100 g open the mailto with all five "Variety: 100 g" lines
   and "Totaal: 500 g"; a sixth 100 g is refused with the 500 g message and goes back to 0 g; AC10 exactly: four
   varieties at 100 g, a fifth at 200 g is refused and the message says the maximum is 500 g (total stays 400 g);
   a lower amount after a refusal clears the message. */
(async()=>{
const w=t=>new Promise(r=>setTimeout(r,t));const $=s=>document.querySelector(s);const fails=[];
const ok=(c,m)=>{if(!c)fails.push(m)};
const urls=[];
if(!window.GroMushForms||!GroMushForms.submitRequest){return JSON.stringify(['forms.js not loaded'])}
GroMushForms.navigate=u=>urls.push(u);
const form=$('form[data-form=proefbox]');const btn=form.querySelector('[type=submit]');
const box=form.querySelector('[data-builder]');
const sels=[...box.querySelectorAll('select')];
const sum=()=>box.querySelector('[data-builder-sum]').textContent.trim();
const msg=()=>box.querySelector('[data-builder-msg]').textContent.trim();
const set=(e,v)=>{if(typeof e==='string')e=$(e);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))};
const reset=()=>sels.forEach(s=>set(s,'0 g'));
const body=u=>decodeURIComponent((u.split('&body=')[1])||'');
ok(sels.length===6,'expected 6 variety selects (in-range varieties), got '+sels.length);
ok(!box.querySelector('[data-builder-total]').hidden&&sum()==='Samen: 0 van 500 g','running total at load: '+JSON.stringify(sum()));
ok(box.querySelector('[data-builder-msg]').getAttribute('aria-live')==='polite','refusal message is not a polite live region');
// a valid request without any grams
set('#f-naam','Jan Peeters');set('#f-zaak','Bistro De Zwam');set('#f-type','Restaurant / chef');set('#f-email','jan@voorbeeld.be');set('#f-gemeente','Brugge');
btn.click();await w(60);
ok(urls.length===0,'no grams: a mailto opened');
ok($('#err-box').textContent.includes('100 g'),'no grams: builder error missing: '+JSON.stringify($('#err-box').textContent));
ok(document.activeElement===sels[0],'no grams: focus not on the first select but '+(document.activeElement&&document.activeElement.id));
// five varieties at 100 g
sels.slice(0,5).forEach(s=>set(s,'100 g'));await w(30);
ok(sum()==='Samen: 500 van 500 g','total after five: '+sum());
ok(!$('#err-box').textContent.trim(),'builder error not cleared after choosing');
// a sixth 100 g is refused
set(sels[5],'100 g');await w(30);
ok(sels[5].value==='0 g','sixth 100 g not refused: '+sels[5].value);
ok(/maximaal 500 g/.test(msg()),'sixth: message lacks "maximaal 500 g": '+JSON.stringify(msg()));
ok(sum()==='Samen: 500 van 500 g','total changed by the refused sixth: '+sum());
btn.click();await w(80);
ok(urls.length===1,'five at 100 g: '+urls.length+' mailto URLs');
const b=body(urls[0]||'');
sels.slice(0,5).forEach(s=>ok(b.includes(s.getAttribute('data-variety')+': 100 g'),'body misses '+s.getAttribute('data-variety')+': 100 g'));
ok(!b.includes(sels[5].getAttribute('data-variety')),'body names the refused sixth variety');
ok(b.includes('Totaal: 500 g'),'body misses "Totaal: 500 g"');
ok(b.includes('Naam: Jan Peeters'),'body lost the other fields');
// AC10 exactly: four at 100 g, a fifth at 200 g
const note=$('[data-handoff=proefbox]');note.querySelector('.form-handoff-edit').click();await w(40);
reset();await w(20);
sels.slice(0,4).forEach(s=>set(s,'100 g'));await w(20);
ok(sum()==='Samen: 400 van 500 g','AC10 given: total '+sum());
set(sels[4],'200 g');await w(30);
ok(sels[4].value==='0 g','AC10: the fifth at 200 g was not refused: '+sels[4].value);
ok(/maximaal 500 g/.test(msg()),'AC10: message does not say the maximum is 500 g: '+JSON.stringify(msg()));
ok(sum()==='Samen: 400 van 500 g','AC10: total after refusal '+sum());
// a fitting amount clears the message
set(sels[4],'100 g');await w(30);
ok(sels[4].value==='100 g'&&msg()===''&&sum()==='Samen: 500 van 500 g','a fitting choice after a refusal: '+sels[4].value+' '+JSON.stringify(msg())+' '+sum());
return fails.length?JSON.stringify(fails):'ok'})()
