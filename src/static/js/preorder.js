/* GroMush pre-order list and round countdown (v2 S9; PRD R9, R10, R11; plan AD22, AD23). Loaded on every page.
   1. The list (AD22): one localStorage key, "gromush.preorder.v1", a JSON list of variety slugs. Nothing leaves the
      browser except through the Bestel mailto. Only slugs of varieties on offer count (the header badge carries them
      in data-orderable, so a variety that went out of season drops off by itself). A "storage" event keeps open tabs
      in sync. Without localStorage (private mode, blocked) everything still works on the page, it is just not kept.
      - Header: [data-preorder-count] on the Bestel nav item shows how many varieties are on the list (hidden at 0).
      - Product page: [data-preorder-toggle][data-slug] (hidden without JS) adds or removes its variety;
        [data-preorder-state] next to it says "Op je pre-order" with a link to Bestel while it is on the list.
      - Bestel: the checkboxes in [data-preorder-pick] start from the list and write every change back;
        [data-preorder-clear] empties the list and the ticks; after the mailto hand-off ("gromush:handoff", fired by
        js/forms.js) the list is emptied (R10: "until they send or clear it"), the ticks stay for "Pas je aanvraag aan".
   2. The countdown (AD23, R11): [data-countdown] carries the rule (data-close-days "15,30", data-close-time "23:59",
      data-tz "Europe/Brussels"). Rounds close on those days at that wall-clock time in that zone; a day past the end
      of the month falls on its last day (February). No delivery date is computed. The digits tick every second and
      roll over to the next round when one closes, without a reload. The build renders the next closes as text, which
      is what a visitor without JS sees. A pause button stops the ticking (WCAG 2.2.2). A form with data-round-text
      gets the current close in its mail line (data-note).
   Test seams: GroMushPreorder.now() (the clock; tools/func_preorder.js shifts it), .closes(rule, ms, n), .refresh(),
   .list(), .KEY. */
(function () {
  'use strict';
  var KEY = 'gromush.preorder.v1';
  var api = window.GroMushPreorder = window.GroMushPreorder || {};
  api.KEY = KEY;
  api.now = api.now || function () { return Date.now(); };

  /* ---------- 1. the list ---------- */
  var badge = document.querySelector('[data-preorder-count]');
  var orderable = badge ? (badge.getAttribute('data-orderable') || '').split(',').filter(Boolean) : null;
  var memory = [];

  function clean(list) {
    var seen = {};
    return (Array.isArray(list) ? list : []).filter(function (s) {
      if (typeof s !== 'string' || seen[s] || (orderable && orderable.indexOf(s) < 0)) return false;
      seen[s] = true;
      return true;
    });
  }
  function read() {
    try {
      var raw = window.localStorage.getItem(KEY);
      return clean(raw ? JSON.parse(raw) : []);
    } catch (e) { return clean(memory); }
  }
  function write(list) {
    memory = clean(list);
    try {
      if (memory.length) window.localStorage.setItem(KEY, JSON.stringify(memory));
      else window.localStorage.removeItem(KEY);
    } catch (e) { /* not kept: the page still works */ }
    render();
  }
  function has(slug) { return read().indexOf(slug) >= 0; }
  function set(slug, on) {
    var list = read().filter(function (s) { return s !== slug; });
    if (on) list.push(slug);
    write(list);
  }
  api.list = read;

  var toggles = Array.prototype.slice.call(document.querySelectorAll('[data-preorder-toggle]'));
  var pick = document.querySelector('[data-preorder-pick]');
  var picks = pick ? Array.prototype.slice.call(pick.querySelectorAll('input[type=checkbox][data-slug]')) : [];
  var tools = pick ? pick.querySelector('[data-preorder-tools]') : null;
  var summary = pick ? pick.querySelector('[data-preorder-summary]') : null;

  function render() {
    var list = read();
    if (badge) {
      var n = badge.querySelector('[data-n]');
      if (n) n.textContent = String(list.length);
      badge.hidden = list.length === 0;
    }
    toggles.forEach(function (btn) {
      var on = list.indexOf(btn.getAttribute('data-slug')) >= 0;
      btn.textContent = on ? (btn.getAttribute('data-label-on') || '') : (btn.getAttribute('data-label-off') || '');
      btn.classList.toggle('is-on', on);
      var state = document.getElementById(btn.getAttribute('data-state') || '');
      var body = state && (state.querySelector('[data-state-body]') || state);
      if (body) body.hidden = !on;
    });
    picks.forEach(function (c) { c.checked = list.indexOf(c.getAttribute('data-slug')) >= 0; });
    if (summary) {
      var k = picks.filter(function (c) { return c.checked; }).length;
      summary.textContent = k ? (k === 1 ? '1 soort gekozen.' : k + ' soorten gekozen.') : '';
    }
    if (tools) tools.hidden = !list.length;
  }

  toggles.forEach(function (btn) {
    btn.hidden = false;
    btn.addEventListener('click', function () { set(btn.getAttribute('data-slug'), !has(btn.getAttribute('data-slug'))); });
  });
  /* runs after every deferred script, so after js/forms.js has applied a ?soort= pre-selection */
  function initPick() {
    if (!pick) return;
    /* a ?soort= pre-selection (js/forms.js ticks it) joins the list */
    var start = read();
    picks.forEach(function (c) { if (c.checked && start.indexOf(c.getAttribute('data-slug')) < 0) start.push(c.getAttribute('data-slug')); });
    write(start);
    picks.forEach(function (c) {
      c.addEventListener('change', function () { set(c.getAttribute('data-slug'), c.checked); });
    });
    var clear = pick.querySelector('[data-preorder-clear]');
    if (clear) clear.addEventListener('click', function () {
      write([]);
      if (picks[0]) picks[0].focus();
    });
    var form = pick.closest('form');
    if (form) form.addEventListener('gromush:handoff', function () {
      var ticks = picks.filter(function (c) { return c.checked; });
      write([]);
      ticks.forEach(function (c) { c.checked = true; }); /* kept on the page for "Pas je aanvraag aan" */
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initPick); else initPick();
  window.addEventListener('storage', function (e) { if (e.key === KEY || e.key === null) render(); });
  render();

  /* ---------- 2. rounds and countdown ---------- */
  var partsCache = {};
  function fmt(tz) {
    return partsCache[tz] || (partsCache[tz] = new Intl.DateTimeFormat('en-US', {
      timeZone: tz, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric',
      hour: 'numeric', minute: 'numeric', second: 'numeric'}));
  }
  function wall(ms, tz) {
    var o = {};
    fmt(tz).formatToParts(new Date(ms)).forEach(function (p) { if (p.type !== 'literal') o[p.type] = parseInt(p.value, 10); });
    return o;
  }
  function offset(ms, tz) {
    var w = wall(ms, tz);
    return Date.UTC(w.year, w.month - 1, w.day, w.hour % 24, w.minute, w.second) - Math.floor(ms / 1000) * 1000;
  }
  /* the UTC instant of a wall-clock time in tz */
  function instant(y, m, d, hh, mm, tz) {
    var guess = Date.UTC(y, m - 1, d, hh, mm);
    var t = guess - offset(guess, tz);
    var off2 = offset(t, tz);
    return guess - off2;
  }
  /* the next n closes strictly after ms: [UTC ms, ...] */
  function closes(rule, ms, n) {
    var w = wall(ms, rule.tz), y = w.year, m = w.month, out = [];
    var hm = rule.time.split(':');
    for (var guard = 0; out.length < n && guard < 36; guard++) {
      var last = new Date(Date.UTC(y, m, 0)).getUTCDate();
      var days = rule.days.map(function (d) { return Math.min(d, last); })
        .filter(function (d, i, a) { return a.indexOf(d) === i; }).sort(function (a, b) { return a - b; });
      for (var i = 0; i < days.length && out.length < n; i++) {
        var t = instant(y, m, days[i], parseInt(hm[0], 10), parseInt(hm[1], 10), rule.tz);
        if (t > ms) out.push(t);
      }
      m += 1;
      if (m > 12) { m = 1; y += 1; }
    }
    return out;
  }
  api.closes = function (rule, ms, n) {
    return closes({days: rule.close_days || rule.days, time: rule.close_time || rule.time, tz: rule.timezone || rule.tz}, ms, n || 3);
  };
  function label(ms, tz, year) {
    var o = {weekday: 'long', day: 'numeric', month: 'long', timeZone: tz};
    if (year) o.year = 'numeric';
    return new Intl.DateTimeFormat('nl-BE', o).format(new Date(ms));
  }
  api.label = label;
  function two(n) { return n < 10 ? '0' + n : String(n); }

  var clocks = Array.prototype.slice.call(document.querySelectorAll('[data-countdown]')).map(function (el) {
    var rule = {
      days: (el.getAttribute('data-close-days') || '').split(',').map(function (d) { return parseInt(d, 10); }).filter(function (d) { return d > 0; }),
      time: el.getAttribute('data-close-time') || '23:59',
      tz: el.getAttribute('data-tz') || 'Europe/Brussels'
    };
    var digits = el.querySelector('[data-cd-digits]');
    if (digits) digits.hidden = false;
    var pause = el.querySelector('[data-cd-pause]');
    var clock = {el: el, rule: rule, paused: false, current: null};
    if (pause) {
      pause.hidden = false;
      pause.addEventListener('click', function () {
        clock.paused = !clock.paused;
        pause.setAttribute('aria-pressed', clock.paused ? 'true' : 'false');
        if (!clock.paused) update(clock, api.now());
      });
    }
    return clock;
  });
  var notes = Array.prototype.slice.call(document.querySelectorAll('form[data-round-text]'));

  function update(clock, now) {
    var rule = clock.rule;
    if (!rule.days.length) return;
    var next = closes(rule, now, 3);
    var el = clock.el;
    if (next[0] !== clock.current) {
      clock.current = next[0];
      el.querySelectorAll('[data-cd-date]').forEach(function (d) { d.textContent = label(next[0], rule.tz, true); });
      el.querySelectorAll('[data-cd-round]').forEach(function (r) {
        var i = parseInt(r.getAttribute('data-cd-round'), 10);
        if (next[i] !== undefined) r.textContent = label(next[i], rule.tz, false);
      });
      notes.forEach(function (f) {
        f.setAttribute('data-note', f.getAttribute('data-round-text').replace('{date}', label(next[0], rule.tz, true)).replace('{time}', rule.time));
      });
      el.setAttribute('data-cd-close', new Date(next[0]).toISOString());
    }
    if (clock.paused) return;
    var left = Math.max(0, Math.floor((next[0] - now) / 1000));
    var parts = {d: Math.floor(left / 86400), h: Math.floor(left % 86400 / 3600), m: Math.floor(left % 3600 / 60), s: left % 60};
    el.querySelectorAll('[data-cd]').forEach(function (b) { b.textContent = two(parts[b.getAttribute('data-cd')]); });
  }
  function tick() {
    var now = api.now();
    clocks.forEach(function (c) { update(c, now); });
    setTimeout(tick, 1000 - (now % 1000) + 5);
  }
  api.refresh = function () { var now = api.now(); clocks.forEach(function (c) { update(c, now); }); };
  if (clocks.length) tick();
})();
