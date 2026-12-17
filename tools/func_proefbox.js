/* Scripted check of the ProefBox box choice (v2 S17; v2 PRD R13, R6, AC10; plan AD28 and S17 gate). Run on /proefbox/:
   python3 -I tools/check.py <url>/proefbox/ 390 "$(cat tools/func_proefbox.js)"   -> ok   (or a JSON list of failures)
   Navigation is intercepted through the test seam of js/forms.js (GroMushForms.navigate), as in tools/func.js.
   Steps: the page never says "gratis"; two boxes, one checkbox per variety on offer, the status asks for a box first;
   a request without a box is refused (box error, focus on the first box, no mail); AC10: Mini Discovery with two
   varieties refuses a third and says the box holds 2; Chef Discovery with three varieties asks for a fourth on submit
   (error next to the varieties with aria-describedby, focus on an unticked variety, no mail); four varieties open one
   mailto that names the business, the box, its price "excl. btw" and the varieties, plus the settlement line; a fifth
   is refused; switching back to Mini Discovery with four ticked asks to untick two and opens no mail. */
(async()=>{
const w=t=>new Promise(r=>setTimeout(r,t));const $=s=>document.querySelector(s);const fails=[];
const ok=(c,m)=>{if(!c)fails.push(m)};
const urls=[];
if(!window.GroMushForms||!GroMushForms.submitRequest){return JSON.stringify(['forms.js not loaded'])}
GroMushForms.navigate=u=>urls.push(u);
const form=$('form[data-form=proefbox]');const btn=form.querySelector('[type=submit]');
const boxes=form.querySelector('[data-boxes]');const pick=form.querySelector('[data-box-varieties]');
const radios=[...boxes.querySelectorAll('input[type=radio]')];const checks=[...pick.querySelectorAll('input[type=checkbox]')];
const status=()=>pick.querySelector('[data-box-status]').textContent.trim();
const msg=()=>pick.querySelector('[data-box-msg]').textContent.trim();
const err=id=>$('#err-'+id).textContent.trim();
const set=(sel,v)=>{const e=$(sel);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))};
const tick=(c,on)=>{if(c.checked!==on)c.click()};
const ticked=()=>checks.filter(c=>c.checked);
const q=u=>{const o={};u.slice(u.indexOf('?')+1).split('&').forEach(p=>{const i=p.indexOf('=');o[p.slice(0,i)]=decodeURIComponent(p.slice(i+1))});return o};
// the page and its parts
ok(!/gratis/i.test(document.body.textContent),'the page says "gratis"');
ok(radios.length===2&&radios[0].dataset.name==='Mini Discovery'&&radios[0].dataset.count==='2'&&radios[1].dataset.name==='Chef Discovery'&&radios[1].dataset.count==='4','boxes: '+radios.map(r=>r.dataset.name+'/'+r.dataset.count));
ok(checks.length===6,'expected 6 variety checkboxes (on offer), got '+checks.length);
ok(/€ 15 excl\. btw/.test(boxes.textContent)&&/€ 25 excl\. btw/.test(boxes.textContent),'box prices not labelled excl. btw');
ok(!pick.querySelector('[data-box-status]').hidden&&status()==='Kies eerst je box, dan je soorten.','status at load: '+JSON.stringify(status()));
// a valid request without a box
set('#f-naam','Jan Peeters');set('#f-zaak','Bistro De Zwam');set('#f-type','Restaurant / chef');set('#f-email','jan@voorbeeld.be');set('#f-gemeente','Brugge');
btn.click();await w(60);
ok(urls.length===0,'no box: a mailto opened');
ok(/Kies je ProefBox/.test(err('box')),'no box: error missing: '+JSON.stringify(err('box')));
ok(document.activeElement===radios[0],'no box: focus not on the first box but '+(document.activeElement&&document.activeElement.id));
ok(radios[0].getAttribute('aria-invalid')==='true'&&(radios[0].getAttribute('aria-describedby')||'').split(' ').includes('err-box'),'no box: aria-invalid/aria-describedby on the boxes');
ok(err('soorten')==='','no box: a varieties error shown before a box is chosen');
// AC10: Mini Discovery, two varieties, a third is refused
radios[0].click();await w(30);
ok(err('box')===''&&!radios[0].hasAttribute('aria-invalid'),'box error not cleared after choosing');
tick(checks[0],true);tick(checks[1],true);await w(30);
ok(status()==='2 van 2 soorten gekozen voor de Mini Discovery.','status after two: '+JSON.stringify(status()));
tick(checks[2],true);await w(30);
ok(!checks[2].checked,'AC10: the third variety was not refused');
ok(/De Mini Discovery bevat 2 soorten/.test(msg()),'AC10: message does not say the box holds 2: '+JSON.stringify(msg()));
ok(pick.querySelector('[data-box-msg]').getAttribute('aria-live')==='polite','refusal message is not a polite live region');
ok(ticked().length===2,'AC10: '+ticked().length+' ticked after the refusal');
// AC10: Chef Discovery with three varieties asks for a fourth
radios[1].click();await w(30);
ok(msg()==='','the refusal stays after switching box');
tick(checks[2],true);await w(30);
ok(checks[2].checked&&ticked().length===3,'Chef Discovery: a third variety was refused');
btn.click();await w(60);
ok(urls.length===0,'AC10: three varieties in the Chef Discovery opened a mailto');
ok(/De Chef Discovery bevat 4 soorten\. Kies er nog 1\./.test(err('soorten')),'AC10: does not ask for a fourth: '+JSON.stringify(err('soorten')));
ok(checks.includes(document.activeElement)&&!document.activeElement.checked,'AC10: focus not on an unticked variety but '+(document.activeElement&&document.activeElement.id));
ok((checks[0].getAttribute('aria-describedby')||'').split(' ').includes('err-soorten')&&checks[0].getAttribute('aria-invalid')==='true','AC10: varieties error not tied with aria-describedby/aria-invalid');
// four varieties: one mailto with the business, the box, its price excl. btw and the varieties
tick(checks[3],true);await w(30);
ok(err('soorten')==='','error not cleared at four varieties: '+JSON.stringify(err('soorten')));
tick(checks[4],true);await w(30);
ok(!checks[4].checked&&/De Chef Discovery bevat 4 soorten/.test(msg()),'a fifth variety was not refused: '+JSON.stringify(msg()));
btn.click();await w(80);
ok(urls.length===1,'valid request: '+urls.length+' mailto URLs');
const u=urls[0]||'';const p=q(u);const body=p.body||'';
ok(u.startsWith('mailto:info@gromush.be?')&&/ProefBox/.test(p.subject||''),'mailto/subject: '+p.subject);
const names=checks.slice(0,4).map(c=>c.value).join(', ');
['Zaak: Bistro De Zwam','ProefBox: Chef Discovery (750 g, 4 soorten), € 25 excl. btw · richtprijs','Soorten: '+names,'Naam: Jan Peeters','Verrekening: De prijs van je ProefBox trekken we af van je eerstvolgende bestelling binnen de maand.']
 .forEach(s=>ok(body.includes(s),'body misses '+JSON.stringify(s)));
ok(!body.includes(checks[4].value)&&!body.includes(checks[5].value),'body names a variety that was not chosen');
// back to Mini Discovery with four ticked: untick two, no mail
const note=$('[data-handoff=proefbox]');note.querySelector('.form-handoff-edit').click();await w(40);
radios[0].click();await w(30);
ok(/De Mini Discovery bevat 2 soorten\. Vink er 2 uit\./.test(err('soorten')),'switch to Mini with four: '+JSON.stringify(err('soorten')));
btn.click();await w(60);
ok(urls.length===1,'Mini Discovery with four varieties opened a mailto');
ok(checks.includes(document.activeElement)&&document.activeElement.checked,'Mini with four: focus not on a ticked variety');
tick(checks[2],false);tick(checks[3],false);await w(30);
ok(err('soorten')===''&&status()==='2 van 2 soorten gekozen voor de Mini Discovery.','after unticking two: '+JSON.stringify(err('soorten'))+' '+JSON.stringify(status()));
return fails.length?JSON.stringify(fails):'ok'})()
