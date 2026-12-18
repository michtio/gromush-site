/* Voedselbos roots (v2 PRD R18, P8; partials/roots.html, css/natuur.css). The tree's roots and the mushrooms' mycelium
   grow towards each other once, when the figure has come into view: this script adds "is-grown" to each [data-roots]
   figure the first time a third of it is visible, and never removes it (scrolling back does not redraw it).
   The start state (paths undrawn) exists only under html.js and prefers-reduced-motion: no-preference, so without JS,
   or with reduced motion, the roots are fully drawn from the start and nothing moves. Without IntersectionObserver the
   class is added at once. */
(function () {
  'use strict';
  var figures = document.querySelectorAll('[data-roots]');
  if (!figures.length) return;
  function grow(el) { el.classList.add('is-grown'); }
  if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    Array.prototype.forEach.call(figures, grow);
    return;
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting && e.intersectionRatio >= 0.33) {
        grow(e.target);
        io.unobserve(e.target);
      }
    });
  }, { threshold: [0, 0.33, 0.66, 1] });
  Array.prototype.forEach.call(figures, function (el) { io.observe(el); });
}());
