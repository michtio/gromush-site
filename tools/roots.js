/* Voedselbos roots check (v2 S14; PRD R18, P8; partials/roots.html, js/roots.js, css/natuur.css). Run via check.py,
   once with motion and once with reduced motion:
     python3 -I tools/check.py <url>/kwekerij/voedselbos/ 390 "$(cat tools/roots.js)"
     REDUCED_MOTION=1 python3 -I tools/check.py <url>/kwekerij/voedselbos/ 390 "$(cat tools/roots.js)"
   Reduced motion (the S14 gate): at the top of the page, before the figure was ever in view, every root and hypha is
   fully drawn (stroke-dashoffset 0), the meeting dots are visible, and every transition-duration computes to 0s.
   Motion: at the top, the figure is out of view and nothing is drawn; scrolled into view, 0.5 s later the lines are
   drawing (some dashoffset strictly between 0 and 1, transition above 0s); 4 s later everything is drawn and the dots
   show; scrolling back to the top does not undo it.
   Prints "roots ok <mode> paths=<n> ..." or "roots FAIL: ..." with the details. */
(async () => {
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  document.documentElement.style.scrollBehavior = 'auto';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mode = reduced ? 'reduced-motion' : 'motion';
  const fig = document.querySelector('[data-roots]');
  if (!fig) return 'roots FAIL: no [data-roots] figure';
  const paths = [...fig.querySelectorAll('.roots-root, .roots-hypha')];
  const dots = [...fig.querySelectorAll('.roots-meet circle')];
  if (paths.length < 20 || dots.length < 1) return 'roots FAIL: ' + paths.length + ' paths, ' + dots.length + ' dots';
  const off = (p) => parseFloat(getComputedStyle(p).strokeDashoffset);
  const dur = (p) => getComputedStyle(p).transitionDuration.split(',').map(parseFloat);
  const drawn = () => paths.every((p) => off(p) < 0.001);
  const none = () => paths.every((p) => off(p) > 0.999);
  const dotsOn = () => dots.every((c) => parseFloat(getComputedStyle(c).opacity) > 0.99);
  const fails = [];

  scrollTo(0, 0);
  await wait(600);
  const r0 = fig.getBoundingClientRect();
  if (r0.top < innerHeight) return 'roots FAIL: the figure is in view at the top of the page (top ' + Math.round(r0.top) + ')';

  if (reduced) {
    if (!drawn()) fails.push('not drawn at load: ' + paths.filter((p) => off(p) >= 0.001).length + ' paths undrawn');
    if (!dotsOn()) fails.push('meeting dots hidden at load');
    const moving = paths.filter((p) => dur(p).some((d) => d > 0)).length;
    if (moving) fails.push(moving + ' paths with a transition');
    const r = fig.getBoundingClientRect();
    scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2);
    await wait(300);
    if (!drawn()) fails.push('undrawn after scrolling in');
    return fails.length ? 'roots FAIL: ' + mode + ': ' + fails.join('; ')
      : 'roots ok ' + mode + ' paths=' + paths.length + ' drawn_at_load=true transition=0s';
  }

  if (!none()) fails.push('drawn before it came into view: ' + paths.filter((p) => off(p) <= 0.999).length + ' paths');
  if (fig.classList.contains('is-grown')) fails.push('is-grown before it came into view');
  const r = fig.getBoundingClientRect();
  scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2);
  await wait(500);
  const mid = paths.filter((p) => off(p) > 0.001 && off(p) < 0.999).length;
  if (!mid) fails.push('no line drawing 0.5 s after it came into view');
  if (!paths.every((p) => dur(p)[0] > 0)) fails.push('a path without a transition');
  await wait(4000);
  if (!drawn()) fails.push('not fully drawn 4.5 s after it came into view: ' + paths.filter((p) => off(p) >= 0.001).length);
  if (!dotsOn()) fails.push('meeting dots hidden at the end');
  scrollTo(0, 0);
  await wait(400);
  if (!drawn() || !fig.classList.contains('is-grown')) fails.push('undone after scrolling back');
  return fails.length ? 'roots FAIL: ' + mode + ': ' + fails.join('; ')
    : 'roots ok ' + mode + ' paths=' + paths.length + ' drawing_at_0.5s=' + mid + ' drawn_at_4.5s=true kept=true';
})()
