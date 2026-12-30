# 图库内容

读完这一篇，你能说清站内每张图分别从哪来、目录里放什么，以及新增一条示例要改哪些文件。

## 口径：只收本仓库 `docs/cases/` 的成品图

`docs/cases/<case-id>/` 是图库的唯一数据源，一条示例一个目录。构建期 `build:data`
只扫这个目录，**案例数直接从带 `meta.toml` 的目录数推导**（SIL-1172）：新增或删除
案例不用改任何计数常量。唯一保留的常量是 `src/build/case_source.py` 的
`BASELINE_CASES = 248` 下限——案例目录被删/漏读到跌破基线时整体失败，不会静默少图
（SIL-1298 把基线从 79 上调到当前总量 248）。
内核 gg4py 仓库里的 532 条回归语料不参与本站任何产物。

条数以构建产物 `dist/data/gallery.json` 为准（`cases` / `families` / `tags` 三个数组的
长度）。站点 hero、图库标题和计数都从这份数据渲染，测试也从产物读，不写死。
**2026-12-17 快照：248 条示例 / 52 个图形族 / 58 个筛选标签。**

## 来源

每条示例在 `meta.toml` 的 `source` 里登记出处，详情页据此显示「参考来源」。
按上游站点统计：

| 上游 | 条数 | 说明 |
| --- | --- | --- |
| R Graph Gallery | 149 | 对照公开教学页面的 R 代码，用 gg4py 的 ggplot2 兼容语法重写；`local:r-graph-gallery/<slug>` 会拼成可点的原页链接 |
| SRplot（微生信） | 99 | 一部分按页面表单参数与示例数据复刻（页面本身不公开源码），一部分对照 R/svglite 产物复刻；能解析出页面 URL 的给出可点链接 |

`meta.toml` 的 `source` 是批次内部口径（`local:` / `SRplot ...` / `svglite ...`），
`_source()` 把它拆成页面要用的 `{label, url}`：拆不出 URL 时保留来源名，页面显示纯文本，
不伪造链接。`SBIM Graph Gallery: <页名> (url)` 会拆成
`{"label": "SBIM Graph Gallery", "url": <url>}`；只有前缀、括号里没有 URL 时
`url` 为 `None`，同样显示纯文本。

## 一条示例的目录

```
docs/cases/gallery-line-basic/
├── plot.py        # 浏览器可运行的源码：build() 返回 {"plot": ggplot(...), "size": [宽, 高]}
├── meta.toml      # no / family / features / title / source / notes / ci / tolerance（预留）
├── expected.svg   # 参考图，根节点尺寸是 pt，与 IR 的 Scene.size 一致
└── data/          # 可选：原始数据 CSV（只作文档 / 追溯；plot.py 走 load_dataset）
```

`meta.toml` 的常用字段：

| 字段 | 含义 |
| --- | --- |
| `no` | 稳定编号（SIL-1452）：全局唯一、只增不减；卡片角标、详情头与 `?case=<编号>` 深链都引用它。由 `pixi run numbers:assign` 分配、`numbers:check` 校验，不在构建/运行时临时生成 |
| `family` | 图形族，决定卡片归类与筛选标签（未登记的族会退回 API 名） |
| `features` | 用到的特性词，构建期折成能力标签并生成筛选标签 |
| `title` | 标题；`head：tail` 形式会拆成中英两组 |
| `source` | 上游出处，见上一节 |
| `notes` | 复刻说明；详情页「解读」优先展示它 |
| `ci` | 参考图类型：`true` = svglite 基线（20 条），`false` = 站点渲染器自产基线（228 条）；`tests/parity.py` 的 `is_self_baseline()` 据此决定对拍归一化分叉 |
| `tolerance` | 预留字段，当前未生效：20 条 case 的 `meta.toml` 里写了 `{ png = ... }`，但仓库里没有消费点，像素对拍只用全局阈值 |

`features` 只登记「R 函数 / 参数名 → 内核能力词」的折算。已经是能力词、但钉住的内核
taxonomy 没有对应词的 2D 统计词（`stat-bin-2d` / `stat-density-2d`）明确不登记：折成
1D 的 `stat-bin` / `stat-density` 会把二维分箱误标成「直方图 / 密度」，而族标签
（`geom-bin2d` 二维分箱）已经覆盖。中文「解读」不罗列这些 API 特性词，完整词表保留在
英文 `Features:` 行（SIL-1175）。

## 数据集入口

内置数据集统一走 `ggio.datasets.load_dataset()`（SIL-1355 / SIL-1356）：

- 内置名（`mtcars` / `iris` / `mpg` / `economics` / `midwest` / `txhousing` / `diamonds`）
  由内核 manifest 解析；小数据集随 `gg4py.tar`，大数据集由 `build:runtime` 按内容
  寻址落到 `dist/runtime/datasets/<name>-<sha8>.csv`，页面同源按需拉取；
- 任意 `http(s)://` URL 由 `load_dataset("https://…")` 下载并解析，错误分支由
  `ggio.datasets` 统一暴露；
- 同一份 `plot.py` 在本地 CPython 与浏览器 Pyodide 走同一个入口；双端 IR 逐字节
  对比由 `pixi run datasets:parity` 复跑。
- `plot.py` 里**不得再内联内置数据集副本**（含子集/抽样）：`gallery-boxplot-continuous-variable`
  的 `diamonds` 也是先 `load_dataset("diamonds")` 再做确定性抽样；`gallery-parallel-coords`
  的 `mpg` / `cyl` / `hp` / `wt` 从 `load_dataset("mtcars")` 取，只有非内置列 `price`
  保留字面量。`tests/test_gallery_datasets.py` 的
  `test_no_inline_builtin_dataset_copies` 会扫描全部 `plot.py` 的 CSV 表头/数值块与
  4 列行字面量，发现内置数据集副本即失败。
- 不使用内置数据集、纯粹在代码里按固定算法生成的合成/教学数据仍留在 `plot.py`
  里（无外部数据许可问题）；`data/` 目录只作文档与追溯，不被 `plot.py` 读取。

## 新增一条示例

1. 新建 `docs/cases/<new-case>/`，放 `plot.py`、`meta.toml`、`expected.svg`（可选 `data/`）。
   使用内置数据集时必须走 `ggio.datasets.load_dataset("name" | "https://…")`：
   内置小数据集随运行时 tar / 大数据集走同源 `datasets/`，浏览器编辑器不读磁盘，
   也没有 `_fixtures`；不要逐值抄内置数据集或其子集（防回归测试会拦）。
2. 跑 `pixi run numbers:assign`：给新案例取稳定编号（SIL-1452，见「稳定编号」一节）；
   不要手写 `no`。
3. 跑 `pixi run build:data`：会把源码转成编辑器版本、算出 IR、生成缩略图，并校验
   英文标题不含中文；任何一条失败都会列出文件名和原因。
4. 不需要改计数：条数、family、标签都从 `docs/cases/` 和 `gallery.json` 推导（SIL-1172）。
   只有案例总数跌破 `case_source.BASELINE_CASES` 时构建才会失败（防止误删/漏读）。
5. 跑 `pixi run check`；涉及新标签或新字形时确认 `pixi run build:fonts` 通过（缺字会失败）。
6. 一个新字形没进 CJK 子集时页面会出现豆腐块——子集由全部案例文本与 UI 文案生成，
   所以重跑 `build:fonts` 即可，不需要手工改字体文件。

`pixi run examples:build` 是给批次并行用的轻量任务：只把 `docs/cases/*/` 转成
`dist/examples/{ir,thumb}`，不写共享的 `gallery.json`。批次收口后仍由 `build:data`
出正式索引。

## 稳定编号（SIL-1452）

每条案例的 `meta.toml` 里有一个 `no` 字段，是它在图库里的**稳定编号**：卡片右上角、
详情页头部的 `#NNN`、以及 `?case=<编号>` 深链引用的都是它。编号解决的是「同一张图
在文档/讨论里被反复引用」的问题——编号一旦发出就跟着这张图走，不随增删重排。

编号台账是 `docs/case_numbers.toml`，**进仓库、走代码评审**，不在构建或运行时临时
分配。三条规则：

- **只增不减**：新案例的编号从 `max_assigned` 往后发，永不回收、永不重排已有编号。
- **删除留占位**：删掉一个案例后跑 `pixi run numbers:sync`，它的编号进台账的
  `[retired]` 段占位（记录案例名与删除日期），**不复用**，后续编号继续往后发。
- **机器校验**：`pixi run numbers:check` 校验编号唯一、不重复占号、台账与
  `meta.toml` 双向一致、退役编号不被占用；`build:data` 与 `pixi run check` 都会先跑
  这套校验，编号不合法直接拒绝出图。

日常命令（都幂等，重复跑不改动已合法的编号）：

| 命令 | 作用 |
| --- | --- |
| `pixi run numbers:assign` | 给缺 `no` 的案例发号（存量案例首次编号、新增案例取号） |
| `pixi run numbers:sync` | 把已删除案例的编号归档进 `[retired]` 占位 |
| `pixi run numbers:check` | 只校验不改动；CI / `pixi run check` 的编号门禁 |

新增案例时**不要手写 `no`**：建好目录后跑 `pixi run numbers:assign` 取号；删除案例
后跑 `pixi run numbers:sync` 留占位。手填编号若与台账冲突（复用退役号、占用他号），
`numbers:assign` / `numbers:check` 会拒绝并列出冲突。

## 卡片与详情展示什么

- 卡片：右上角的稳定编号（`meta.toml` 的 `no`，补零 3 位，SIL-1452）、缩略图
  （`loading="lazy"`，宽高取自案例自身 px 尺寸）、中英标题、描述、最多几个标签 pill。
- 详情：头部的 `#NNN` 编号、现场渲染的图表（不是缩略图）、可导出的 SVG / PNG、中英
  说明与「解读」、数据集与几何对象、参考来源、完整代码，以及「编辑 / 运行」入口。
- 深链：`?case=<case-id>` 与 `?case=<稳定编号>` 都能直接打开详情（编号打开后深链
  会被改写为 case id）。
- 搜索匹配 case id、稳定编号、family、标签（含标签中文名）、中英标题、中英描述、
  中英解读和几何对象名；多个关键词按「全部命中」处理。
