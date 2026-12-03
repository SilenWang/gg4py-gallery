批次 7/8（SIL-1097）：SRplot 第 61–70 例，10 个示例。

## 目录约定

```
examples/batch-07/<case-id>/
├── plot.py     # 自包含：import ggcore.plot、内联 demo 数据、build() 返回 {plot, size}
└── meta.toml   # family / title / source / data / notes（+ features / ci）
```

数据内联在 `plot.py` 里：编辑器在浏览器（Pyodide）里跑，没有磁盘可读，
这与 `docs/technical-plan.md` §8「编辑器源码自包含」同口径；原始 demo 数据的
来源与形状写在每个 `meta.toml` 的 `source` / `data` 里。

本批只新增 `examples/batch-07/` 下的文件，**不改** `src/`、`web/`、
`pixi.toml` 与任何共享索引。

## 自检

```bash
pixi run sync:gg4py                              # 首次
pixi run python examples/batch-07/check.py       # 10/10 例 → IR
```

## 接进图库（留给 leader）

`src/build/build_data.py` 目前只枚举内核 `docs/cases`，并硬校验 532 条。
把本目录接进 `gallery.json`（以及 `EXPECTED_CASES` 的计数）属于共享索引改动，
按 SIL-1097 验收标准第 4 条不在本 PR 内，由 leader 统一收尾。
