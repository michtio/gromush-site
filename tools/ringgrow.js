/* Homepage mycelium on load (v2 R18, P8: "bij het inladen van de pagina, géén scroll animatie"), via tools/check.py at
   1440 (the radial opening shows from 68.75em). Loads the page again in a same-size iframe that is never scrolled and
   samples the visible network (.ring-hy--l or --s) from the moment its document exists: the strands drawn (stroke-dashoffset
   0 and visible), the fine web shown (opacity 1), the medallions resolved (--o 1 or unset), at DOMContentLoaded and every
   250 ms up to 3.5 s after the iframe's navigation started.
   Prints {"scrollY":0, "fullAt":<ms or null>, "samples":[{t, drawn, fades, meds}...]} with each count as "n/total".
   Expected with motion allowed: the first sample short of full, fullAt <= 3000. With REDUCED_MOTION=1: the first sample
   already full ("ringGrow":false) and fullAt the first sample's time. */
(async () => {
  const f = document.createElement('iframe');
  f.style.cssText = 'position:fixed;left:0;top:0;width:' + innerWidth + 'px;height:' + innerHeight + 'px;border:0;opacity:.01;pointer-events:none;z-index:9999';
  const t0 = performance.now();
  f.src = location.href;
  document.body.appendChild(f);
  const count = (els, ok) => els.filter(ok).length + '/' + els.length;
  const full = s => [s.drawn, s.fades, s.meds].every(c => { const [a, b] = c.split('/'); return a === b && +b > 0; });
  const sample = () => {
    const d = f.contentDocument, w = f.contentWindow;
    if (!d || !d.querySelector('.ring-svg')) return null;
    const g = [...d.querySelectorAll('.ring-svg [class*="ring-hy--"]')].find(x => w.getComputedStyle(x).display !== 'none');
    if (!g) return null;
    const paths = [...g.querySelectorAll('path[data-b]')], fades = [...g.querySelectorAll('path[data-f]')];
    const meds = [...d.querySelectorAll('.ring-meds .med')];
    return {
      t: Math.round(performance.now() - t0),
      drawn: count(paths, p => { const cs = w.getComputedStyle(p); return cs.visibility === 'visible' && Math.abs(parseFloat(cs.strokeDashoffset) || 0) < 1e-3; }),
      fades: count(fades, p => parseFloat(w.getComputedStyle(p).opacity) > .999),
      meds: count(meds, m => parseFloat(w.getComputedStyle(m).opacity) > .999),
      ringGrow: d.documentElement.classList.contains('ring-grow'),
      scrollY: w.scrollY
    };
  };
  const samples = [];
  await new Promise(r => {
    const tick = () => {
      const s = sample();
      if (s && (!samples.length || s.t - samples[samples.length - 1].t >= 240)) samples.push(s);
      if (performance.now() - t0 > 3500) return r();
      setTimeout(tick, s ? 250 : 10);
    };
    tick();
  });
  const first = samples.find(full);
  f.remove();
  return JSON.stringify({scrollY: Math.max(...samples.map(s => s.scrollY)), fullAt: first ? first.t : null,
    samples: samples.map(({t, drawn, fades, meds, ringGrow}) => ({t, drawn, fades, meds, ringGrow}))});
})()
