/** UI 文案与语言切换。
 *
 * 结构与 `design/prototype/assets/i18n.js` 一致：`data-i18n` / `data-i18n-html` /
 * `data-i18n-aria` 属性 + `t(key, vars)`；zh/en 两份字典。原型里服务于假图表的
 * `chart.*` 键已删除，新增的键都标了用途。
 */

import type { Locale } from "./types";

const DEFAULT_LOCALE: Locale = "zh";
const STORAGE_KEY = "gg4py.locale";

export const LOCALES: { code: Locale; label: string; htmlLang: string }[] = [
  { code: "zh", label: "中文", htmlLang: "zh-CN" },
  { code: "en", label: "English", htmlLang: "en" },
];

type Dict = Record<string, string>;

const ZH: Dict = {
  "meta.title": "gg4py 图库 — 图形的语法样例",
  "meta.desc":
    "gg4py 的样例图库：每张图都附可直接运行的代码。按标签浏览，打开任意示例查看完整实现。",

  skip: "跳到图库",
  "brand.aria": "gg4py 图库首页",
  "nav.gallery": "图库",
  "nav.idea": "理念",
  "nav.install": "安装",
  "lang.label": "语言",

  "hero.eyebrow": "GG4PY · 样例图库",
  "hero.titleHtml": '用 Python<br>重实现<span class="mark">图形语法</span>。',
  "hero.lead":
    "gg4py 是 ggplot2 4.0.3 图形语法的 Python 重实现：自有 IR、自有渲染器，核心只依赖 numpy。下面每一张图，都附有可以直接运行的代码。",
  "hero.browse": "浏览图库",
  "hero.philosophy": "设计理念",

  "copy.install": "复制",
  "copy.installAria": "复制安装命令",
  "copy.done": "已复制",
  "copy.fail": "复制失败",
  "copy.failMsg": "复制失败，请手动选择文本。",
  "copy.installDone": "安装命令已复制到剪贴板",
  "copy.codeDone": "示例代码已复制到剪贴板",

  "stat.examples": "示例",
  "stat.families": "族",
  "stat.geoms": "几何对象",
  "stat.charts": "图表",

  "feature.tag": "精选示例",
  "feature.micro": "散点图 / SCATTER",
  "feature.desc": "基础散点图：两列数值 + 一列分组。",
  "feature.shuffle": "换一张",
  "feature.shuffleAria": "随机换一张精选示例",

  "gallery.eyebrow": "图表图库",
  "gallery.title": "{n} 张图，一套语法",
  "gallery.note": "按标签浏览。点击任意卡片，查看放大的图形、说明与完整代码。",
  "gallery.loading": "正在加载图库…",
  "gallery.error": "图库数据加载失败，请刷新页面。",
  "filter.label": "标签",
  "filter.aria": "按标签筛选",
  "filter.more": "更多",
  "filter.moreAria": "展开全部标签",
  "filter.panelAria": "全部标签",
  "filter.search": "搜索标签",
  "filter.noTags": "没有匹配的标签",
  "search.label": "搜索示例",
  "chips.all": "全部",

  "empty.title": "没有匹配的示例",
  "empty.text": "换一个关键词，或清除筛选后重新浏览。",
  "empty.clear": "清除筛选",

  "count.total": "{n} 个示例",
  "count.filtered": "{shown} / {total} 个示例",

  "card.openAria": "查看「{title}」的完整代码",
  "card.viewCode": "查看代码",
  "card.moreTags": "+{n}",

  "idea.eyebrow": "为什么是 gg4py",
  "idea.title": "重实现，而不是封装。",
  "idea.lead":
    "gg4py 以 ggplot2 4.0.3 的图形语法为参照，从零实现语法核心、IR 与渲染器，并以 311 份上游 SVG 快照逐像素校准。它不是 matplotlib 或 plotnine 的外壳——核心只依赖 numpy。",
  "principle.1.title": "从零实现的语法核心",
  "principle.1.pHtml":
    "<code>aes</code>、统计变换、几何对象、标度、坐标与分面由纯 Python + numpy 实现，不依赖 pandas 或任何绘图库。",
  "principle.2.title": "一份 IR，多种渲染器",
  "principle.2.p":
    "解析后的几何写入 float32 缓冲与规范 CBOR，成为核心与渲染器之间唯一的交接；桌面交给 skia，浏览器交给 DOM SVG。",
  "principle.3.title": "在浏览器里直接运行",
  "principle.3.p":
    "语法核心可在 Pyodide 中运行，配合 CodeMirror 与 DOM SVG，构成无需后端的在线编辑器。",
  "idea.github": "在 GitHub 查看 gg4py",
  "idea.codeLang": "最小示例",
  "idea.note":
    "同一段图层语法，桌面端可导出 PNG/SVG/PDF，浏览器端交给 DOM SVG；在线编辑器直接运行在 Pyodide 上。",

  "footer.desc":
    "ggplot2 4.0.3 图形语法的 Python 重实现：从零构建语法核心、IR 与渲染器。示例数据来自 gg4py 案例库，页面内的图形由构建期产出的 SVG 呈现。",
  "footer.note": "© 2026 gg4py · 示例代码为演示用途",

  "detail.close": "关闭详情",
  "detail.expand": "全屏查看",
  "detail.collapse": "退出全屏",
  "detail.dataset": "数据集",
  "detail.geom": "几何对象",
  "detail.copy": "复制代码",
  "detail.prev": "上一个",
  "detail.next": "下一个",
  "detail.prevAria": "上一个示例",
  "detail.nextAria": "下一个示例",
  "detail.builtin": "内置数据",
  "detail.noGeom": "无几何对象",
  "detail.insight": "解读",
  "detail.source": "参考来源",
  "detail.sourceAria": "在新窗口打开参考来源 {name}",
  "detail.chartError": "图形渲染失败，已回退缩略图：",
  "detail.codeError": "示例代码加载失败：",
  "detail.export": "导出图形",
  "detail.exportSvgAria": "导出为 SVG",
  "detail.exportPngAria": "导出为 PNG",
  "detail.exportDone": "已导出 {name}",
  "detail.exportFail": "图形还没准备好，暂时无法导出。",

  "code.edit": "编辑",
  "code.cancel": "取消",
  "code.save": "保存",
  "code.inputAria": "编辑示例代码",
  "code.hintView": "点击「编辑」可直接修改图形代码。",
  "code.hint": "修改后点「保存」提交；保存前会先做结构检查。",
  "code.badge": "已修改",
  "code.status.editing": "正在编辑，点「保存」提交。",
  "code.status.checking": "正在检查代码…",
  "code.status.saved": "检查通过，已保存。",
  "code.status.unsaved": "有未保存的修改。",
  "code.status.reset": "已恢复默认代码。",
  "code.err.empty": "代码不能为空。",
  "code.err.brackets": "括号不匹配：缺少「{token}」。",
  "code.err.string": "字符串没有闭合。",
  "code.err.noPlot": "未找到绘图定义（build()、gg.ggplot(...) 或 spec dict）。",
  "code.snack.saved": "已保存",
  "code.snack.blocked": "代码有问题，已阻止保存",
  "code.run": "运行",
  "code.runBooting": "启动中…",
  "code.runRunning": "运行中…",
  "code.reset": "恢复默认",
  "code.traceback": "Traceback",
  "code.output": "输出",
  "code.stderr": "错误输出",
  "code.outputTruncated": "输出（已截断：2000 行 / 64 KB）",
  "code.errorLine": "第 {line} 行",
  "code.status.ok": "运行完成 · {ms} ms · IR {bytes} B",
  "code.status.failed": "运行失败，已保留上一张图。",
  "code.status.timeout": "运行超时，已恢复，可以重新运行。",
  "code.status.fatal": "运行时启动失败。",
  "code.status.booting": "正在启动运行时…",
  "code.status.running": "正在运行…",
  "code.stage.runtime": "加载 Pyodide",
  "code.stage.runtime-ready": "Pyodide 就绪",
  "code.stage.archive": "解包 gg4py",
  "code.stage.packages": "加载数值栈",
  "code.stage.run": "执行代码",
  "code.stage.interrupt": "发送中断",
  "code.stage.ready": "运行时可用",

  "snack.reset": "已恢复默认代码",
  "detail.reset": "恢复默认",
};

const EN: Dict = {
  "meta.title": "gg4py Gallery — samples for the grammar of graphics",
  "meta.desc":
    "A sample gallery for gg4py: every chart ships with runnable code. Browse by tag and open any example for the full implementation.",

  skip: "Skip to gallery",
  "brand.aria": "gg4py gallery home",
  "nav.gallery": "Gallery",
  "nav.idea": "Design",
  "nav.install": "Install",
  "lang.label": "Language",

  "hero.eyebrow": "GG4PY · SAMPLE GALLERY",
  "hero.titleHtml":
    'Rebuild the <span class="mark">grammar of graphics</span><br>in Python.',
  "hero.lead":
    "gg4py is a Python reimplementation of the ggplot2 4.0.3 grammar of graphics: its own IR and renderers, with a core that depends only on numpy. Every chart below ships with code you can run directly.",
  "hero.browse": "Browse gallery",
  "hero.philosophy": "Design notes",

  "copy.install": "Copy",
  "copy.installAria": "Copy install command",
  "copy.done": "Copied",
  "copy.fail": "Copy failed",
  "copy.failMsg": "Copy failed — please select the text manually.",
  "copy.installDone": "Install command copied to clipboard",
  "copy.codeDone": "Example code copied to clipboard",

  "stat.examples": "Examples",
  "stat.families": "Families",
  "stat.geoms": "Geoms",
  "stat.charts": "Charts",

  "feature.tag": "Featured",
  "feature.micro": "Scatter / SCATTER",
  "feature.desc": "A basic scatter: two numeric columns plus a grouping column.",
  "feature.shuffle": "Shuffle",
  "feature.shuffleAria": "Show another random featured example",

  "gallery.eyebrow": "Chart gallery",
  "gallery.title": "{n} charts, one grammar",
  "gallery.note":
    "Browse by tag. Open any card for a larger chart, notes and the full code.",
  "gallery.loading": "Loading the gallery…",
  "gallery.error": "Gallery data failed to load — reload the page.",
  "filter.label": "Tags",
  "filter.aria": "Filter by tag",
  "filter.more": "More",
  "filter.moreAria": "Show all tags",
  "filter.panelAria": "All tags",
  "filter.search": "Search tags",
  "filter.noTags": "No matching tags",
  "search.label": "Search examples",
  "chips.all": "All",

  "empty.title": "No matching examples",
  "empty.text": "Try another keyword, or clear the filters to browse again.",
  "empty.clear": "Clear filters",

  "count.total": "{n} examples",
  "count.filtered": "{shown} / {total} examples",

  "card.openAria": "View the full code for “{title}”",
  "card.viewCode": "View code",
  "card.moreTags": "+{n}",

  "idea.eyebrow": "Why gg4py",
  "idea.title": "A reimplementation, not a wrapper.",
  "idea.lead":
    "gg4py takes the ggplot2 4.0.3 grammar of graphics as its reference and builds the grammar core, IR and renderers from scratch, pixel-calibrated against 311 upstream SVG snapshots. It is not a shell around matplotlib or plotnine — the core depends only on numpy.",
  "principle.1.title": "A grammar core built from scratch",
  "principle.1.pHtml":
    "<code>aes</code>, statistical transforms, geoms, scales, coordinates and facets are implemented in pure Python + numpy, with no dependency on pandas or any plotting library.",
  "principle.2.title": "One IR, many renderers",
  "principle.2.p":
    "Parsed geometry is written into float32 buffers and canonical CBOR — the single hand-off between core and renderers; desktop goes to skia, the browser to DOM SVG.",
  "principle.3.title": "Runs directly in the browser",
  "principle.3.p":
    "The grammar core runs under Pyodide; together with CodeMirror and DOM SVG it forms an online editor that needs no backend.",
  "idea.github": "View gg4py on GitHub",
  "idea.codeLang": "Minimal example",
  "idea.note":
    "The same layered grammar exports PNG/SVG/PDF on desktop and hands off to DOM SVG in the browser; the online editor runs directly on Pyodide.",

  "footer.desc":
    "A Python reimplementation of the ggplot2 4.0.3 grammar of graphics: grammar core, IR and renderers built from scratch. Sample data comes from the gg4py case library; every chart on this page is a build-time SVG.",
  "footer.note": "© 2026 gg4py · Sample code for demonstration",

  "detail.close": "Close details",
  "detail.expand": "View full screen",
  "detail.collapse": "Exit full screen",
  "detail.dataset": "Dataset",
  "detail.geom": "Geoms",
  "detail.copy": "Copy code",
  "detail.prev": "Previous",
  "detail.next": "Next",
  "detail.prevAria": "Previous example",
  "detail.nextAria": "Next example",
  "detail.builtin": "Built-in data",
  "detail.noGeom": "No geoms",
  "detail.insight": "Notes",
  "detail.source": "Source",
  "detail.sourceAria": "Open source {name} in a new tab",
  "detail.chartError": "Live render failed, showing the thumbnail:",
  "detail.codeError": "Failed to load example code:",
  "detail.export": "Export chart",
  "detail.exportSvgAria": "Export as SVG",
  "detail.exportPngAria": "Export as PNG",
  "detail.exportDone": "Exported {name}",
  "detail.exportFail": "The chart is not ready to export yet.",

  "code.edit": "Edit",
  "code.cancel": "Cancel",
  "code.save": "Save",
  "code.inputAria": "Edit example code",
  "code.hintView": "Choose Edit to modify the chart code directly.",
  "code.hint": "Choose Save to commit. Save checks the code structure first.",
  "code.badge": "Edited",
  "code.status.editing": "Editing — choose Save to commit.",
  "code.status.checking": "Checking code…",
  "code.status.saved": "Checks passed — saved.",
  "code.status.unsaved": "Unsaved changes.",
  "code.status.reset": "Default code restored.",
  "code.err.empty": "Code cannot be empty.",
  "code.err.brackets": "Unbalanced brackets: missing “{token}”.",
  "code.err.string": "A string literal is not closed.",
  "code.err.noPlot": "No plot definition found (build(), gg.ggplot(...) or a spec dict).",
  "code.snack.saved": "Saved",
  "code.snack.blocked": "Code has problems — save blocked",
  "code.run": "Run",
  "code.runBooting": "Starting…",
  "code.runRunning": "Running…",
  "code.reset": "Restore default",
  "code.traceback": "Traceback",
  "code.output": "Output",
  "code.stderr": "stderr",
  "code.outputTruncated": "Output (truncated: 2000 lines / 64 KB)",
  "code.errorLine": "line {line}",
  "code.status.ok": "Ran in {ms} ms · IR {bytes} B",
  "code.status.failed": "Run failed — previous chart kept.",
  "code.status.timeout": "Timed out and recovered — ready to run again.",
  "code.status.fatal": "Runtime failed to start.",
  "code.status.booting": "Starting the runtime…",
  "code.status.running": "Running…",
  "code.stage.runtime": "Loading Pyodide",
  "code.stage.runtime-ready": "Pyodide ready",
  "code.stage.archive": "Unpacking gg4py",
  "code.stage.packages": "Loading numeric stack",
  "code.stage.run": "Executing",
  "code.stage.interrupt": "Sending interrupt",
  "code.stage.ready": "Runtime ready",

  "snack.reset": "Default code restored",
  "detail.reset": "Restore default",
};

const DICT: Record<Locale, Dict> = { zh: ZH, en: EN };

let current: Locale = DEFAULT_LOCALE;
const listeners: ((locale: Locale) => void)[] = [];

function normalize(code: string | null | undefined): Locale | null {
  if (!code) return null;
  const lower = code.toLowerCase();
  if (lower.startsWith("zh")) return "zh";
  if (lower.startsWith("en")) return "en";
  return null;
}

function readStored(): string | null {
  try {
    return window.localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

function detect(): Locale {
  const fromUrl = new URLSearchParams(window.location.search).get("lang");
  return (
    normalize(fromUrl) ??
    normalize(readStored()) ??
    normalize(navigator.language) ??
    DEFAULT_LOCALE
  );
}

function localeMeta(code: Locale) {
  return LOCALES.find((item) => item.code === code) ?? LOCALES[0]!;
}

export function t(key: string, vars?: Record<string, string | number>): string {
  const table = DICT[current] ?? DICT[DEFAULT_LOCALE];
  let text = table[key] ?? DICT[DEFAULT_LOCALE][key] ?? key;
  if (vars) {
    text = text.replace(/\{(\w+)\}/g, (match, name: string) =>
      vars[name] != null ? String(vars[name]) : match,
    );
  }
  return text;
}

export function locale(): Locale {
  return current;
}

/** 取当前语言的本地化字段。 */
export function pick(value: { zh: string; en: string } | string): string {
  if (typeof value === "string") return value;
  return current === "en" ? value.en || value.zh : value.zh;
}

function applyText(root: ParentNode = document): void {
  root.querySelectorAll<HTMLElement>("[data-i18n]").forEach((node) => {
    node.textContent = t(node.getAttribute("data-i18n") ?? "");
  });
  root.querySelectorAll<HTMLElement>("[data-i18n-html]").forEach((node) => {
    node.innerHTML = t(node.getAttribute("data-i18n-html") ?? "");
  });
  root.querySelectorAll<HTMLElement>("[data-i18n-aria]").forEach((node) => {
    node.setAttribute("aria-label", t(node.getAttribute("data-i18n-aria") ?? ""));
  });
  root.querySelectorAll<HTMLElement>("[data-i18n-placeholder]").forEach((node) => {
    node.setAttribute("placeholder", t(node.getAttribute("data-i18n-placeholder") ?? ""));
  });
}

function applyDocumentMeta(): void {
  document.title = t("meta.title");
  const desc = document.querySelector('meta[name="description"]');
  if (desc) desc.setAttribute("content", t("meta.desc"));
}

function mountSelects(): void {
  document.querySelectorAll<HTMLSelectElement>("[data-lang-select]").forEach((select) => {
    select.innerHTML = "";
    for (const item of LOCALES) {
      const option = document.createElement("option");
      option.value = item.code;
      option.textContent = item.label;
      select.appendChild(option);
    }
    select.value = current;
    if (!select.dataset.bound) {
      select.addEventListener("change", () => setLocale(select.value));
      select.dataset.bound = "1";
    }
  });
}

export function setLocale(code: string): void {
  current = normalize(code) ?? DEFAULT_LOCALE;
  try {
    window.localStorage.setItem(STORAGE_KEY, current);
  } catch {
    /* 隐私模式下 localStorage 可能不可写；语言选择仍然生效。 */
  }
  document.documentElement.lang = localeMeta(current).htmlLang;
  applyText();
  applyDocumentMeta();
  document
    .querySelectorAll<HTMLSelectElement>("[data-lang-select]")
    .forEach((select) => (select.value = current));
  for (const listener of listeners) listener(current);
}

export function onLocaleChange(listener: (locale: Locale) => void): void {
  listeners.push(listener);
}

export function initI18n(): void {
  current = detect();
  document.documentElement.lang = localeMeta(current).htmlLang;
  applyText();
  applyDocumentMeta();
  mountSelects();
}
