/* Pen strike check for the audience checklist note (v2 S1; PRD R17, AC13; plan AD24; js/strike.js). Run via check.py,
   once with motion and once with reduced motion:
     python3 -I tools/check.py <url>/voor-wie/chefs/ 390 "$(cat tools/strike.js)"
     REDUCED_MOTION=1 python3 -I tools/check.py <url>/voor-wie/chefs/ 390 "$(cat tools/strike.js)"
   Another question: pass  "window.STRIKE_Q='Hoe verloopt de levering?'"  as an expression before the probe
   (default "Hoe lang blijven ze vers?", AC13's question).
   Steps (AC13): at the top of the page, wait 1.5 s: no question is struck. Jump (no smooth scroll) so the question's
   answering section is centred in the viewport and stay 1.2 s: the question is struck, and no question that points at
   another section is struck (questions sharing that section strike with it). Also checks: the strike happened 0.8 to
   1.3 s after the section came into view (the ~1 s dwell, in both modes); the line is an aria-hidden SVG with one
   path per text line, fully drawn at the end; the path's transition-duration is 0s under prefers-reduced-motion and
   above 0s with motion, and with motion the line was still drawing shortly after the strike (animated); scrolling
   back to the top does not undo it.
   Prints "strike ok <mode> before=0 after=<n> dwell=<s>s transition=<t>" or "strike FAIL: ..." with the details. */
(async () => {
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  document.documentElement.style.scrollBehavior = 'auto';
  await document.fonts.ready;
  const want = (window.STRIKE_Q || 'Hoe lang blijven ze vers?').trim();
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mode = reduced ? 'reduced-motion' : 'motion';
  const fails = [];
  const list = document.querySelector('.aud-questions[data-strike]');
  if (!list) return 'strike FAIL: no .aud-questions[data-strike] on the page';
  const items = [...list.children];
  const text = (li) => li.textContent.replace(/\s+/g, ' ').trim();
  const struck = () => items.filter((li) => li.classList.contains('is-struck'));
  const li = items.find((x) => text(x) === want);
  if (!li) return 'strike FAIL: no question "' + want + '" in ' + JSON.stringify(items.map(text));
  const link = li.querySelector('a[href^="#"]');
  const target = link && document.getElementById(link.getAttribute('href').slice(1));
  if (!target) return 'strike FAIL: question has no answering section';
  const section = target.closest('section') || target;
  const sameSection = (x) => {
    const a = x.querySelector('a[href^="#"]');
    const t = a && document.getElementById(a.getAttribute('href').slice(1));
    return t && (t.closest('section') || t) === section;
  };

  scrollTo(0, 0);
  await wait(1500);
  const before = struck().length;
  if (before !== 0) fails.push('before scrolling: ' + before + ' struck ' + JSON.stringify(struck().map(text)));

  let struckAt = 0;
  const mo = new MutationObserver(() => { if (!struckAt && li.classList.contains('is-struck')) struckAt = performance.now(); });
  mo.observe(li, { attributes: true, attributeFilter: ['class'] });
  const r = section.getBoundingClientRect();
  scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2);
  const shownAt = performance.now();
  await wait(1150);
  let animated = null;
  const path = li.querySelector('.strike-svg path');
  if (path && !reduced) {
    const off = parseFloat(getComputedStyle(path).strokeDashoffset);
    animated = off > 0.02; /* still drawing ~150 ms after the strike started */
  }
  await wait(900);
  mo.disconnect();

  const after = struck();
  const wrong = after.filter((x) => x !== li && !sameSection(x));
  if (!li.classList.contains('is-struck')) fails.push('question not struck after dwelling on its section');
  if (wrong.length) fails.push('unread questions struck: ' + JSON.stringify(wrong.map(text)));
  const dwell = struckAt ? (struckAt - shownAt) / 1000 : null;
  if (dwell !== null && (dwell < 0.8 || dwell > 1.3)) fails.push('dwell ' + dwell.toFixed(2) + ' s, expected about 1 s');

  const svg = li.querySelector('.strike-svg');
  if (!svg) fails.push('no strike SVG');
  else {
    if (svg.getAttribute('aria-hidden') !== 'true') fails.push('strike SVG not aria-hidden');
    const paths = [...svg.querySelectorAll('path')];
    if (!paths.length) fails.push('strike SVG has no path');
    paths.forEach((p) => { const o = parseFloat(getComputedStyle(p).strokeDashoffset); if (o > 0.001) fails.push('line not fully drawn (offset ' + o + ')'); });
  }
  const dur = path ? getComputedStyle(path).transitionDuration : 'none';
  if (reduced && dur !== '0s') fails.push('reduced motion: transition-duration ' + dur + ', expected 0s');
  if (!reduced && (dur === '0s' || dur === 'none')) fails.push('motion: no transition on the line');
  if (!reduced && animated === false) fails.push('motion: the line did not animate');

  scrollTo(0, 0);
  await wait(400);
  if (!li.classList.contains('is-struck')) fails.push('scrolling back undid the strike');

  const lines = svg ? svg.querySelectorAll('path').length : 0;
  return fails.length
    ? 'strike FAIL: ' + mode + ' ' + fails.join('; ')
    : 'strike ok ' + mode + ' before=' + before + ' after=' + after.length + ' (' + JSON.stringify(after.map(text)) + ') dwell=' +
      (dwell === null ? '?' : dwell.toFixed(2)) + 's transition=' + dur + ' lines=' + lines + (animated ? ' animated' : '');
})()
