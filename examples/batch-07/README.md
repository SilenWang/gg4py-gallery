批次 7/8（SIL-1097）：SRplot 第 61–70 例，10 个示例。

## 目录约定

```
examples/batch-07/<case-id>/
├── plot.py       # 自包含：import ggcore.plot、内联 demo 数据、build() 返回 {plot, size}
├── meta.toml     # family / title / source / data / notes（+ features / ci）
└── expected.svg  # 根节点 width/height 为 pt；build:data 用它出缩略图
```

数据内联在 `plot.py` 里：编辑器在浏览器（Pyodide）里跑，没有磁盘可读，
这与 `docs/technical-plan.md` §8「编辑器源码自包含」同口径；原始 demo 数据的
来源与形状写在每个 `meta.toml` 的 `source` / `data` 里。

`expected.svg` 是**站点渲染器快照**（`window.gg4py.renderMarkup` 出 SVG 后把根节点
宽高写成 pt）：SRplot 不公开源码，没有 svglite 参考图可对拍。它只作 `build:data`
的缩略图来源，不参与像素对拍（`parity` 的 532/28 抽样是内核 case 的名单）。

本批只新增 `examples/batch-07/` 下的文件，**不改** `src/`、`web/`、
`pixi.toml` 与任何共享索引。

## 自检

```bash
pixi run sync:gg4py                              # 首次
pixi run python examples/batch-07/check.py       # 10/10 例 → IR
pixi run ruff check examples/batch-07            # 本批代码风格（lint-py 不覆盖 examples/）
```

## 接进图库（留给 leader）

`src/build/build_data.py` 目前只枚举内核 `docs/cases`，并硬校验 532 条。
本批 10 例已经是 `plot.py + meta.toml + expected.svg` 三件套，并已按
`build_data` 的逐例逻辑（`case_source.editor_source` / `needs_for` / `geoms_for` /
`rewrite_thumb_size`）校验通过；把本目录并进 `docs/cases` 的枚举与
`EXPECTED_CASES` 的计数属于共享索引改动，按 SIL-1097 验收标准第 4 条不在本
PR 内，由 leader 统一收尾。
