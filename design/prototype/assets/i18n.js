/* Lightweight i18n framework for the gg4py gallery.
 *
 * Adding a language:
 *   1. Add a locale entry to LOCALES.
 *   2. Add a dictionary to DICT keyed by the locale code.
 *   3. (Optional) Add gallery copy under GG4PY_GALLERY.i18n[code] in data.js.
 * Nothing else changes: markup uses data-i18n* attributes and JS uses t().
 */
(function () {
  'use strict';

  var DEFAULT = 'zh';
  var STORAGE_KEY = 'gg4py.locale';

  var LOCALES = [
    { code: 'zh', label: '中文', htmlLang: 'zh-CN' },
    { code: 'en', label: 'English', htmlLang: 'en' }
  ];

  var DICT = {
    zh: {
      'meta.title': 'gg4py 图库 — 图形语法的样例集',
      'meta.desc': 'gg4py 的样例图库：十种图表，十段可直接运行的代码。按类别浏览，打开任意示例查看完整实现。',

      'skip': '跳到图库',
      'brand.aria': 'gg4py 图库首页',
      'nav.gallery': '图库',
      'nav.idea': '理念',
      'nav.install': '安装',
      'nav.cta': '开始使用',
      'lang.label': '语言',

      'hero.eyebrow': 'GG4PY · 样例图库',
      'hero.titleHtml': '用 Python<br>重实现<span class="mark">图形语法</span>。',
      'hero.lead': 'gg4py 是 ggplot2 4.0.3 图形语法的 Python 重实现：自有 IR、自有渲染器，核心只依赖 numpy。下面每一张图，都附有可以直接运行的代码。',
      'hero.browse': '浏览图库',
      'hero.philosophy': '设计理念',

      'copy.install': '复制',
      'copy.installAria': '复制安装命令',
      'copy.done': '已复制',
      'copy.fail': '复制失败',
      'copy.failMsg': '复制失败，请手动选择文本。',
      'copy.installDone': '安装命令已复制到剪贴板',
      'copy.codeDone': '示例代码已复制到剪贴板',

      'stat.examples': '示例',
      'stat.categories': '类别',
      'stat.geoms': '几何对象',
      'stat.datasets': '数据集',

      'feature.tag': '精选示例',
      'feature.micro': '散点图 / SCATTER',
      'feature.edit': '编辑并渲染',
      'feature.editAria': '编辑并重新渲染精选示例',
      'feature.shuffle': '换一张',
      'feature.shuffleAria': '随机换一张精选示例',

      'gallery.eyebrow': '图表图库',
      'gallery.title': '十种图，一套语法',
      'gallery.note': '按类别浏览。点击任意卡片，查看放大的图形、说明与完整代码。',
      'filter.label': '标签',
      'filter.aria': '按类别筛选',
      'filter.more': '更多',
      'filter.moreAria': '展开全部标签',
      'filter.panelAria': '全部标签',
      'filter.search': '搜索标签',
      'filter.noTags': '没有匹配的标签',
      'search.label': '搜索示例',

      'empty.title': '没有匹配的示例',
      'empty.text': '换一个关键词，或清除筛选后重新浏览。',
      'empty.clear': '清除筛选',

      'count.total': '{n} 个示例',
      'count.filtered': '{shown} / {total} 个示例',

      'card.openAria': '查看「{title}」的完整代码',
      'card.edit': '编辑',
      'card.editAria': '编辑并重新渲染「{title}」',
      'card.viewCode': '查看代码',

      'idea.eyebrow': '为什么是 gg4py',
      'idea.title': '重实现，而不是封装。',
      'idea.lead': 'gg4py 以 ggplot2 4.0.3 的图形语法为参照，从零实现语法核心、IR 与渲染器，并以 311 份上游 SVG 快照逐像素校准。它不是 matplotlib 或 plotnine 的外壳——核心只依赖 numpy。',
      'principle.1.title': '从零实现的语法核心',
      'principle.1.pHtml': '<code>aes</code>、统计变换、几何对象、标度、坐标与分面由纯 Python + numpy 实现，不依赖 pandas 或任何绘图库。',
      'principle.2.title': '一份 IR，多种渲染器',
      'principle.2.p': '解析后的几何写入 float32 缓冲与规范 CBOR，成为核心与渲染器之间唯一的交接；桌面交给 skia，浏览器交给 DOM SVG。',
      'principle.3.title': '在浏览器里直接运行',
      'principle.3.p': '语法核心可在 Pyodide 中运行，配合 CodeMirror 与 DOM SVG，构成无需后端的在线编辑器。',
      'idea.github': '在 GitHub 查看 gg4py',
      'idea.codeLang': '最小示例',
      'idea.note': '同一段图层语法，桌面端可导出 PNG/SVG/PDF，浏览器端交给 DOM SVG；在线编辑器直接运行在 Pyodide 上。',

      'footer.desc': 'ggplot2 4.0.3 图形语法的 Python 重实现：从零构建语法核心、IR 与渲染器。示例数据来自 palmerpenguins、iris、mtcars、mpg 与 ggplot2 economics，页面内的图形由 SVG 实时绘制。',
      'footer.note': '© 2026 gg4py · 示例代码为演示用途',

      'detail.edit': '编辑并渲染',
      'detail.close': '关闭详情',
      'detail.expand': '全屏查看',
      'detail.collapse': '退出全屏',
      'detail.dataset': '数据集',
      'detail.geom': '几何对象',
      'detail.copy': '复制代码',
      'detail.prev': '上一个',
      'detail.next': '下一个',
      'detail.prevAria': '上一个示例',
      'detail.nextAria': '下一个示例',

      'editor.eyebrow': '代码编辑器',
      'editor.title': '编辑并重新渲染',
      'editor.close': '关闭编辑器',
      'editor.codeLabel': '示例代码 · Python / gg4py',
      'editor.previewLabel': '渲染预览',
      'editor.hint': '修改代码后点击「重新渲染」。接入 WASM 运行时后，将按代码重绘图形。',
      'editor.reset': '重置',
      'editor.run': '重新渲染',
      'editor.status.reference': '当前显示参考图形；修改代码后点击「重新渲染」。',
      'editor.status.wasmFail': 'WASM 运行时渲染失败，请检查修改后的代码。',
      'editor.status.wasmOk': '已提交到 WASM 运行时，正在按最新代码渲染。',
      'editor.status.fallback': '已重新渲染参考图形；接入 WASM 运行时后将按代码重绘。',
      'editor.status.reset': '已恢复示例代码。',
      'editor.status.edited': '代码已修改，点击「重新渲染」应用修改。',
      'editor.snack.wasmFail': 'WASM 渲染失败',
      'editor.snack.wasmOk': '已提交到 WASM 运行时',
      'editor.snack.fallback': '已重新渲染参考图形',

      'code.edit': '编辑',
      'code.editing': '编辑代码',
      'code.cancel': '取消',
      'code.run': '运行',
      'code.save': '保存',
      'code.inputAria': '编辑示例代码',
      'code.hintView': '点击「编辑」可直接修改图形代码。',
      'code.hint': '修改后点「运行」预览；保存前会先检查代码，有问题不会保存。',
      'code.badge': '已修改',
      'code.status.editing': '正在编辑，点「运行」预览或「保存」提交。',
      'code.status.running': '正在运行…',
      'code.status.checking': '正在检查代码…',
      'code.status.ok': '已更新预览。',
      'code.status.preview': '未检测到 WASM 运行时，已按参考图形预览。',
      'code.status.saved': '检查通过，已保存并更新图形。',
      'code.status.savedPreview': '已保存；未接入 WASM 运行时，图形按参考版本预览。',
      'code.status.unsaved': '有未保存的修改。',
      'code.err.empty': '代码不能为空。',
      'code.err.brackets': '括号不匹配：缺少「{token}」。',
      'code.err.string': '字符串没有闭合。',
      'code.err.noPlot': '未找到绘图调用，例如 gg.ggplot(...)。',
      'code.err.render': '测试渲染失败：{msg}',
      'code.err.invalid': '代码未通过检查。',
      'code.err.wasm': 'WASM 运行时校验失败。',
      'code.snack.saved': '已保存并更新图形',
      'code.snack.savedPreview': '已保存（参考预览）',
      'code.snack.blocked': '代码有问题，已阻止保存',
      'code.snack.renderFail': '渲染失败',

      'chart.histTip': '{lo} – {hi} mm · {n} 只',
      'chart.boxTip': '{label} · 中位数 {med} mpg',
      'chart.nLabel': '{label} · n = {n}',
      'chart.pearson': '皮尔逊相关系数 · −1 至 +1'
    },

    en: {
      'meta.title': 'gg4py Gallery — Samples for the Grammar of Graphics',
      'meta.desc': 'A sample gallery for gg4py: ten charts, ten runnable snippets. Browse by category and open any example for the full implementation.',

      'skip': 'Skip to gallery',
      'brand.aria': 'gg4py gallery home',
      'nav.gallery': 'Gallery',
      'nav.idea': 'Design',
      'nav.install': 'Install',
      'nav.cta': 'Get started',
      'lang.label': 'Language',

      'hero.eyebrow': 'GG4PY · SAMPLE GALLERY',
      'hero.titleHtml': 'Rebuild the <span class="mark">grammar of graphics</span><br>in Python.',
      'hero.lead': 'gg4py is a Python reimplementation of the ggplot2 4.0.3 grammar of graphics: its own IR and renderers, with a core that depends only on numpy. Every chart below ships with code you can run directly.',
      'hero.browse': 'Browse gallery',
      'hero.philosophy': 'Design notes',

      'copy.install': 'Copy',
      'copy.installAria': 'Copy install command',
      'copy.done': 'Copied',
      'copy.fail': 'Copy failed',
      'copy.failMsg': 'Copy failed — please select the text manually.',
      'copy.installDone': 'Install command copied to clipboard',
      'copy.codeDone': 'Example code copied to clipboard',

      'stat.examples': 'Examples',
      'stat.categories': 'Categories',
      'stat.geoms': 'Geoms',
      'stat.datasets': 'Datasets',

      'feature.tag': 'Featured',
      'feature.micro': 'Scatter / SCATTER',
      'feature.edit': 'Edit & render',
      'feature.editAria': 'Edit and re-render the featured example',
      'feature.shuffle': 'Shuffle',
      'feature.shuffleAria': 'Show another featured example',

      'gallery.eyebrow': 'Chart gallery',
      'gallery.title': 'Ten charts, one grammar',
      'gallery.note': 'Browse by category. Open any card for a larger chart, notes and the full code.',
      'filter.label': 'Tags',
      'filter.aria': 'Filter by category',
      'filter.more': 'More',
      'filter.moreAria': 'Show all tags',
      'filter.panelAria': 'All tags',
      'filter.search': 'Search tags',
      'filter.noTags': 'No matching tags',
      'search.label': 'Search examples',

      'empty.title': 'No matching examples',
      'empty.text': 'Try another keyword, or clear the filters to browse again.',
      'empty.clear': 'Clear filters',

      'count.total': '{n} examples',
      'count.filtered': '{shown} / {total} examples',

      'card.openAria': 'View the full code for “{title}”',
      'card.edit': 'Edit',
      'card.editAria': 'Edit and re-render “{title}”',
      'card.viewCode': 'View code',

      'idea.eyebrow': 'Why gg4py',
      'idea.title': 'A reimplementation, not a wrapper.',
      'idea.lead': 'gg4py takes the ggplot2 4.0.3 grammar of graphics as its reference and builds the grammar core, IR and renderers from scratch, pixel-calibrated against 311 upstream SVG snapshots. It is not a shell around matplotlib or plotnine — the core depends only on numpy.',
      'principle.1.title': 'A grammar core built from scratch',
      'principle.1.pHtml': '<code>aes</code>, statistical transforms, geoms, scales, coordinates and facets are implemented in pure Python + numpy, with no dependency on pandas or any plotting library.',
      'principle.2.title': 'One IR, many renderers',
      'principle.2.p': 'Parsed geometry is written into float32 buffers and canonical CBOR — the single hand-off between core and renderers; desktop goes to skia, the browser to DOM SVG.',
      'principle.3.title': 'Runs directly in the browser',
      'principle.3.p': 'The grammar core runs under Pyodide; together with CodeMirror and DOM SVG it forms an online editor that needs no backend.',
      'idea.github': 'View gg4py on GitHub',
      'idea.codeLang': 'Minimal example',
      'idea.note': 'The same layered grammar exports PNG/SVG/PDF on desktop and hands off to DOM SVG in the browser; the online editor runs directly on Pyodide.',

      'footer.desc': 'A Python reimplementation of the ggplot2 4.0.3 grammar of graphics: grammar core, IR and renderers built from scratch. Sample data comes from palmerpenguins, iris, mtcars, mpg and the ggplot2 economics dataset; every chart on this page is drawn live as SVG.',
      'footer.note': '© 2026 gg4py · Sample code for demonstration',

      'detail.edit': 'Edit & render',
      'detail.close': 'Close details',
      'detail.expand': 'View full screen',
      'detail.collapse': 'Exit full screen',
      'detail.dataset': 'Dataset',
      'detail.geom': 'Geoms',
      'detail.copy': 'Copy code',
      'detail.prev': 'Previous',
      'detail.next': 'Next',
      'detail.prevAria': 'Previous example',
      'detail.nextAria': 'Next example',

      'editor.eyebrow': 'Code editor',
      'editor.title': 'Edit and re-render',
      'editor.close': 'Close editor',
      'editor.codeLabel': 'Example code · Python / gg4py',
      'editor.previewLabel': 'Render preview',
      'editor.hint': 'Edit the code, then choose Re-render. With the WASM runtime connected, the chart is redrawn from your code.',
      'editor.reset': 'Reset',
      'editor.run': 'Re-render',
      'editor.status.reference': 'Showing the reference chart; edit the code, then choose Re-render.',
      'editor.status.wasmFail': 'The WASM runtime failed to render — check your edited code.',
      'editor.status.wasmOk': 'Submitted to the WASM runtime; rendering from your latest code.',
      'editor.status.fallback': 'Re-rendered the reference chart; with the WASM runtime connected it will redraw from your code.',
      'editor.status.reset': 'Example code restored.',
      'editor.status.edited': 'Code changed — choose Re-render to apply.',
      'editor.snack.wasmFail': 'WASM render failed',
      'editor.snack.wasmOk': 'Submitted to the WASM runtime',
      'editor.snack.fallback': 'Re-rendered the reference chart',

      'code.edit': 'Edit',
      'code.editing': 'Editing code',
      'code.cancel': 'Cancel',
      'code.run': 'Run',
      'code.save': 'Save',
      'code.inputAria': 'Edit example code',
      'code.hintView': 'Choose Edit to modify the chart code directly.',
      'code.hint': 'Choose Run to preview. Save checks the code first and blocks on problems.',
      'code.badge': 'Edited',
      'code.status.editing': 'Editing — choose Run to preview or Save to commit.',
      'code.status.running': 'Running…',
      'code.status.checking': 'Checking code…',
      'code.status.ok': 'Preview updated.',
      'code.status.preview': 'WASM runtime not detected — showing the reference chart as a preview.',
      'code.status.saved': 'Checks passed — saved and updated.',
      'code.status.savedPreview': 'Saved; no WASM runtime, so the chart shows the reference version.',
      'code.status.unsaved': 'Unsaved changes.',
      'code.err.empty': 'Code cannot be empty.',
      'code.err.brackets': 'Unbalanced brackets: missing “{token}”.',
      'code.err.string': 'A string literal is not closed.',
      'code.err.noPlot': 'No plot call found, e.g. gg.ggplot(...).',
      'code.err.render': 'Test render failed: {msg}',
      'code.err.invalid': 'Code did not pass the check.',
      'code.err.wasm': 'WASM runtime validation failed.',
      'code.snack.saved': 'Saved and updated',
      'code.snack.savedPreview': 'Saved (reference preview)',
      'code.snack.blocked': 'Code has problems — save blocked',
      'code.snack.renderFail': 'Render failed',

      'chart.histTip': '{lo} – {hi} mm · {n} penguins',
      'chart.boxTip': '{label} · median {med} mpg',
      'chart.nLabel': '{label} · n = {n}',
      'chart.pearson': 'Pearson correlation · −1 to +1'
    }
  };

  var current = DEFAULT;

  function normalize(code) {
    if (!code) return null;
    code = String(code).toLowerCase();
    if (code.indexOf('zh') === 0) return 'zh';
    if (code.indexOf('en') === 0) return 'en';
    return null;
  }

  function readStored() {
    try { return window.localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }
  function writeStored(code) {
    try { window.localStorage.setItem(STORAGE_KEY, code); } catch (e) {}
  }
  function urlParam() {
    try { return new URLSearchParams(window.location.search).get('lang'); } catch (e) { return null; }
  }

  function detect() {
    var choices = [urlParam(), readStored()];
    for (var i = 0; i < choices.length; i++) {
      var n = normalize(choices[i]);
      if (n) return n;
    }
    var nav = (navigator.language || navigator.userLanguage || '').toLowerCase();
    return normalize(nav) || DEFAULT;
  }

  function localeMeta(code) {
    for (var i = 0; i < LOCALES.length; i++) {
      if (LOCALES[i].code === code) return LOCALES[i];
    }
    return LOCALES[0];
  }

  function t(key, vars) {
    var table = DICT[current] || DICT[DEFAULT];
    var str = table[key];
    if (str == null) str = DICT[DEFAULT][key];
    if (str == null) return key;
    if (vars) {
      str = str.replace(/\{(\w+)\}/g, function (_, name) {
        return vars[name] != null ? vars[name] : '{' + name + '}';
      });
    }
    return str;
  }

  function apply(root) {
    root = root || document;
    var nodes = root.querySelectorAll('[data-i18n]');
    Array.prototype.forEach.call(nodes, function (node) {
      node.textContent = t(node.getAttribute('data-i18n'));
    });
    nodes = root.querySelectorAll('[data-i18n-html]');
    Array.prototype.forEach.call(nodes, function (node) {
      node.innerHTML = t(node.getAttribute('data-i18n-html'));
    });
    nodes = root.querySelectorAll('[data-i18n-aria]');
    Array.prototype.forEach.call(nodes, function (node) {
      node.setAttribute('aria-label', t(node.getAttribute('data-i18n-aria')));
    });
    nodes = root.querySelectorAll('[data-i18n-placeholder]');
    Array.prototype.forEach.call(nodes, function (node) {
      node.setAttribute('placeholder', t(node.getAttribute('data-i18n-placeholder')));
    });
  }

  function applyDocumentMeta() {
    if (typeof document.title === 'string') document.title = t('meta.title');
    var desc = document.querySelector('meta[name="description"]');
    if (desc) desc.setAttribute('content', t('meta.desc'));
  }

  function mountSelects() {
    var selects = document.querySelectorAll('[data-lang-select]');
    Array.prototype.forEach.call(selects, function (select) {
      select.innerHTML = '';
      LOCALES.forEach(function (loc) {
        var opt = document.createElement('option');
        opt.value = loc.code;
        opt.textContent = loc.label;
        select.appendChild(opt);
      });
      select.value = current;
      if (!select._i18nBound) {
        select.addEventListener('change', function () { setLocale(select.value); });
        select._i18nBound = true;
      }
    });
  }

  function setLocale(code) {
    var next = normalize(code) || DEFAULT;
    current = next;
    writeStored(next);
    document.documentElement.lang = localeMeta(next).htmlLang;
    apply();
    applyDocumentMeta();
    Array.prototype.forEach.call(document.querySelectorAll('[data-lang-select]'), function (select) {
      select.value = next;
    });
    try {
      window.dispatchEvent(new CustomEvent('gg4py:localechange', { detail: { locale: next } }));
    } catch (e) {}
  }

  function init() {
    current = detect();
    document.documentElement.lang = localeMeta(current).htmlLang;
    apply();
    applyDocumentMeta();
    mountSelects();
  }

  /* ---------- content localization ---------- */

  function copyField(target, source, key) {
    if (source && source[key] != null) target[key] = source[key];
  }

  function localizeSpec(spec, labels) {
    if (!spec) return spec;
    var out = {};
    for (var k in spec) {
      if (Object.prototype.hasOwnProperty.call(spec, k)) out[k] = spec[k];
    }
    if (spec.xLabel != null) out.xLabel = labels[spec.xLabel] || spec.xLabel;
    if (spec.yLabel != null) out.yLabel = labels[spec.yLabel] || spec.yLabel;
    if (spec.items) {
      out.items = spec.items.map(function (item) {
        var copy = {};
        for (var ik in item) {
          if (Object.prototype.hasOwnProperty.call(item, ik)) copy[ik] = item[ik];
        }
        if (item.label != null) copy.label = labels[item.label] || item.label;
        return copy;
      });
    }
    if (spec.groups) {
      out.groups = spec.groups.map(function (grp) {
        var copy = {};
        for (var gk in grp) {
          if (Object.prototype.hasOwnProperty.call(grp, gk)) copy[gk] = grp[gk];
        }
        if (grp.label != null) copy.label = labels[grp.label] || grp.label;
        return copy;
      });
    }
    return out;
  }

  function localeData() {
    var g = window.GG4PY_GALLERY;
    return g && g.i18n ? g.i18n[current] : null;
  }

  function localizeExample(ex) {
    if (!ex) return ex;
    if (current === DEFAULT) return ex;
    var data = localeData();
    if (!data) return ex;

    var labels = data.labels || {};
    var cats = data.categories || {};
    var copy = data.examples ? data.examples[ex.id] : null;

    var out = {};
    for (var k in ex) {
      if (Object.prototype.hasOwnProperty.call(ex, k)) out[k] = ex[k];
    }
    copyField(out, copy, 'title');
    copyField(out, copy, 'desc');
    copyField(out, copy, 'insight');
    copyField(out, copy, 'alt');
    copyField(out, copy, 'dataNote');
    copyField(out, copy, 'keywords');
    out.category = cats[ex.catKey] || ex.category;

    if (ex.legend) {
      out.legend = ex.legend.map(function (item) {
        return { label: labels[item.label] || item.label, cls: item.cls };
      });
    }
    out.spec = localizeSpec(ex.spec, labels);
    return out;
  }

  function localizeCategories() {
    var g = window.GG4PY_GALLERY;
    if (!g) return [];
    var data = localeData();
    var cats = data && data.categories ? data.categories : {};
    return g.categories.map(function (cat) {
      return { key: cat.key, label: cats[cat.key] || cat.label };
    });
  }

  window.GG4PY_I18N = {
    locales: LOCALES,
    defaultLocale: DEFAULT,
    init: init,
    t: t,
    apply: apply,
    setLocale: setLocale,
    getLocale: function () { return current; },
    localizeExample: localizeExample,
    localizeCategories: localizeCategories
  };
})();
