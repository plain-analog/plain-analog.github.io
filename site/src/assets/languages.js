/* Native <details> language menu enhancement: outside-click, Escape, and localStorage persistence. */
(function () {
  'use strict';
  document.querySelectorAll('.language-menu').forEach(function (menu) {
    var summary = menu.querySelector('summary');
    document.addEventListener('click', function (event) {
      if (!menu.contains(event.target)) menu.open = false;
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && menu.open) {
        event.preventDefault();
        menu.open = false;
        summary.focus();
      }
    });
    menu.querySelectorAll('[data-lang-link]').forEach(function (link) {
      link.addEventListener('click', function () {
        try {
          localStorage.setItem('plain-analog-site-language', link.dataset.language);
        } catch (err) { /* ignore storage restrictions */ }
      });
    });
  });
}());
