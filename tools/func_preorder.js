/* Scripted checks of the Bestel pre-order (v2 S9; PRD R9, R9a, R10, R11, R12; AC6, AC7, AC8, AC9, AC18; plan S9
   gate). Driven by tools/func_preorder.py, which loads a page, sets window.__phase and evaluates this file; each
   phase returns "ok" or a JSON list of failures. Navigation of the mailto is intercepted through the test seam of
   js/forms.js (GroMushForms.navigate); the clock through js/preorder.js (GroMushPreorder.now).
   Phases:
     bestel     /bestel/: AC18 (both channels, WhatsApp = site.json whatsapp, Lekker van Hier link, vaste afname links
                to Horeca or, until S12, the contact form), R12 copy (no automatic confirmation; Anthony confirms;
                transfer or cash), varieties grouped Classic, Select, Exclusive with a product link each; AC7 (empty
                submit: errors next to name, email, varieties, no mail, focus on the first invalid field); AC6 (two
                varieties, quantity, pick-up point, name, email: one mailto to info@gromush.be with every field and the
                round close in the body); after the hand-off the list is empty.
     tick       /bestel/: clear the list, tick Blanco Mush; the header badge says 1.
     product    /zwammen/blanco-mush/: AC8: the toggle shows the state ("op je pre-order"), the badge says 1.
     back       /bestel/: Blanco Mush is still ticked; "Wis mijn keuze" empties the list and the ticks.
     cleared    /zwammen/blanco-mush/: the toggle is off; clicking it puts Blanco on the list.
     ticked     /bestel/: ticked from the product page toggle.
     dst        any page with preorder.js: the round computation across both DST changes and February.
     clock      /bestel/: AC9 part 1: the clock set one minute before the current close; returns the close it shows.
     rollover   (same page, 61 s later) AC9 part 2: the next round is shown, the digits count down from it. */
(async()=>{
const w=t=>new Promise(r=>setTimeout(r,t));const $=s=>document.querySelector(s);const fails=[];
const ok=(c,m)=>{if(!c)fails.push(m)};
const done=()=>fails.length?JSON.stringify(fails):'ok';
const P=window.GroMushPreorder;if(!P)return JSON.stringify(['preorder.js not loaded']);
const phase=window.__phase;
const badge=$('[data-preorder-count]');const badgeN=()=>badge&&!badge.hidden?badge.querySelector('[data-n]').textContent:'hidden';
const set=(sel,v)=>{const e=$(sel);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))};
const q=u=>{const o={};u.slice(u.indexOf('?')+1).split('&').forEach(p=>{const i=p.indexOf('=');o[p.slice(0,i)]=decodeURIComponent(p.slice(i+1))});return o};
const pickBox=s=>$('[data-preorder-pick] input[data-slug="'+s+'"]');
if(phase==='bestel'){
  if(!window.GroMushForms)return JSON.stringify(['forms.js not loaded']);
  localStorage.removeItem(P.KEY);
  const urls=[];GroMushForms.navigate=u=>urls.push(u);
  const main=$('main').textContent.replace(/\s+/g,' ');
  // AC18, R9a
  ok(/Kanaal 1/.test(main)&&/Pre-order/.test(main)&&/Kanaal 2/.test(main)&&/Vaste afname/.test(main),'AC18: both channels not shown');
  ok(!!$('main a[href="https://wa.me/32499242359"]'),'AC18: no WhatsApp link to site.json whatsapp');
  ok(!!$('main a[href^="https://shop.lekkervanhier.be/webshop"]'),'AC18: no Lekker van Hier link');
  const va=[...document.querySelectorAll('.po-channel')].find(a=>/Vaste afname/.test(a.textContent));
  ok(va&&va.querySelector('a[href="/bestel/horeca/"], a[href^="/contact/?reden=chef-restaurant"]'),'AC18: vaste afname does not link to Horeca (or, until S12, the contact form)');
  // R12
  ok(!/bevestiging per e-?mail|automatisch|wordt geregistreerd|ontvang je een bevestiging/i.test(main),'R12: the page promises an automatic confirmation');
  ok(/Anthony bevestigt/.test(main)&&/overschrijving of cash/.test(main),'R12: no personal confirmation or payment line');
  // R9: grouped by tier, each linked
  const tiers=[...document.querySelectorAll('.po-tier .po-tier-name')].map(l=>l.textContent.trim());
  ok(tiers.join()==='Classic,Select,Exclusive','R9: tiers '+tiers);
  const items=[...document.querySelectorAll('.po-item')];
  ok(items.length>=2&&items.every(i=>i.querySelector('a.po-more[href^="/zwammen/"]')),'R9: a variety without a product link');
  ok(!pickBox('solar-mush'),'R4: a binnenkort variety (Solar Mush) can be picked');
  // AC7
  const form=$('form[data-form=preorder]');const btn=form.querySelector('[type=submit]');
  btn.click();await w(80);
  ok(urls.length===0,'AC7: a mailto opened with empty fields');
  ok($('#err-naam').textContent.trim()!==''&&$('#err-email').textContent.trim()!==''&&$('#err-soorten').textContent.trim()!=='','AC7: an error is missing (naam/email/soorten)');
  ok(document.activeElement===pickBox('blanco-mush')||document.activeElement===$('#f-naam')||(document.activeElement&&document.activeElement.closest('[data-preorder-pick]')),'AC7: focus not on the first invalid field but '+(document.activeElement&&document.activeElement.id));
  ok((pickBox('blanco-mush').getAttribute('aria-describedby')||'').includes('err-soorten'),'AC7: varieties error not tied with aria-describedby');
  // the error clears on a tick
  pickBox('blanco-mush').click();await w(30);
  ok($('#err-soorten').textContent.trim()==='','the varieties error stays after a tick');
  // AC6
  pickBox('azurri-mush').click();await w(30);
  ok(JSON.stringify(P.list())==='["blanco-mush","azurri-mush"]','R10: the list is '+JSON.stringify(P.list()));
  ok(badgeN()==='2','badge after two ticks: '+badgeN());
  set('#f-hoeveelheid','1 kg');set('#f-levering','Afhalen bij Polderveld (particulieren)');
  set('#f-naam','An Peeters');set('#f-email','an@voorbeeld.be');set('#f-tel','0470 12 34 56');set('#f-bericht','Graag rond de middag.');
  btn.click();await w(80);
  ok(urls.length===1,'AC6: expected one mailto, got '+urls.length);
  if(urls.length){
    const u=urls[0];const o=q(u);const body=o.body||'';
    ok(u.startsWith('mailto:info@gromush.be?'),'AC6: recipient '+u.slice(0,40));
    ok(o.subject==='Pre-order','AC6: subject '+o.subject);
    for(const line of ['Soorten: Blanco Mush, Azurri Mush','Hoeveelheid: 1 kg','Afhalen of levering: Afhalen bij Polderveld (particulieren)','Naam: An Peeters','E-mail: an@voorbeeld.be','Telefoon: 0470 12 34 56','Graag rond de middag.'])ok(body.includes(line),'AC6: body misses '+JSON.stringify(line));
    ok(/Bestelronde: sluit op \S+ \d+ \S+ \d{4} om 23:59/.test(body),'AC6: body has no round close line: '+JSON.stringify(body.slice(-120)));
  }
  ok(P.list().length===0,'R10: the list is not emptied after sending');
  ok(badgeN()==='hidden','badge not hidden after sending: '+badgeN());
  return done();
}
if(phase==='tick'){
  localStorage.removeItem(P.KEY);
  window.dispatchEvent(new StorageEvent('storage',{key:P.KEY}));
  [...document.querySelectorAll('[data-preorder-pick] input')].forEach(c=>{if(c.checked)c.click()});
  pickBox('blanco-mush').click();await w(30);
  ok(JSON.stringify(P.list())==='["blanco-mush"]','tick: list '+JSON.stringify(P.list()));
  ok(badgeN()==='1','tick: badge '+badgeN());
  return done();
}
if(phase==='product'||phase==='cleared'){
  const t=$('[data-preorder-toggle]');const st=$('.pd-toggle-state');
  ok(t&&!t.hidden,'the toggle is not shown');
  if(!t)return done();
  const on=phase==='product';
  const shown=st&&!st.querySelector('[data-state-body]').hidden;
  ok(on?(/op je pre-order/i.test(st.textContent)&&shown&&t.textContent.trim()==='Haal van mijn pre-order'):(!shown&&t.textContent.trim()==='Zet op mijn pre-order'),
     phase+': toggle '+JSON.stringify(t.textContent.trim())+' state shown '+shown);
  ok(badgeN()===(on?'1':'hidden'),phase+': badge '+badgeN());
  if(!on){t.click();await w(30);ok(JSON.stringify(P.list())==='["blanco-mush"]','toggle did not add: '+JSON.stringify(P.list()));
    ok(/op je pre-order/i.test(st.textContent)&&!st.querySelector('[data-state-body]').hidden,'toggle state not shown after click');}
  return done();
}
if(phase==='back'){
  ok(pickBox('blanco-mush').checked,'AC8: Blanco Mush not ticked on return');
  const clear=$('[data-preorder-clear]');ok(clear&&!clear.closest('[hidden]'),'no visible clear button');
  if(clear){clear.click();await w(30);}
  ok(P.list().length===0&&!localStorage.getItem(P.KEY),'AC8: clear left '+JSON.stringify(P.list()));
  ok(!pickBox('blanco-mush').checked,'AC8: tick stays after clear');
  ok(badgeN()==='hidden','badge after clear '+badgeN());
  return done();
}
if(phase==='ticked'){
  ok(pickBox('blanco-mush').checked,'the product toggle did not tick Blanco on Bestel');
  localStorage.removeItem(P.KEY);
  return done();
}
if(phase==='dst'){
  const rule={close_days:[15,30],close_time:'23:59',timezone:'Europe/Brussels'};
  const iso=ms=>new Date(ms).toISOString().slice(0,16)+'Z';
  const cases=[
    ['2027-03-28T00:30:00Z',['2027-03-30T21:59Z','2027-04-15T21:59Z']],  // spring forward (28 Mar 2027): CEST
    ['2027-03-15T22:58:00Z',['2027-03-15T22:59Z','2027-03-30T21:59Z']],  // one minute before a CET close
    ['2026-10-25T00:30:00Z',['2026-10-30T22:59Z','2026-11-15T22:59Z']],  // fall back (25 Oct 2026): CET
    ['2026-10-15T21:58:00Z',['2026-10-15T21:59Z','2026-10-30T22:59Z']],  // CEST close, then CET close
    ['2027-02-16T10:00:00Z',['2027-02-28T22:59Z','2027-03-15T22:59Z']],  // February: the last day
    ['2028-02-16T10:00:00Z',['2028-02-29T22:59Z','2028-03-15T22:59Z']],  // leap year
    ['2026-12-30T22:59:30Z',['2027-01-15T22:59Z','2027-01-30T22:59Z']],  // after the December close: next year
  ];
  for(const [now,want] of cases){const got=P.closes(rule,Date.parse(now),2).map(iso);ok(JSON.stringify(got)===JSON.stringify(want),'closes after '+now+': '+got)}
  ok(P.label(Date.parse('2026-12-30T22:59:00Z'),'Europe/Brussels',true)==='woensdag 30 december 2026','label '+P.label(Date.parse('2026-12-30T22:59:00Z'),'Europe/Brussels',true));
  return done();
}
if(phase==='clock'){
  const el=$('[data-countdown]');
  const close=Date.parse(el.getAttribute('data-cd-close'));
  const off=close-60000-Date.now();
  P.now=()=>Date.now()+off;P.refresh();await w(1100);
  window.__firstClose=el.getAttribute('data-cd-close');window.__firstDate=$('[data-cd-date]').textContent;
  const m=$('[data-cd="m"]').textContent,d=$('[data-cd="d"]').textContent,h=$('[data-cd="h"]').textContent;
  ok(d==='00'&&h==='00'&&(m==='00'||m==='01'),'AC9: one minute before close shows '+d+':'+h+':'+m);
  ok(!$('[data-cd-digits]').hidden,'digits hidden with JS');
  return done();
}
if(phase==='rollover'){
  const el=$('[data-countdown]');
  ok(el.getAttribute('data-cd-close')!==window.__firstClose,'AC9: no rollover: still '+el.getAttribute('data-cd-close'));
  ok($('[data-cd-date]').textContent!==window.__firstDate,'AC9: the close date text did not change: '+$('[data-cd-date]').textContent);
  ok(parseInt($('[data-cd="d"]').textContent,10)>=12,'AC9: the digits do not count to the next round: '+$('[data-cd="d"]').textContent);
  ok($('[data-cd-round="0"]').textContent===P.label(Date.parse(el.getAttribute('data-cd-close')),'Europe/Brussels',false),'AC9: the rounds list did not roll over');
  ok(/Bestelronde|sluit op/.test($('form[data-form=preorder]').getAttribute('data-note'))&&$('form[data-form=preorder]').getAttribute('data-note').includes($('[data-cd-date]').textContent),'AC9: the mail line did not follow the new round');
  return done();
}
return JSON.stringify(['unknown phase '+phase]);
})()
