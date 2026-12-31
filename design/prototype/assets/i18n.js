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
      'nav.idea': '设计理念',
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

      // —— guide 页（SIL-1460，OpenDesign 2026-12-31 最终稿）——
      "nav.mcp": "MCP",
      "nav.main": "主导航",
      "nav.footer": "页脚导航",
      "meta.guideTitle": "gg4py 指南 — 设计理念、安装与 MCP",
      "meta.guideDesc": "gg4py 的设计理念与使用方法：pip / pixi 安装、第一张图、MCP 只读服务与 6 个工具。",
      "skip.guide": "跳到正文",
      "guide.eyebrow": "设计理念 · 使用指南",
      "guide.titleHtml": "把图形语法，<br><span class=\"mark\">重写一遍</span>。",
      "guide.lead": "gg4py 以 ggplot2 4.0.3 的图形语法为参照，从零实现语法核心、IR 与两套渲染器。这一页说明它为什么这样写，以及如何装上它、把图库接进你的 Agent。",
      "guide.badge.spec": "Python 3.12+",
      "guide.badge.core": "核心只依赖 numpy",
      "guide.badge.mcp": "MCP 只读",
      "guide.cta.install": "安装 gg4py",
      "guide.cta.gallery": "回到图库",
      "guide.toc.aria": "本页目录",
      "guide.toc.1.title": "设计理念",
      "guide.toc.1.desc": "语法核心、IR 与两套渲染器",
      "guide.toc.2.title": "安装",
      "guide.toc.2.desc": "pip 作为库，pixi / conda 频道安装",
      "guide.toc.3.title": "MCP 服务",
      "guide.toc.3.desc": "让 Agent 检索案例、读代码",
      "principle.4.title": "逐像素对齐上游",
      "principle.4.p": "以 311 份 ggplot2 上游 SVG 快照校准文本度量、线宽与坐标，1 pt = 1 px，跨渲染器保持同一份几何。",
      "install.eyebrow": "安装",
      "install.title": "三条路径，同一个包。",
      "install.lead": "pip、pixi 与 conda 三条安装路径，选你现有环境里最顺手的一条。",
      "install.tab.pip": "pip · 作为库",
      "install.tab.pixi": "pixi · 频道安装",
      "install.tab.conda": "conda · 频道安装",
      "install.tabsAria": "安装方式",
      "install.check.title": "装完自检",
      "install.pip.note": "发布在 PyPI。推荐安装 render extra：包含 ggsave 的 PNG / SVG / PDF 输出，图才能真正保存下来。",
      "install.pixi.note": "从 prefix.dev 的 sylens 频道安装：项目环境用 pixi add，命令行工具可全局安装。",
      "install.conda.note": "sylens 频道提供 gg4py，conda-forge 提供 numpy、skia-python 等依赖。",
      "install.cmd.core": "语法核心 + IR 导出",
      "install.cmd.render": "完整安装：PNG / SVG / PDF 保存",
      "install.recommended": "推荐",
      "install.cmd.verify": "确认解释器与版本",
      "install.cmd.pixiChannel": "为项目添加频道",
      "install.cmd.pixiAdd": "安装到项目环境",
      "install.cmd.pixiGlobal": "全局安装（CLI）",
      "install.cmd.condaInstall": "安装到当前环境",
      "install.cmd.condaCreate": "新建独立环境",
      "install.extras.title": "按用途选 extra",
      "install.extra.render": "PNG / SVG / PDF 导出（skia-python + uharfbuzz）",
      "install.extra.data": "pandas / Arrow 输入适配",
      "install.extra.diff": "参考图与产物对比（Pillow）",
      "install.extra.all": "render + data + diff",
      "install.req.title": "环境要求",
      "install.req.python": "Python 3.12 及以上",
      "install.req.os": "桌面 / 服务端渲染目前支持 Linux x86-64",
      "install.req.font": "CJK 标签需要系统 CJK 字体",
      "install.req.browser": "浏览器端走 Pyodide，无需本地安装",
      "install.first.title": "第一张图",
      "install.first.note": "ggsave 按文件后缀选设备；aes() 的值是字符串表达式，+ 返回新对象。",
      "install.channel.foot": "频道托管在 prefix.dev，版本与依赖以频道页面为准。",
      "install.copy": "复制",
      "install.copied": "命令已复制",
      "install.copiedMsg": "安装命令已复制到剪贴板",
      "mcp.eyebrow": "MCP 服务",
      "mcp.title": "让 Agent 自己来取图。",
      "mcp.lead": "站点在 /mcp 暴露一个只读端点：Agent 可以检索案例、取源码与成图指南、读钉住内核版本的语法文档。服务端不执行代码、不渲染、不存会话。",
      "mcp.badge": "只读 · 无状态 · 6 个工具",
      "mcp.endpoint.label": "端点",
      "mcp.tabsAria": "MCP 接入方式",
      "mcp.endpoint.note": "MCP 2026-07-28，一条 JSON-RPC 一次 POST；发现入口为 server/discover，GET 返回 405。",
      "mcp.tab.claude": "Claude Code",
      "mcp.tab.json": "通用 JSON",
      "mcp.tab.curl": "curl 自检",
      "mcp.config.note": "连上之后先调 get_started：它会返回安装矩阵、环境自检与标准工作流。",
      "mcp.tools.title": "6 个使用指导工具",
      "mcp.tools.note": "不进行云端计算：工具只返回提示词、案例与用法，由 Agent 在本地安装并运行。",
      "mcp.tool.started": "安装矩阵、环境自检与标准工作流。",
      "mcp.tool.syntax": "钉住内核版本的安装与语法文档。",
      "mcp.tool.families": "全部图形族、案例数与指南覆盖状态。",
      "mcp.tool.search": "按关键词、族或标签检索案例摘要。",
      "mcp.tool.case": "单案例完整源码、依赖、运行命令与要点。",
      "mcp.tool.guide": "某族的成图指南：数据形态、映射、参数与坑。",
      "mcp.flow.title": "推荐工作流",
      "mcp.flow.1": "get_started 确认本地环境与安装方式。",
      "mcp.flow.2": "search_cases 按关键词、族或标签找候选图。",
      "mcp.flow.3": "get_case 取完整源码、依赖与运行命令。",
      "mcp.flow.4": "get_drawing_guide 读成图要点，再在本地复跑。",
      "mcp.boundary.title": "只读边界",
      "mcp.boundary.body": "MCP 只读构建产物：不执行 gg4py、不渲染、不写文件。所有代码都在你的本地运行。",
      "mcp.docs": "阅读 MCP 文档",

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

      // —— guide 页（SIL-1460，OpenDesign 2026-12-31 最终稿）——
      "nav.mcp": "MCP",
      "nav.main": "Main navigation",
      "nav.footer": "Footer navigation",
      "meta.guideTitle": "gg4py guide — design notes, install and MCP",
      "meta.guideDesc": "How gg4py is built and how to use it: pip and pixi install, a first plot, and the read-only MCP service with six tools.",
      "skip.guide": "Skip to content",
      "guide.eyebrow": "DESIGN NOTES · USAGE",
      "guide.titleHtml": "Rewrite the<br><span class=\"mark\">grammar</span>.",
      "guide.lead": "gg4py takes the ggplot2 4.0.3 grammar of graphics as its reference and builds the grammar core, IR and two renderers from scratch. This page explains the design and how to install it, then wire the gallery into your agent.",
      "guide.badge.spec": "Python 3.12+",
      "guide.badge.core": "numpy-only core",
      "guide.badge.mcp": "Read-only MCP",
      "guide.cta.install": "Install gg4py",
      "guide.cta.gallery": "Back to gallery",
      "guide.toc.aria": "On this page",
      "guide.toc.1.title": "Design notes",
      "guide.toc.1.desc": "Grammar core, IR and two renderers",
      "guide.toc.2.title": "Install",
      "guide.toc.2.desc": "pip as a library, pixi and conda channels",
      "guide.toc.3.title": "MCP service",
      "guide.toc.3.desc": "Let agents search cases and read code",
      "principle.4.title": "Pixel-calibrated against upstream",
      "principle.4.p": "Text metrics, line widths and coordinates are calibrated against 311 upstream ggplot2 SVG snapshots, with 1 pt = 1 px so both renderers share one geometry.",
      "install.eyebrow": "INSTALL",
      "install.title": "Three paths, one package.",
      "install.lead": "Install from pip, pixi or conda — pick whichever your environment already uses.",
      "install.tab.pip": "pip · library",
      "install.tab.pixi": "pixi · channel",
      "install.tab.conda": "conda · channel",
      "install.tabsAria": "Install method",
      "install.check.title": "Verify the install",
      "install.pip.note": "Published on PyPI. The render extra is recommended: it adds ggsave output for PNG / SVG / PDF, so charts can actually be saved.",
      "install.pixi.note": "Install from the sylens channel on prefix.dev: use pixi add for a project environment, or install globally for the CLI.",
      "install.conda.note": "The sylens channel provides gg4py; conda-forge supplies numpy, skia-python and the other dependencies.",
      "install.cmd.core": "Grammar core + IR export",
      "install.cmd.render": "Full install: PNG / SVG / PDF export",
      "install.recommended": "Recommended",
      "install.cmd.verify": "Check the interpreter and version",
      "install.cmd.pixiChannel": "Add the channel to a pixi workspace",
      "install.cmd.pixiAdd": "Install into the project environment",
      "install.cmd.pixiGlobal": "Install globally for the CLI",
      "install.cmd.condaInstall": "Install into the current environment",
      "install.cmd.condaCreate": "Create a dedicated environment",
      "install.extras.title": "Pick an extra",
      "install.extra.render": "PNG / SVG / PDF output (skia-python + uharfbuzz)",
      "install.extra.data": "pandas / Arrow input adapters",
      "install.extra.diff": "Reference-image diffing (Pillow)",
      "install.extra.all": "render + data + diff",
      "install.req.title": "Requirements",
      "install.req.python": "Python 3.12 or newer",
      "install.req.os": "Desktop and server rendering currently target Linux x86-64",
      "install.req.font": "CJK labels need a system CJK font",
      "install.req.browser": "The browser build runs on Pyodide, with nothing to install",
      "install.first.title": "First plot",
      "install.first.note": "ggsave picks the device from the file suffix; aes() takes string expressions and + returns a new object.",
      "install.channel.foot": "Channels are hosted on prefix.dev; versions and dependencies follow the channel page.",
      "install.copy": "Copy",
      "install.copied": "Copied",
      "install.copiedMsg": "Command copied to clipboard",
      "mcp.eyebrow": "MCP SERVICE",
      "mcp.title": "Let the agent fetch the charts.",
      "mcp.lead": "The site exposes a read-only endpoint at /mcp: agents can search cases, fetch source and drawing guides, and read syntax docs pinned to the kernel. The server never executes code, renders, or stores sessions.",
      "mcp.badge": "Read-only · stateless · 6 tools",
      "mcp.endpoint.label": "Endpoint",
      "mcp.tabsAria": "MCP connection",
      "mcp.endpoint.note": "MCP 2026-07-28 over stateless HTTP; discovery starts at server/discover and GET returns 405.",
      "mcp.tab.claude": "Claude Code",
      "mcp.tab.json": "Generic JSON",
      "mcp.tab.curl": "curl check",
      "mcp.config.note": "Once connected, call get_started first: it returns the install matrix, a self-check and the standard workflow.",
      "mcp.tools.title": "6 guidance tools",
      "mcp.tools.note": "No cloud compute: the tools only return prompts, cases and usage notes; the agent installs and runs everything locally.",
      "mcp.tool.started": "Install matrix, environment self-check and workflow.",
      "mcp.tool.syntax": "Install and syntax docs pinned to the kernel.",
      "mcp.tool.families": "Every family with case counts and guide coverage.",
      "mcp.tool.search": "Search case summaries by keyword, family or tag.",
      "mcp.tool.case": "Full source, dependencies, run command and notes for one case.",
      "mcp.tool.guide": "Drawing guide for a family: data shape, mappings, args and pitfalls.",
      "mcp.flow.title": "Suggested workflow",
      "mcp.flow.1": "get_started to confirm the local environment and install path.",
      "mcp.flow.2": "search_cases by keyword, family or tag to shortlist charts.",
      "mcp.flow.3": "get_case for full source, dependencies and the run command.",
      "mcp.flow.4": "get_drawing_guide for the family, then run the code locally.",
      "mcp.boundary.title": "Read-only boundary",
      "mcp.boundary.body": "MCP reads build artefacts only: it does not run gg4py, render, or write files. All code runs on your machine.",
      "mcp.docs": "Read the MCP docs",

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
