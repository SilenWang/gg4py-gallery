# f6b0270c-f7c5-4e07-a741-425c60ffe856 implementation handoff

This archive is the source of truth for turning the design into production code. Start from `index.html`, then preserve the visual system, responsive behavior, and interactions found in the exported files.

## Implementation target
- Build production UI from the exported design, not a loose reinterpretation.
- Preserve typography scale, spacing rhythm, color tokens, border radii, shadows, motion timing, and component states.
- Replace static placeholders only when the target app has real data or functional equivalents.
- Keep generated product UI free of OpenDesign chrome, preview labels, or design-process annotations.
- Treat this handoff as a visual contract: if implementation choices conflict, match the exported pixels and behavior first, then refactor internals.

## Source map
- Primary entry: `index.html`
- HTML screens detected: 1
- Stylesheets detected: 1
- Script/component files detected: 4
- Supporting assets detected: 0

## Responsive contract
Validate the implementation across this 2025–2026 viewport matrix:
- Mobile compact: 360×800
- Mobile standard: 390×844
- Mobile large: 430×932
- Foldable / small tablet: 600×960
- Tablet portrait: 820×1180
- Tablet landscape: 1024×768
- Laptop: 1366×768
- Desktop: 1440×900
- Wide desktop: 1920×1080

For responsive web exports, treat these as a modern breakpoint system for one adaptive web experience, not three fixed screenshots. Do not split responsive web into unrelated native app screens unless the project explicitly includes native targets. Use semantic layout thresholds, fluid `clamp()` type/spacing, and container queries where component width matters more than viewport width. Preserve any CSS media queries, container queries, fluid `clamp()` scales, and layout changes already present in the exported files.

## Design fidelity contract
- Extract reusable tokens before writing components: background, surface, foreground, muted text, border, accent, radius, shadow, spacing, type scale, and motion duration/easing.
- Map product screens, in-app modules/components, optional landing page, and optional OS widget surfaces before coding. Keep these surfaces separate in the target architecture.
- Match layout geometry: max-widths, gutters, grid columns, card proportions, sticky/fixed elements, and viewport-specific navigation.
- Preserve real copy, labels, and data shown in the export. Do not replace specific text with generic marketing filler.
- Preserve interactive affordances: hover, focus, pressed, disabled, loading, validation, copy/share, tab/accordion, modal/sheet, and keyboard states where present.
- Preserve accessibility semantics when converting: headings stay hierarchical, controls remain buttons/links/inputs, focus states stay visible.
- Do not keep prototype-only annotations, frame labels, or OpenDesign chrome in the production UI.

## CJX-ready UX contract
- Use `DESIGN-MANIFEST.json` as the machine-readable map for screens, app modules, OS widgets, landing pages, tokens, interactions, and viewport checks.
- Screen-file-first: when multiple user-facing surfaces exist, implement each HTML screen as its own route/file. Treat `index.html` as a launcher/overview when the manifest marks it that way, not as a combined final UI.
- If `landing.html`, app screens, platform screens, or OS widget files exist, preserve those boundaries in the target app instead of merging them into one page.
- A single self-contained `index.html` is acceptable only when the export truly contains one user-facing screen and its CSS/JS are structured enough to extract tokens, components, states, and behavior.
- If separate `css/` or `js/` files exist, treat them as source of truth for token/component/interactions before porting to React, Vue, SwiftUI, Compose, or another target stack.
- In-app modules/components are product UI blocks inside the app. OS widgets are home-screen/lock-screen/quick-access surfaces outside the app. Do not merge those concepts.

## Color and brand contract
- Use the exported design tokens and product/domain context as the color source of truth.
- Do not introduce warm beige / cream / peach / pink / orange-brown background washes unless they are already explicit brand/reference colors in the export.
- A stylesheet or design/token file was detected; inspect it for canonical color variables before choosing framework theme tokens.

## Implementation sequence for AI coding tools
1. Open `index.html` and `DESIGN-MANIFEST.json`; identify every screen file, launcher/overview file, app module, and interaction before coding.
2. If multiple HTML screens exist, map them to separate routes/surfaces first; do not merge `landing.html`, product app screens, platform screens, or OS widgets into one route.
3. Extract a token table from CSS/root styles and inline styles before building framework components.
4. Build product screens and domain-specific in-app modules from largest layout regions down to controls; avoid starting with isolated atoms that lose spatial intent.
5. Port responsive behavior across the modern viewport matrix and test each semantic breakpoint before cleanup.
6. Port interactions and states, then replace static placeholders only with real app data or functional equivalents.
7. Keep optional landing page and OS widget surfaces as separate surfaces if present.
8. Compare final screenshots against the export at 360×800, 390×844, 430×932, 820×1180, 1024×768, 1366×768, 1440×900, and 1920×1080 before declaring done.

## Entry points
- `index.html`

## Styles
- `assets/styles.css`

## Scripts/components
- `assets/app.js`
- `assets/charts.js`
- `assets/data.js`
- `assets/i18n.js`

## Assets and supporting files
- None detected

## Coding checklist for AI tools
1. Inspect `index.html` and `DESIGN-MANIFEST.json` first and identify reusable components before coding.
2. Implement each user-facing screen file as its own route/surface; keep launcher, landing, app, platform, and OS widget files separate.
3. Extract design tokens into the target stack: colors, type scale, spacing, radius, shadows, and motion.
4. Implement layout with real 2025–2026 responsive breakpoints, fluid type/spacing, and container-query-aware component behavior; test with no horizontal overflow.
5. Preserve interactive controls, hover/focus/pressed states, form behavior, validation, and copy actions where present.
6. Implement domain-specific in-app modules with real states; do not flatten them into generic cards.
7. Keep landing page, product screens, and OS widget/quick-access surfaces separate when present.
8. Confirm the production result visually matches the exported design before refactoring internals.
9. Reject implementation shortcuts that flatten the design into generic cards, generic gradients, placeholder stats, or framework-default typography.
10. If a detail is ambiguous, keep the exported HTML/CSS/JS behavior rather than inventing a new pattern.

## gg4py 站点增补契约（SIL-1186）

`design/prototype/` 是视觉契约；站点加载的是 `src/site/style/` 下的移植副本，改原型
不会进 `dist/`。下面三个控件只有实现、原型里没有原始设计稿，这里按站点实现补齐，
作为后续改动的对照基准。补齐只动原型，不改变 `dist/` 产物，因此**不重出截图基线**。

### 1. 精选示例「换一张」

- 位置：`.feature-top` 右侧，与 `.micro` 同处 `.feature-top-end`（flex，gap `--space-2`）。
  `.micro` 最长 22ch，超出省略，保证按钮不被挤走。
- 尺寸：桌面 min-height 32px、padding `0 10px`、gap 6px；≤720px 抬到 44px（触控目标）。
- 形态：`--radius-pill` 胶囊，1px `--border-soft`，`--surface` 底；12px / 500 文本；
  图标 16px，取 `--accent`。
- 状态：hover → 边框 `accent` 60% 透明 + `--surface-warm` 底、`--fg` 字；active →
  `--accent-active`；focus 走全局 `--focus-ring`（`box-shadow`）。
- 层级：`z-index: 4`，压在整卡热点 `.card-cover`（3）之上，点击不会被卡片吃掉。
- 动效：换图时 `.feature.is-swapping .feature-chart` 做 250ms（`--motion-base`）淡入 +
  4px 位移，卡片与按钮不动，不触发整块重排；`prefers-reduced-motion` 下关闭。
- 语义：`<button type="button">`，`aria-label`「随机换一张精选示例」。

### 2. 标签「更多」与展开面板

收起态：

- 位置：筛选栏 `.filter-tags` 行尾，紧接单行滚动的 chips。
- 尺寸：min-height 34px、padding `0 12px`、gap 6px；≤720px 抬到 44px。
- 内容：「更多」+ 被折叠标签数（`--font-mono` 11px、`--accent`）+ 16px 下箭头。
- 状态：`aria-expanded="false"` 为默认；hover 与 `aria-expanded="true"` 共用一套
  「`--surface-warm` 底 + `accent` 60% 边框」；展开时箭头旋转 180°（150ms）。
- 全部标签都放得下时按钮 `hidden`，不留空位。

展开面板：

- 方向：默认向下，`top: calc(100% + var(--space-2))`，右缘对齐按钮右侧；下方剩余
  高度不够且上方更宽裕时加 `.is-up`，`top: auto; bottom: calc(100% + var(--space-2))`。
- 尺寸：`width: min(360px, calc(100vw - 32px))`，≤1199px 改为左右贴齐筛选栏；
  `padding: var(--space-3)`、`--radius-lg`、`--border-soft` 1px。
- 高度：`min(60vh, 420px, var(--tag-panel-room))`，≤1199px 为
  `min(56vh, 380px, …)`。`--tag-panel-room` 由 `gallery.ts` 在打开/滚动/改尺寸时
  实测写入，表示锚点这一侧**扣掉两段 8px 后**的剩余高度。
- 内部：搜索框 38px 胶囊（focus 用 `--focus-ring`）；选项两列、36px、`--radius-sm`；
  选中项 `aria-pressed="true"` 用 `accent` 10% 底 + 60% 边框；无结果显示
  `.tag-panel-empty`。
- 语义：`role="dialog"` + `aria-modal="false"` + `aria-label`；触发按钮
  `aria-expanded` / `aria-controls="tag-panel"` 同步；Esc 与点击外部关闭。
- 原型默认展示展开态（`aria-expanded="true"`、面板无 `hidden`）以便对照；
  线上打开页时是收起态。
- 动效：入场 150ms，向下从 -4px、向上从 +4px 淡入；减弱动效时直接给终态。

边缘留白（本条的决策，留档）：

- 面板与锚点之间、面板与视口上/下边缘之间**各留 `--space-2`（8px）**。
  `room = 这一侧剩余高度 - 2 × 8px`：面板本身离锚点 8px，剩下 8px 才是视口边缘。
- 选「把边缘留白一起扣进 `room`」而不是「只改注释」：代码注释本来就写着两侧各留
  8px，而 1366×768 实测面板底 767.7 / 视口 768（只剩 0.3px）是真的贴边。
  修复后实测：1366×768 面板底 760、距视口底 8.27px；1440×420 翻到上方的面板
  高 177px、距视口顶 8.23px，搜索与列表仍可用。`tests/site.spec.ts` 在
  1366×768 断言上下各 ≥ 8px。
- 已知边界：视口极矮时 `room` 会小到面板只剩一条可滚动列表（找标签仍可用），
  这是可接受的下限，不再设 120px 之类的固定最小值。

### 3. 详情「全屏」

- 位置：`.detail-actions` 内、「关闭」左侧；`icon-btn` 44×44；`margin: -6px 0 0`
  与「关闭」同一条光学基线（去掉会让标题与图表整体下移 6px）。
- 图标：展开/收起两个 24px 图标叠放，`.is-expanded` 时切换显隐，不换按钮尺寸。
- 状态：`aria-pressed="false" | "true"`；`aria-label` 在「全屏查看 / 退出全屏」间切换。
- 展开：优先 `dialog.requestFullscreen()`；不支持时退化为 `.is-expanded`。两者共用
  100vw × 100vh、`border-radius: 0`；≥821px 时列宽 `1.22fr / 0.78fr`。
- 全屏下的图表：`max-height: calc(100vh - 380px)`、宽度随比例回退并水平居中。左栏
  变宽后 `width:100%` 的图会跟着长高，1440×900 曾把 x 轴标签切在栏底外 50px。
- 原型默认是收起态（与线上初始状态一致）。

## SIL-1460 增补：双页信息架构（2026-12-31）

OpenDesign 最终稿把站点拆为两页，本目录（视觉契约）同步为双页，但**不回退
SIL-1186 增补**（换一张 32px、更多面板、详情全屏等原型细化与生产增强仍以现有
`design/prototype/` 与生产实现为准）：

- `index.html`（图库页）：四项导航 + CTA「开始使用」→ `guide.html#install`；
  hero 只保留文案与数据统计，不再放安装命令与按钮组；`#idea` 整节迁出到
  `guide.html#idea`（新增第 4 条原则「逐像素对齐上游」）。
- `guide.html`（指南页）：`guide-hero` + 右侧 `toc-card`（01 设计理念 / 02 安装 /
  03 MCP 服务），三节 `#idea` / `#install` / `#mcp`；文案与交互契约见该页
  `data-i18n*` 键与 `assets/guide.js`（页签 ARIA + 方向键、复制、TOC
  IntersectionObserver `-20% 0px -65% 0px`、app-bar `is-scrolled`）。
- 冲突处理：OpenDesign 导出的 `styles.css` / `app.js` 为旧基线，生产端只合入
  guide 专属 CSS 块与指南交互；首页保留生产数据驱动的四项统计（示例 / 族 /
  几何对象 / 图表）、稳定编号、导出、编辑器、深链等能力。`guide.toc.2.desc`
  设计稿滞后文案已按最终页签修正（zh「pip 作为库，pixi / conda 频道安装」，
  en `pip as a library, pixi and conda channels`）。

## SIL-1461 增补：移除顶栏「开始使用」CTA（2026-12-31）

OpenDesign 2026-12-31 13:17 更新稿（run `44dd4ef9-b922-4250-8a39-dd5bb7c0eb11`）
去掉与导航「安装」重复的顶栏 CTA，本目录同步：

- `index.html` / `guide.html`：`.app-actions` 内移除 `.app-cta`（「开始使用」→
  `guide.html#install` / `#install`），只保留语言切换；导航四项、页脚与页面主体不变。
- `assets/i18n.js`：删除 `nav.cta`（zh「开始使用」/ en `Get started`），其余文案不变；
  SIL-1460 对 `guide.toc.2.desc` 的修正保留。
- 生产侧同时移除 `prototype.css` 中仅为 CTA 存在的 ≤400px 适配块；`.app-actions`
  的移动端右对齐、≤430px 间距收紧与语言切换 44px 触控高度保留，360px 英文顶栏不溢出。
- 截图基线：首页顶栏移除按钮后，`home-*.png` 受影响基线同步重生成。
