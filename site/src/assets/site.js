/* PlainAnalog client script: scroll hairline, mobile menu, accessible tabs, copy buttons, file:// links. */
(function () {
  'use strict';

  var LABEL_COPIED = '<en>Copied</en>';

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function initNavAndProgress() {
    var bar = $('#progress-bar');
    function updateProgress() {
      var doc = document.documentElement;
      var denom = Math.max(1, doc.scrollHeight - doc.clientHeight);
      var frac = Math.max(0, Math.min(1, doc.scrollTop / denom));
      if (bar) bar.style.width = (frac * 100).toFixed(2) + '%';
    }
    window.addEventListener('scroll', updateProgress, { passive: true });
    updateProgress();

    var menuBtn = $('#menu-btn');
    var nav = $('#primary-nav');
    function closeMenu() {
      if (!nav || !menuBtn) return;
      nav.classList.remove('is-open');
      menuBtn.setAttribute('aria-expanded', 'false');
    }
    if (menuBtn && nav) {
      menuBtn.addEventListener('click', function () {
        var open = nav.classList.toggle('is-open');
        menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      nav.addEventListener('click', function (e) { if (e.target.closest('a')) closeMenu(); });
      document.addEventListener('click', function (e) {
        if (!nav.contains(e.target) && !menuBtn.contains(e.target)) closeMenu();
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && nav.classList.contains('is-open')) {
          closeMenu();
          menuBtn.focus();
        }
      });
    }

    /* Preserve section hash and query when switching language */
    $$('[data-lang-link]').forEach(function (a) {
      var base = a.getAttribute('href');
      a.addEventListener('click', function () {
        a.setAttribute('href', base.split(/[?#]/)[0] + location.search + location.hash);
      });
    });

    /* Local file:// browsing convenience */
    if (location.protocol === 'file:') {
      $$('a[href]').forEach(function (a) {
        var href = a.getAttribute('href');
        if (!/^([a-z]+:|#)/i.test(href) && /(^|\/)$|^\.\.?$/.test(href.split('#')[0])) {
          var parts = href.split('#');
          a.setAttribute(
            'href',
            parts[0].replace(/\/?$/, '/') + 'index.html' + (parts[1] !== undefined ? '#' + parts[1] : '')
          );
        }
      });
    }
  }

  function initTabs() {
    $$('[role="tablist"]').forEach(function (tablist) {
      var tabs = $$('[role="tab"]', tablist);
      function select(tab, focus) {
        tabs.forEach(function (t) {
          var on = t === tab;
          t.setAttribute('aria-selected', on ? 'true' : 'false');
          t.tabIndex = on ? 0 : -1;
          var panelId = t.getAttribute('aria-controls');
          if (panelId) {
            var panel = document.getElementById(panelId);
            if (panel) panel.hidden = !on;
          }
        });
        if (focus) tab.focus();
      }
      tabs.forEach(function (tab, idx) {
        tab.addEventListener('click', function () { select(tab, false); });
        tab.addEventListener('keydown', function (e) {
          var next = -1;
          if (e.key === 'ArrowRight') next = (idx + 1) % tabs.length;
          if (e.key === 'ArrowLeft') next = (idx - 1 + tabs.length) % tabs.length;
          if (e.key === 'Home') next = 0;
          if (e.key === 'End') next = tabs.length - 1;
          if (next >= 0) { e.preventDefault(); select(tabs[next], true); }
        });
      });
    });
  }

  function initCopyButtons() {
    function selectElement(el) {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    }
    $$('[data-copy]').forEach(function (btn) {
      var target = document.getElementById(btn.getAttribute('data-copy'));
      if (!target) return;
      var label = btn.querySelector('.copy-label');
      var original = label ? label.textContent : '';
      var timer = null;
      function markCopied() {
        btn.classList.add('is-done');
        if (label) label.textContent = LABEL_COPIED;
        clearTimeout(timer);
        timer = setTimeout(function () {
          btn.classList.remove('is-done');
          if (label) label.textContent = original;
        }, 1800);
      }
      btn.addEventListener('click', function () {
        var text = target.textContent.trim();
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(markCopied, function () { selectElement(target); });
        } else {
          selectElement(target);
        }
      });
    });
  }

  function initCatalogFilters() {
    var groups = $$('[data-catalog-filters]');
    groups.forEach(function (group) {
      var targetId = group.getAttribute('data-catalog-filters');
      var tbody = document.getElementById(targetId);
      if (!tbody) return;
      var rows = $$('tr[data-tier]', tbody);
      var placeholderRows = $$('tr[data-placeholder-cat]', tbody);
      var groupRows = $$('tr[data-group-header]', tbody);
      var buttons = $$('[data-filter]', group);
      var counter = document.querySelector('[data-catalog-count="' + targetId + '"]');
      function apply(val) {
        var shown = 0;
        var visibleByCat = {};
        rows.forEach(function (row) {
          var tier = row.getAttribute('data-tier') || '';
          var cat = row.getAttribute('data-cat') || '';
          var tb = row.getAttribute('data-toolbox') || '';
          var profiles = (row.getAttribute('data-profiles') || '').split(/\s+/);
          var match = val === 'all' || tier === val || cat === val || tb === val || profiles.indexOf(val) !== -1;
          row.hidden = !match;
          if (match) {
            shown += 1;
            if (cat) visibleByCat[cat] = (visibleByCat[cat] || 0) + 1;
          }
        });
        placeholderRows.forEach(function (row) {
          var cat = row.getAttribute('data-placeholder-cat') || '';
          var match = val === 'all' || cat === val;
          row.hidden = !match;
          if (match && cat) visibleByCat[cat] = (visibleByCat[cat] || 0) + 1;
        });
        groupRows.forEach(function (hdr) {
          var cat = hdr.getAttribute('data-group-header') || '';
          hdr.hidden = !visibleByCat[cat];
        });
        buttons.forEach(function (btn) {
          btn.setAttribute('aria-pressed', btn.getAttribute('data-filter') === val ? 'true' : 'false');
        });
        if (counter) counter.textContent = shown + ' / ' + rows.length;
      }
      buttons.forEach(function (btn) {
        btn.addEventListener('click', function () {
          apply(btn.getAttribute('data-filter') || 'all');
        });
      });
    });
  }

  function boot() {
    initNavAndProgress();
    initTabs();
    initCopyButtons();
    initCatalogFilters();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
}());
