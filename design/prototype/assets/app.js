/* Gallery behaviour: filtering, dialogs, code, i18n, Material feedback. */
(function () {
  'use strict';

  var i18n = window.GG4PY_I18N;
  i18n.init();

  var t = i18n.t;
  var gallery = window.GG4PY_GALLERY;
  var baseExamples = gallery.examples;
  var charts = window.GG4PY_CHARTS;

  var viewExamples = [];
  var viewById = {};

  var cards = [];
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var state = {
    cat: 'all',
    q: '',
    current: null,
    trigger: null
  };

  var grid = document.getElementById('grid');
  var chipsEl = document.getElementById('chips');
  var countEl = document.getElementById('count');
  var emptyEl = document.getElementById('empty');
  var clearBtn = document.getElementById('clear-filters');
  var qEl = document.getElementById('q');
  var searchField = document.querySelector('.search-field');
  var snackbar = document.getElementById('snackbar');

  var detail = document.getElementById('detail');
  var dCat = document.getElementById('d-cat');
  var dTitle = document.getElementById('d-title');
  var dDesc = document.getElementById('d-desc');
  var dChart = document.getElementById('d-chart');
  var dLegend = document.getElementById('d-legend');
  var dInsight = document.getElementById('d-insight');
  var dData = document.getElementById('d-data');
  var dGeoms = document.getElementById('d-geoms');
  var dCode = document.getElementById('d-code');
  var dCopy = document.getElementById('d-copy');
  var dIndex = document.getElementById('d-index');
  var dPrev = document.getElementById('d-prev');
  var dNext = document.getElementById('d-next');
  var dClose = document.getElementById('d-close');
  var dEdit = document.getElementById('d-edit');

  var dCodeView = document.getElementById('d-code-view');
  var dCodeEditor = document.getElementById('d-code-editor');
  var dHighlight = document.getElementById('d-highlight');
  var dCodeInput = document.getElementById('d-code-input');
  var dCodeStatus = document.getElementById('d-code-status');
  var dCodeHint = document.getElementById('d-code-hint');
  var dCodeBadge = document.getElementById('d-code-badge');
  var dHighlightPre = dHighlight ? dHighlight.parentNode : null;
  var dCancel = document.getElementById('d-cancel');
  var dRun = document.getElementById('d-run');
  var dSave = document.getElementById('d-save');

  var EDITS_KEY = 'gg4py.edits';
  var edits = loadEdits();
  var codeEdit = { id: null, dirty: false, statusKey: null, statusVars: null, statusKind: '' };

  var installBtn = document.getElementById('copy-install');
  var installCode = document.getElementById('install-code');

  /* ---------- helpers ---------- */

  function esc(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  var KEYWORDS = /^(import|from|as|def|return|for|in|if|elif|else|while|with|lambda|class|True|False|None|and|or|not|is|pass|raise|try|except|global|yield)$/;

  function highlight(src) {
    var re = /(#[^\n]*)|("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(\b\d+(?:\.\d+)?\b)|([A-Za-z_]\w*)|([^\sA-Za-z0-9_]+)/g;
    var out = '';
    var last = 0;
    var m;
    while ((m = re.exec(src)) !== null) {
      if (m.index > last) out += esc(src.slice(last, m.index));
      var tok = m[0];
      if (m[1]) {
        out += '<span class="tok-com">' + esc(tok) + '</span>';
      } else if (m[2]) {
        out += '<span class="tok-str">' + esc(tok) + '</span>';
      } else if (m[3]) {
        out += '<span class="tok-num">' + esc(tok) + '</span>';
      } else if (m[4]) {
        if (KEYWORDS.test(tok)) {
          out += '<span class="tok-kw">' + esc(tok) + '</span>';
        } else if (src[re.lastIndex] === '(') {
          out += '<span class="tok-fn">' + esc(tok) + '</span>';
        } else {
          out += esc(tok);
        }
      } else {
        out += '<span class="tok-pun">' + esc(tok) + '</span>';
      }
      last = re.lastIndex;
    }
    out += esc(src.slice(last));
    return out;
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () {
        return legacyCopy(text);
      });
    }
    return Promise.resolve(legacyCopy(text));
  }

  function legacyCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) {
      return false;
    }
  }

  function flashKey(btn, doneKey, restKey) {
    btn.textContent = t(doneKey);
    btn.classList.add('is-done');
    window.clearTimeout(btn._t);
    btn._t = window.setTimeout(function () {
      btn.textContent = t(restKey);
      btn.classList.remove('is-done');
    }, 1700);
  }

  var snackbarTimer = null;
  function showSnackbar(message) {
    if (!snackbar) return;
    snackbar.textContent = message;
    snackbar.classList.add('is-visible');
    window.clearTimeout(snackbarTimer);
    snackbarTimer = window.setTimeout(function () {
      snackbar.classList.remove('is-visible');
    }, 2400);
  }

  /* ---------- stats ---------- */

  function unique(key) {
    var seen = {};
    var n = 0;
    baseExamples.forEach(function (ex) {
      if (!seen[ex[key]]) { seen[ex[key]] = true; n++; }
    });
    return n;
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-stat]'), function (node) {
    var key = node.getAttribute('data-stat');
    if (key === 'examples') node.textContent = baseExamples.length;
    if (key === 'categories') node.textContent = gallery.categories.length - 1;
    if (key === 'geoms') node.textContent = unique('geom');
    if (key === 'datasets') node.textContent = unique('dataset');
  });

  /* ---------- chips ---------- */

  function syncChips() {
    Array.prototype.forEach.call(chipsEl.querySelectorAll('.chip'), function (chip) {
      chip.setAttribute('aria-pressed', chip.getAttribute('data-cat') === state.cat ? 'true' : 'false');
    });
  }

  function buildChips() {
    chipsEl.innerHTML = '';
    i18n.localizeCategories().forEach(function (cat) {
      var n = cat.key === 'all'
        ? baseExamples.length
        : baseExamples.filter(function (ex) { return ex.catKey === cat.key; }).length;

      var chip = document.createElement('button');
      chip.type = 'button';
      chip.className = 'chip';
      chip.setAttribute('data-cat', cat.key);
      chip.innerHTML = '<span>' + esc(cat.label) + '</span><span class="chip-n">' + n + '</span>';
      chip.addEventListener('click', function () {
        setCategory(cat.key);
      });
      chipsEl.appendChild(chip);
    });
    syncChips();
  }

  function setCategory(key) {
    state.cat = key;
    syncChips();
    applyFilter(true);
  }

  /* ---------- cards ---------- */

  function buildCards() {
    grid.innerHTML = '';
    cards = [];
    viewExamples.forEach(function (ex, i) {
      var card = document.createElement('article');
      card.className = 'card';
      card.setAttribute('data-id', ex.id);
      card.setAttribute('data-od-id', 'example-card-' + ex.id);
      card.innerHTML =
        '<button class="card-cover" type="button" data-open="' + esc(ex.id) + '" aria-label="' + esc(t('card.openAria', { title: ex.title })) + '"></button>' +
        '<div class="card-top"><span class="cat-tag">' + esc(ex.category) + '</span><span class="card-idx">' + String(i + 1).padStart(2, '0') + '</span></div>' +
        '<div class="card-chart" aria-hidden="true"></div>' +
        '<div class="card-body"><h3>' + esc(ex.title) + '</h3><p>' + esc(ex.desc) + '</p></div>' +
        '<div class="card-foot"><code>' + esc(ex.geom) + '</code>' +
          '<div class="card-actions">' +
            '<span class="go">' + esc(t('card.viewCode')) + '<svg class="od-icon go-arrow" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 4l-1.41 1.41L16.17 11H4v2h12.17l-5.58 5.59L12 20l8-8z"/></svg></span>' +
          '</div></div>';
      grid.appendChild(card);
      charts.render(card.querySelector('.card-chart'), ex, 'card');
      cards.push(card);
    });
  }

  function renderFeature() {
    var ex = viewById[gallery.featured];
    if (!ex) return;
    var feature = document.querySelector('.feature');
    if (!feature) return;
    var title = feature.querySelector('[data-feature-field="title"]');
    var desc = feature.querySelector('[data-feature-field="desc"]');
    if (title) title.textContent = ex.title;
    if (desc) desc.textContent = ex.desc;
    var cover = feature.querySelector('[data-open]');
    if (cover) cover.setAttribute('aria-label', t('card.openAria', { title: ex.title }));
    var chart = feature.querySelector('[data-feature-chart]');
    if (chart) charts.render(chart, ex, 'detail');
  }

  /* ---------- filtering ---------- */

  function matches(ex) {
    if (state.cat !== 'all' && ex.catKey !== state.cat) return false;
    var q = state.q.trim().toLowerCase();
    if (!q) return true;
    var hay = [
      ex.title, ex.desc, ex.category, ex.geom, ex.dataNote, ex.insight
    ].concat(ex.geoms || [], ex.keywords || []).join(' ').toLowerCase();
    return hay.indexOf(q) !== -1;
  }

  function visibleExamples() {
    return viewExamples.filter(matches);
  }

  function applyFilter(animate) {
    var vis = visibleExamples();
    cards.forEach(function (card) {
      var show = matches(viewById[card.getAttribute('data-id')]);
      card.hidden = !show;
      card.classList.remove('enter');
      if (show && animate && !reduceMotion) {
        void card.offsetWidth;
        card.classList.add('enter');
      }
    });

    var filtered = state.cat !== 'all' || state.q.trim() !== '';
    countEl.textContent = filtered
      ? t('count.filtered', { shown: vis.length, total: baseExamples.length })
      : t('count.total', { n: vis.length });
    emptyEl.hidden = vis.length > 0;
  }

  function syncSearchState() {
    if (searchField) searchField.classList.toggle('has-value', qEl.value.length > 0);
  }

  var qTimer = null;
  qEl.addEventListener('input', function () {
    syncSearchState();
    window.clearTimeout(qTimer);
    qTimer = window.setTimeout(function () {
      state.q = qEl.value;
      applyFilter(true);
    }, 120);
  });
  qEl.addEventListener('search', function () {
    syncSearchState();
    state.q = qEl.value;
    applyFilter(true);
  });

  clearBtn.addEventListener('click', function () {
    qEl.value = '';
    state.q = '';
    syncSearchState();
    setCategory('all');
    qEl.focus();
  });

  /* ---------- detail dialog ---------- */

  document.addEventListener('click', function (e) {
    var opener = e.target.closest ? e.target.closest('[data-open]') : null;
    if (opener) openDetail(opener.getAttribute('data-open'), opener);
  });

  function resetDetailScroll() {
    var g = detail.querySelector('.detail-grid');
    var left = detail.querySelector('.detail-left');
    var pre = detail.querySelector('.detail-pre');
    if (g) g.scrollTop = 0;
    if (left) left.scrollTop = 0;
    if (pre) { pre.scrollTop = 0; pre.scrollLeft = 0; }
  }

  function openDetail(id, trigger) {
    var ex = viewById[id];
    if (!ex) return;
    state.current = id;
    state.trigger = trigger || null;
    fillDetail(ex);
    if (!detail.open) {
      if (typeof detail.showModal === 'function') {
        detail.showModal();
      } else {
        detail.setAttribute('open', '');
      }
      document.body.classList.add('no-scroll');
    }
    resetDetailScroll();
    dClose.focus();
  }

  function fillDetail(ex) {
    dCat.textContent = ex.category + ' · ' + ex.geom;
    dTitle.textContent = ex.title;
    dDesc.textContent = ex.desc;
    dInsight.textContent = ex.insight;
    dData.textContent = ex.dataNote;

    dGeoms.innerHTML = '';
    (ex.geoms || [ex.geom]).forEach(function (g) {
      var code = document.createElement('code');
      code.textContent = g;
      dGeoms.appendChild(code);
    });

    if (ex.legend && ex.legend.length) {
      dLegend.innerHTML = '';
      ex.legend.forEach(function (item) {
        var span = document.createElement('span');
        span.className = 'legend-item';
        span.innerHTML = '<span class="legend-dot ' + esc(item.cls) + '" aria-hidden="true"></span>' + esc(item.label);
        dLegend.appendChild(span);
      });
      dLegend.hidden = false;
    } else {
      dLegend.hidden = true;
      dLegend.innerHTML = '';
    }

    renderChartFor(ex);
    showCodeView(ex);
    dCopy.textContent = t('detail.copy');
    dCopy.classList.remove('is-done');

    var list = visibleExamples();
    var idx = list.findIndex(function (item) { return item.id === ex.id; });
    if (idx === -1) { list = viewExamples; idx = viewExamples.indexOf(ex); }
    dIndex.textContent = (idx + 1) + ' / ' + list.length;
    dPrev.disabled = list.length < 2;
    dNext.disabled = list.length < 2;
  }

  function navigate(step) {
    if (!detail.open || !state.current) return;
    var list = visibleExamples();
    if (!list.length) return;
    var idx = list.findIndex(function (item) { return item.id === state.current; });
    if (idx === -1) return;
    var nextIndex = (idx + step + list.length) % list.length;
    var next = list[nextIndex];
    state.current = next.id;
    fillDetail(next);
    resetDetailScroll();
  }

  dPrev.addEventListener('click', function () { navigate(-1); });
  dNext.addEventListener('click', function () { navigate(1); });

  dClose.addEventListener('click', function () { detail.close(); });

  detail.addEventListener('click', function (e) {
    if (e.target === detail) detail.close();
  });

  detail.addEventListener('close', function () {
    document.body.classList.remove('no-scroll');
    var trigger = state.trigger;
    if (trigger && document.contains(trigger) && !trigger.closest('[hidden]')) {
      trigger.focus();
    } else {
      var first = grid.querySelector('.card:not([hidden]) .card-cover');
      if (first) first.focus();
    }
  });

  document.addEventListener('keydown', function (e) {
    if (!detail.open || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      var tag = (e.target.tagName || '').toLowerCase();
      if (tag === 'input' || tag === 'textarea') return;
      if (e.target.closest && e.target.closest('.detail-right')) return;
      e.preventDefault();
      navigate(e.key === 'ArrowRight' ? 1 : -1);
    }
  });

  /* ---------- inline code editor ---------- *
   * Integration hook: assign window.GG4PY_WASM before this script runs:
   *   window.GG4PY_WASM = {
   *     render({ code, exampleId, target }) => void | Promise,
   *     validate({ code, exampleId }) => boolean | { ok, error } | Promise
   *   };
   * With it, Run/Save execute real gg4py code in the browser (e.g. Pyodide).
   * Without it, previews fall back to the reference chart and Save still runs
   * structural checks before committing. */

  function loadEdits() {
    try {
      var raw = window.localStorage.getItem(EDITS_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch (e) { return {}; }
  }

  function persistEdits() {
    try { window.localStorage.setItem(EDITS_KEY, JSON.stringify(edits)); } catch (e) {}
  }

  function codeFor(ex) {
    if (!ex) return '';
    return edits[ex.id] || ex.code;
  }

  function errorText(err) {
    if (!err) return '';
    return String(err.message || err);
  }

  function setCodeStatus(key, kind, vars) {
    codeEdit.statusKey = key || null;
    codeEdit.statusVars = vars || null;
    codeEdit.statusKind = kind || '';
    if (!dCodeStatus) return;
    if (!key) {
      dCodeStatus.hidden = true;
      dCodeStatus.textContent = '';
      dCodeStatus.className = 'code-status';
      return;
    }
    dCodeStatus.hidden = false;
    dCodeStatus.textContent = t(key, vars);
    dCodeStatus.className = 'code-status' + (kind === 'ok' ? ' is-ok' : kind === 'error' ? ' is-error' : '');
  }

  function updateBadge(ex) {
    if (!dCodeBadge) return;
    dCodeBadge.hidden = !(ex && edits[ex.id]);
  }

  function renderChartFor(ex) {
    var wasm = window.GG4PY_WASM;
    if (edits[ex.id] && wasm && typeof wasm.render === 'function') {
      try {
        var result = wasm.render({ code: edits[ex.id], exampleId: ex.id, target: dChart });
        if (result && typeof result.catch === 'function') {
          result.catch(function () { charts.render(dChart, ex, 'detail'); });
        }
        return;
      } catch (err) {}
    }
    charts.render(dChart, ex, 'detail');
  }

  function showCodeView(ex) {
    codeEdit.id = null;
    codeEdit.dirty = false;
    if (dCodeView) dCodeView.hidden = false;
    if (dCodeEditor) dCodeEditor.hidden = true;
    if (dEdit) dEdit.hidden = false;
    if (dCopy) dCopy.hidden = false;
    if (dCancel) dCancel.hidden = true;
    if (dRun) dRun.hidden = true;
    if (dSave) dSave.hidden = true;
    if (dCodeHint) dCodeHint.textContent = t('code.hintView');
    if (ex && dCode) {
      dCode.innerHTML = highlight(codeFor(ex));
      if (dCode.parentNode) {
        dCode.parentNode.scrollTop = 0;
        dCode.parentNode.scrollLeft = 0;
      }
    }
    updateBadge(ex);
    setCodeStatus(null);
  }

  function syncEditorScroll() {
    if (!dHighlightPre || !dCodeInput) return;
    dHighlightPre.scrollTop = dCodeInput.scrollTop;
    dHighlightPre.scrollLeft = dCodeInput.scrollLeft;
  }

  function refreshHighlight() {
    if (!dHighlight || !dCodeInput) return;
    dHighlight.innerHTML = highlight(dCodeInput.value + '\n');
    syncEditorScroll();
  }

  function enterEdit() {
    var ex = viewById[state.current];
    if (!ex) return;
    codeEdit.id = ex.id;
    codeEdit.dirty = false;
    dCodeInput.value = codeFor(ex);
    refreshHighlight();
    dCodeView.hidden = true;
    dCodeEditor.hidden = false;
    dEdit.hidden = true;
    dCopy.hidden = true;
    dCancel.hidden = false;
    dRun.hidden = false;
    dSave.hidden = false;
    dCodeHint.textContent = t('code.hint');
    setCodeStatus('code.status.editing', 'info');
    dCodeInput.scrollTop = 0;
    dCodeInput.scrollLeft = 0;
    try {
      dCodeInput.focus();
      dCodeInput.setSelectionRange(dCodeInput.value.length, dCodeInput.value.length);
    } catch (err) {}
    syncEditorScroll();
  }

  function cancelEdit() {
    showCodeView(viewById[state.current]);
  }

  function markDirty() {
    codeEdit.dirty = true;
    setCodeStatus('code.status.unsaved', 'info');
  }

  function insertTab() {
    var start = dCodeInput.selectionStart;
    var end = dCodeInput.selectionEnd;
    var value = dCodeInput.value;
    dCodeInput.value = value.slice(0, start) + '  ' + value.slice(end);
    dCodeInput.selectionStart = dCodeInput.selectionEnd = start + 2;
    refreshHighlight();
    markDirty();
  }

  /* Structural check: bracket balance, closed strings, and a plot call.
   * It ignores strings and comments so hex colours and # comments are safe. */
  function checkStructure(code) {
    if (!String(code).trim()) return { ok: false, key: 'code.err.empty' };
    var stack = [];
    var quote = null;
    var triple = false;
    var i = 0;
    while (i < code.length) {
      var ch = code.charAt(i);
      if (quote) {
        if (ch === '\\') { i += 2; continue; }
        if (triple) {
          if (ch === quote && code.substr(i, 3) === quote + quote + quote) {
            quote = null; triple = false; i += 3; continue;
          }
        } else if (ch === quote) {
          quote = null; i++; continue;
        }
        i++; continue;
      }
      if (ch === '#') {
        while (i < code.length && code.charAt(i) !== '\n') i++;
        continue;
      }
      if (ch === "'" || ch === '"') {
        if (code.substr(i, 3) === ch + ch + ch) { quote = ch; triple = true; i += 3; continue; }
        quote = ch; triple = false; i++; continue;
      }
      if (ch === '(' || ch === '[' || ch === '{') { stack.push(ch); i++; continue; }
      if (ch === ')' || ch === ']' || ch === '}') {
        var pair = ch === ')' ? '(' : ch === ']' ? '[' : '{';
        if (stack.pop() !== pair) return { ok: false, key: 'code.err.brackets', vars: { token: ch } };
        i++; continue;
      }
      i++;
    }
    if (quote) return { ok: false, key: 'code.err.string' };
    if (stack.length) return { ok: false, key: 'code.err.brackets', vars: { token: stack[stack.length - 1] } };
    if (!/(?:gg\.)?ggplot\s*\(/.test(code)) return { ok: false, key: 'code.err.noPlot' };
    return { ok: true };
  }

  function validateWithRuntime(code, ex) {
    var wasm = window.GG4PY_WASM;
    if (!wasm || typeof wasm.validate !== 'function') return Promise.resolve({ ok: true, skipped: true });
    return Promise.resolve()
      .then(function () { return wasm.validate({ code: code, exampleId: ex.id }); })
      .then(function (res) {
        if (res === false) return { ok: false, key: 'code.err.wasm' };
        if (res && res.ok === false) {
          return { ok: false, key: 'code.err.render', vars: { msg: res.error || res.message || '' } };
        }
        return { ok: true };
      })
      .catch(function (err) {
        return { ok: false, key: 'code.err.render', vars: { msg: errorText(err) } };
      });
  }

  function testRender(code, ex) {
    var wasm = window.GG4PY_WASM;
    if (!wasm || typeof wasm.render !== 'function') return Promise.resolve({ ok: true, simulated: true });
    var sandbox = document.createElement('div');
    sandbox.setAttribute('aria-hidden', 'true');
    sandbox.style.cssText = 'position:fixed;left:-10000px;top:0;width:680px;height:450px;overflow:hidden;pointer-events:none;';
    document.body.appendChild(sandbox);
    var cleanup = function () {
      if (sandbox.parentNode) sandbox.parentNode.removeChild(sandbox);
    };
    return Promise.resolve()
      .then(function () { return wasm.render({ code: code, exampleId: ex.id, target: sandbox, dryRun: true }); })
      .then(function () { cleanup(); return { ok: true }; })
      .catch(function (err) { cleanup(); return { ok: false, key: 'code.err.render', vars: { msg: errorText(err) } }; });
  }

  function renderEdited(code, ex) {
    var wasm = window.GG4PY_WASM;
    if (wasm && typeof wasm.render === 'function') {
      return Promise.resolve()
        .then(function () { return wasm.render({ code: code, exampleId: ex.id, target: dChart }); })
        .then(function () { return { ok: true }; })
        .catch(function (err) { return { ok: false, key: 'code.err.render', vars: { msg: errorText(err) } }; });
    }
    charts.render(dChart, ex, 'detail');
    return Promise.resolve({ ok: true, simulated: true });
  }

  function runEdit() {
    var ex = viewById[codeEdit.id];
    if (!ex) return;
    var code = dCodeInput.value;
    var structural = checkStructure(code);
    if (!structural.ok) { setCodeStatus(structural.key, 'error', structural.vars); return; }
    setCodeStatus('code.status.running', 'info');
    validateWithRuntime(code, ex).then(function (result) {
      if (!result.ok) {
        setCodeStatus(result.key, 'error', result.vars);
        showSnackbar(t('code.snack.renderFail'));
        return;
      }
      renderEdited(code, ex).then(function (rendered) {
        if (!rendered.ok) {
          setCodeStatus(rendered.key, 'error', rendered.vars);
          showSnackbar(t('code.snack.renderFail'));
          return;
        }
        codeEdit.dirty = true;
        setCodeStatus(rendered.simulated ? 'code.status.preview' : 'code.status.ok', rendered.simulated ? 'info' : 'ok');
      });
    });
  }

  function saveEdit() {
    var ex = viewById[codeEdit.id];
    if (!ex) return;
    var code = dCodeInput.value;
    var structural = checkStructure(code);
    if (!structural.ok) {
      setCodeStatus(structural.key, 'error', structural.vars);
      showSnackbar(t('code.snack.blocked'));
      return;
    }
    setCodeStatus('code.status.checking', 'info');
    validateWithRuntime(code, ex).then(function (checked) {
      if (!checked.ok) {
        setCodeStatus(checked.key, 'error', checked.vars);
        showSnackbar(t('code.snack.blocked'));
        return;
      }
      return testRender(code, ex).then(function (tested) {
        if (!tested.ok) {
          setCodeStatus(tested.key, 'error', tested.vars);
          showSnackbar(t('code.snack.blocked'));
          return;
        }
        edits[ex.id] = code;
        persistEdits();
        showCodeView(ex);
        renderEdited(code, ex).then(function (rendered) {
          if (!rendered.ok) {
            setCodeStatus(rendered.key, 'error', rendered.vars);
            showSnackbar(t('code.snack.renderFail'));
            return;
          }
          if (tested.simulated || rendered.simulated) {
            setCodeStatus('code.status.savedPreview', 'info');
            showSnackbar(t('code.snack.savedPreview'));
          } else {
            setCodeStatus('code.status.saved', 'ok');
            showSnackbar(t('code.snack.saved'));
          }
        });
      });
    });
  }

  if (dEdit) dEdit.addEventListener('click', enterEdit);
  if (dCancel) dCancel.addEventListener('click', cancelEdit);
  if (dRun) dRun.addEventListener('click', runEdit);
  if (dSave) dSave.addEventListener('click', saveEdit);
  if (dCodeInput) {
    dCodeInput.addEventListener('input', function () { refreshHighlight(); markDirty(); });
    dCodeInput.addEventListener('scroll', syncEditorScroll);
    dCodeInput.addEventListener('keydown', function (e) {
      if (e.key === 'Tab' && !e.metaKey && !e.ctrlKey && !e.altKey) {
        e.preventDefault();
        insertTab();
      }
    });
  }

  /* ---------- copy ---------- */

  function bindCopy(btn, getText, doneKey, restKey, announceKey) {
    btn.addEventListener('click', function () {
      copyText(getText()).then(function (ok) {
        if (ok) {
          flashKey(btn, doneKey, restKey);
          showSnackbar(t(announceKey));
        } else {
          btn.textContent = t('copy.fail');
          btn.classList.add('is-done');
          window.clearTimeout(btn._t);
          btn._t = window.setTimeout(function () {
            btn.textContent = t(restKey);
            btn.classList.remove('is-done');
          }, 1700);
          showSnackbar(t('copy.failMsg'));
        }
      });
    });
  }

  bindCopy(
    installBtn,
    function () { return installCode.textContent.trim(); },
    'copy.done', 'copy.install',
    'copy.installDone'
  );

  bindCopy(
    dCopy,
    function () {
      return codeFor(viewById[state.current]);
    },
    'copy.done', 'detail.copy',
    'copy.codeDone'
  );

  /* ---------- app bar elevation on scroll ---------- */

  var appBar = document.querySelector('.app-bar');
  function onScroll() {
    if (appBar) appBar.classList.toggle('is-scrolled', window.scrollY > 4);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- keyboard shortcut ---------- */

  document.addEventListener('keydown', function (e) {
    if (e.key !== '/' || detail.open || codeEdit.id) return;
    var tag = (e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || e.target.isContentEditable) return;
    e.preventDefault();
    qEl.focus();
  });

  /* ---------- render ---------- */

  function renderAll() {
    viewExamples = baseExamples.map(function (ex) { return i18n.localizeExample(ex); });
    viewById = {};
    viewExamples.forEach(function (ex) { viewById[ex.id] = ex; });

    buildChips();
    buildCards();
    renderFeature();
    applyFilter(false);

    if (installBtn && !installBtn.classList.contains('is-done')) {
      installBtn.textContent = t('copy.install');
    }
    if (dCopy && !dCopy.classList.contains('is-done')) {
      dCopy.textContent = t('detail.copy');
    }

    if (detail.open && state.current && viewById[state.current]) {
      if (codeEdit.id) {
        if (dCodeHint) dCodeHint.textContent = t('code.hint');
        if (codeEdit.statusKey) setCodeStatus(codeEdit.statusKey, codeEdit.statusKind, codeEdit.statusVars);
        updateBadge(viewById[state.current]);
      } else {
        fillDetail(viewById[state.current]);
      }
    }
  }

  window.addEventListener('gg4py:localechange', renderAll);

  syncSearchState();
  renderAll();
})();
