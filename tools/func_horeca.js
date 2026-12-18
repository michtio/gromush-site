/* Scripted check of the Horeca "Vraag je formule aan" form (v2 S12; v2 PRD R14, R8; plan S12 gate). Run on
   /bestel/horeca/?formule=BistroBox (the formula card link):
   python3 -I tools/check.py <url>/bestel/horeca/?formule=BistroBox 390 "$(cat tools/func_horeca.js)"   -> ok
   Navigation is intercepted through the test seam of js/forms.js (GroMushForms.navigate), as in tools/func.js.
   Steps: ?formule=BistroBox preselects BistroBox; the page shows no price and no published terms (R8); an empty
   submit opens no mail and marks the required fields (formula, business, rhythm, volume, name, email) with focus on
   the first; a filled form opens one mailto to info@gromush.be whose subject names the formula and whose body has
   the formula, business, rhythm, volume and contact details. */
(async()=>{
const w=t=>new Promise(r=>setTimeout(r,t));const $=s=>document.querySelector(s);const fails=[];
const ok=(c,m)=>{if(!c)fails.push(m)};
const urls=[];
if(!window.GroMushForms||!GroMushForms.submitRequest){return JSON.stringify(['forms.js not loaded'])}
GroMushForms.navigate=u=>urls.push(u);
const form=$('form[data-form=horeca]');const btn=form.querySelector('[type=submit]');
const err=id=>$('#err-'+id).textContent.trim();
const set=(sel,v)=>{const e=$(sel);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))};
const q=u=>{const o={};u.slice(u.indexOf('?')+1).split('&').forEach(p=>{const i=p.indexOf('=');o[p.slice(0,i)]=decodeURIComponent(p.slice(i+1))});return o};
const main=$('main').textContent;
ok(!/€/.test(main),'the page shows a price');
ok(!/\d\s?%|winkelmarge|vanaf\s+\d+\s*kg/i.test(main),'the page publishes terms (R8)');
ok(/Voorwaarden op aanvraag/.test(main)&&/Volumekorting is mogelijk/.test(main),'terms-on-request line missing');
ok($('#f-formule').value==='BistroBox','?formule=BistroBox did not preselect: '+JSON.stringify($('#f-formule').value));
// an empty request: no mail, every required field marked, focus on the first
set('#f-formule','');
btn.click();await w(60);
ok(urls.length===0,'empty form: a mailto opened');
['formule','zaak','ritme','volume','naam','email'].forEach(id=>ok(err(id)!==''&&$('#f-'+id).getAttribute('aria-invalid')==='true','empty form: no error on '+id));
ok(document.activeElement===$('#f-formule'),'empty form: focus not on the formula but '+(document.activeElement&&document.activeElement.id));
ok(err('tel')==='','the optional phone shows an error');
// a valid request
set('#f-formule','ProBox');set('#f-zaak','Hotel De Polder');set('#f-ritme','Tweewekelijks');set('#f-volume','5 kg per week');
set('#f-naam','An Claeys');set('#f-email','an@voorbeeld.be');set('#f-tel','0470 12 34 56');set('#f-gemeente','Brugge');
btn.click();await w(80);
ok(urls.length===1,'valid request: '+urls.length+' mailto URLs');
const u=urls[0]||'';const p=q(u);const body=p.body||'';
ok(u.startsWith('mailto:info@gromush.be?'),'recipient: '+u.slice(0,40));
ok(/Aanvraag partnerformule/.test(p.subject||'')&&/ProBox/.test(p.subject||''),'subject: '+p.subject);
['Formule: ProBox','Zaak: Hotel De Polder','Leveringsritme: Tweewekelijks','Geschat volume: 5 kg per week','Naam: An Claeys','E-mail: an@voorbeeld.be','Telefoon: 0470 12 34 56','Gemeente: Brugge']
 .forEach(s=>ok(body.includes(s),'body misses '+JSON.stringify(s)));
return fails.length?JSON.stringify(fails):'ok';
})()
