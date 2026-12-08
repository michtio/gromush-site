/* Pen strike on the audience checklist note (v2 PRD R17, plan AD24; layouts/audience.html, .aud-questions[data-strike]).
   Each question links to the section that answers it (href="#id"). Once that section has been read (in view, about
   1 s without leaving), the question gets class "is-struck" and a hand-drawn ink line through its text: one wavy SVG
   path per text line, drawn by a stroke-dashoffset transition (site.css .strike-svg). Data-driven: the target comes
   from the link, so copy changes keep working. A question without a link (or whose target is missing) is struck once
   the item itself has been fully in view for about 1 s.
   "Read": the target is intersected inside the reading band (the viewport minus its top and bottom 20 %), and either
   half of the target is inside the band or the target covers 80 % of the band (a tall section).
   Once per page load: nothing is undone on scrolling back. With prefers-reduced-motion the CSS turns the transition
   off, so the line appears at the same moment without animation. Without JS nothing is struck (no SVG, no class).
   The SVG is aria-hidden: the strike is a visual reading aid; links and arrows keep working as before. */
(function () {
  'use strict';
  var lists = document.querySelectorAll('[data-strike]');
  if (!lists.length || !('IntersectionObserver' in window)) return;

  var DWELL = 1000;
  var SVGNS = 'http://www.w3.org/2000/svg';
  var thresholds = [];
  for (var t = 0; t <= 20; t++) thresholds.push(t / 20);

  /* a slightly wavy line from x0 to x1 around y; variant picks one of a few hand shapes so no two look alike */
  function handLine(x0, x1, y, variant) {
    var w = x1 - x0;
    var shapes = [
      [-1.2, 1.4, -0.6, 0.9, 0.4],
      [0.8, -1.5, 1.1, -0.4, -0.8],
      [-0.4, 0.9, -1.6, 1.2, 0.6]
    ];
    var s = shapes[variant % shapes.length];
    var a = x0 - 3, b = x1 + 4;
    return 'M' + a.toFixed(1) + ' ' + (y + s[0]).toFixed(1) +
      ' C' + (x0 + w * 0.22).toFixed(1) + ' ' + (y + s[1]).toFixed(1) +
      ' ' + (x0 + w * 0.38).toFixed(1) + ' ' + (y + s[2]).toFixed(1) +
      ' ' + (x0 + w * 0.55).toFixed(1) + ' ' + (y + s[3] * 0.5).toFixed(1) +
      ' S' + (x0 + w * 0.86).toFixed(1) + ' ' + (y + s[3]).toFixed(1) +
      ' ' + b.toFixed(1) + ' ' + (y + s[4]).toFixed(1);
  }

  /* the text of a question: the link's span, or the item's own text */
  function textNodeOf(li) {
    var el = li.querySelector('a span') || li;
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    var n, nodes = [];
    while ((n = walker.nextNode())) if (n.textContent.trim()) nodes.push(n);
    return nodes;
  }

  /* draw (or redraw) the strike of one item, in the item's own coordinates, one path per rendered text line */
  function draw(li, variant) {
    var old = li.querySelector('.strike-svg');
    if (old) old.remove();
    var box = li.getBoundingClientRect();
    var range = document.createRange();
    var rows = [];
    textNodeOf(li).forEach(function (node) {
      range.selectNodeContents(node);
      Array.prototype.forEach.call(range.getClientRects(), function (r) {
        if (r.width < 2) return;
        var cy = r.top + r.height / 2;
        var row = rows.filter(function (x) { return Math.abs(x.cy - cy) < r.height / 2; })[0];
        if (row) { row.l = Math.min(row.l, r.left); row.r = Math.max(row.r, r.right); }
        else rows.push({ cy: cy, l: r.left, r: r.right, h: r.height });
      });
    });
    var svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('class', 'strike-svg');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    rows.forEach(function (row, i) {
      var p = document.createElementNS(SVGNS, 'path');
      /* through the middle of the lowercase letters: the line box centre sits near the baseline in Young Serif */
      var y = row.cy - box.top - row.h * 0.14;
      p.setAttribute('d', handLine(row.l - box.left, row.r - box.left, y, variant + i));
      p.setAttribute('pathLength', '1');
      svg.appendChild(p);
    });
    li.appendChild(svg);
    return svg;
  }

  function strike(item) {
    if (item.done) return;
    item.done = true;
    draw(item.li, item.variant);
    item.li.getBoundingClientRect(); /* commit the undrawn state, so the transition runs */
    requestAnimationFrame(function () { item.li.classList.add('is-struck'); });
  }

  var items = [];
  Array.prototype.forEach.call(lists, function (list) {
    Array.prototype.forEach.call(list.children, function (li, i) {
      var link = li.querySelector('a[href^="#"]');
      var target = link ? document.getElementById(decodeURIComponent(link.getAttribute('href').slice(1))) : null;
      var watch = target ? (target.closest('section') || target) : li;
      items.push({ li: li, watch: watch, own: !target, variant: i, done: false });
    });
  });

  /* one observer per mode; each watched element keeps its own dwell timer for all the items that point at it */
  var timers = new Map();
  function handle(entries, own) {
    entries.forEach(function (e) {
      var band = e.rootBounds;
      var read = own
        ? e.isIntersecting && e.intersectionRatio >= 0.99
        : e.isIntersecting && (e.intersectionRatio >= 0.5 || (band && e.intersectionRect.height >= band.height * 0.8));
      var key = e.target;
      if (read && !timers.has(key)) {
        timers.set(key, setTimeout(function () {
          items.forEach(function (it) { if (it.watch === key && it.own === own) strike(it); });
        }, DWELL));
      } else if (!read && timers.has(key)) {
        clearTimeout(timers.get(key));
        timers.delete(key);
      }
    });
  }
  var sectionObserver = new IntersectionObserver(function (es) { handle(es, false); },
    { rootMargin: '-20% 0px -20% 0px', threshold: thresholds });
  var itemObserver = new IntersectionObserver(function (es) { handle(es, true); }, { threshold: [0, 0.99, 1] });
  items.forEach(function (it) { (it.own ? itemObserver : sectionObserver).observe(it.watch); });

  /* text reflows (resize, font load, zoom): redraw the strikes already made, without animating them again */
  var resizeTimer;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      items.forEach(function (it) {
        if (!it.done) return;
        var svg = draw(it.li, it.variant);
        Array.prototype.forEach.call(svg.querySelectorAll('path'), function (p) { p.style.transition = 'none'; });
      });
    }, 150);
  });
})();
