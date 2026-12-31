/* Guide behaviour: tabs, copy, section tracking, Material app-bar elevation. */
(function () {
  'use strict';

  var i18n = window.GG4PY_I18N;
  i18n.init();

  var t = i18n.t;
  var snackbar = document.getElementById('snackbar');
  var appBar = document.querySelector('.app-bar');

  function showSnackbar(message) {
    if (!snackbar) return;
    snackbar.textContent = message;
    snackbar.classList.add('is-visible');
    window.clearTimeout(snackbar._t);
    snackbar._t = window.setTimeout(function () {
      snackbar.classList.remove('is-visible');
    }, 2400);
  }

  function legacyCopy(text) {
    var area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }, function () {
        return legacyCopy(text);
      });
    }
    return Promise.resolve(legacyCopy(text));
  }

  function bindCopy(btn) {
    btn.addEventListener('click', function () {
      var text = btn.getAttribute('data-copy');
      if (text == null) {
        var target = document.getElementById(btn.getAttribute('data-copy-target'));
        text = target ? target.textContent : '';
      }
      copyText(text).then(function (ok) {
        var label = btn.querySelector('span') || btn;
        if (!ok) {
          showSnackbar(t('copy.failMsg'));
          return;
        }
        btn.classList.add('is-done');
        label.textContent = t('install.copied');
        showSnackbar(t('install.copiedMsg'));
        window.clearTimeout(btn._t);
        btn._t = window.setTimeout(function () {
          btn.classList.remove('is-done');
          label.textContent = t('install.copy');
        }, 1700);
      });
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-copy], [data-copy-target]'), bindCopy);

  function selectTab(btn, focus) {
    var group = btn.getAttribute('data-tab-group');
    var tabs = document.querySelectorAll('[data-tab-group="' + group + '"]');
    Array.prototype.forEach.call(tabs, function (tab) {
      var active = tab === btn;
      tab.classList.toggle('is-active', active);
      tab.setAttribute('aria-selected', active ? 'true' : 'false');
      tab.setAttribute('tabindex', active ? '0' : '-1');
      var panel = document.getElementById(tab.getAttribute('aria-controls'));
      if (panel) panel.hidden = !active;
    });
    if (focus) btn.focus();
  }

  Array.prototype.forEach.call(document.querySelectorAll('.seg-tab'), function (tab) {
    tab.setAttribute('tabindex', tab.classList.contains('is-active') ? '0' : '-1');
    tab.addEventListener('click', function () { selectTab(tab, false); });
    tab.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft' && e.key !== 'Home' && e.key !== 'End') return;
      e.preventDefault();
      var group = tab.getAttribute('data-tab-group');
      var tabs = Array.prototype.slice.call(document.querySelectorAll('[data-tab-group="' + group + '"]'));
      var index = tabs.indexOf(tab);
      var next = index;
      if (e.key === 'ArrowRight') next = (index + 1) % tabs.length;
      if (e.key === 'ArrowLeft') next = (index - 1 + tabs.length) % tabs.length;
      if (e.key === 'Home') next = 0;
      if (e.key === 'End') next = tabs.length - 1;
      selectTab(tabs[next], true);
    });
  });

  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('[data-section-link]'));
  var sections = tocLinks.map(function (link) {
    return document.getElementById(link.getAttribute('data-section-link'));
  }).filter(Boolean);

  function setActiveSection(id) {
    tocLinks.forEach(function (link) {
      var active = link.getAttribute('data-section-link') === id;
      link.classList.toggle('is-active', active);
      if (active) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    });
  }

  if ('IntersectionObserver' in window && sections.length) {
    var visible = {};
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        visible[entry.target.id] = entry.isIntersecting;
      });
      var current = sections.filter(function (section) { return visible[section.id]; })[0];
      if (current) setActiveSection(current.id);
    }, { rootMargin: '-20% 0px -65% 0px', threshold: 0 });
    sections.forEach(function (section) { observer.observe(section); });
  }

  function onScroll() {
    if (appBar) appBar.classList.toggle('is-scrolled', window.scrollY > 8);
  }
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });
})();
