"""和弦图：20 起点 × 5 终点邻接矩阵的半透明流量带（R Graph Gallery「Advanced chord diagram with R and circlize」复刻）。

源：https://r-graph-gallery.com/123-circular-plot-circlize-package-2.html

原页 R（circlize）：

    numbers <- sample(c(1:1000), 100, replace = T)
    data <- matrix(numbers, ncol = 5)
    rownames(data) <- paste0("orig-", seq(1, 20))
    colnames(data) <- paste0("dest-", seq(1, 5))
    chordDiagram(data, transparency = 0.5)

复刻口径（改编内核 `examples/sil1209/layout_chord.py::plot_28`，B3-CHORD
环状/弦图布局，SIL-1222；SIL-1248 判定 render+check 通过）：

- 邻接矩阵 20 起点（orig-1..20）× 5 终点（dest-1..5）；原页的
  `sample(c(1:1000), 100)` 无跨语言等价，扇区流量改用 `default_rng(1228)` 的
  `integers(1, 1001, 100)` 固定种子抽样（与内核证据逐值一致，确定性可复现）；
- 原页 `transparency = 0.5` 对应 ribbon 的 `alpha = 0.5`；扇区按标签着色，
  9 色调色板循环分配给 25 个扇区（与内核 `_base_chord` 同口径）；
- 扇区 1° 缝、轨道高 0.12、标签外推 0.04、起始角 90°，全部取内核复刻值；
  原页用 circlize 默认的 `big.gap = 10` / `small.gap = 1`，本布局层只有均匀
  缝，版式差异记录在内核 `docs/notes/layout.md` §15.3；
- ribbon / 扇区 / 标签全部走现有 `geom_polygon` / `geom_text`，布局在
  `ggcore.layout.chord.chord_layout`，不新增 geom、不改 IR / 渲染器。

T3 降级口径：ribbon 的贝塞尔形状与 circlize 不逐点数值对拍（几何断言 +
双渲染器门槛 + 人工视觉签收，SIL-1248 report §4.1）；扇区起止角与流量角宽
已有 T2 实测（对 circlize 0.4.18 偏差 0.000°，门槛 0.05°）。原页的另一半
（edge list → `table()` → 10×10 弦图）不在本例范围。
"""

import numpy as np
from ggcore.layout import assemble_table, chord_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_text,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: 20 个起点（行）与 5 个终点（列），与原页 `paste0("orig-", ...)` 同命名。
ORIGINS = tuple(f"orig-{index}" for index in range(1, 21))
DESTS = tuple(f"dest-{index}" for index in range(1, 6))

#: 20×5 邻接矩阵：原页 `sample(c(1:1000), 100)` 的固定种子替代（内核证据同款）。
ADJACENCY = np.random.default_rng(1228).integers(1, 1001, 100).astype(np.float64).reshape(20, 5)

#: 扇区调色板（与内核 layout_chord.py 的 PALETTE 一致，9 色循环）。
PALETTE = (
    "#4C78A8",
    "#F58518",
    "#54A24B",
    "#E45756",
    "#72B7B2",
    "#B279A2",
    "#FF9DA6",
    "#9D755D",
    "#8C6D31",
)

#: 4.8 × 4.8 英寸，与内核复刻同幅。
SIZE = [4.8, 4.8]


def _values(table, name):
    return np.asarray(table.column(name).values)


def _text_layers(table, *, size, colour="#222222"):
    """按 ``hjust`` 拆成两组 ``geom_text``（角度走 ``aes(angle=...)``）。"""
    hjust = _values(table, "hjust")
    layers = []
    for value in (0.0, 1.0):
        mask = hjust == value
        if not np.any(mask):
            continue
        subset = assemble_table({name: _values(table, name)[mask] for name in table.names})
        layers.append(
            geom_text(
                data=subset,
                mapping=aes(x="x", y="y", label="label", angle="angle"),
                size=size,
                colour=colour,
                hjust=value,
                inherit_aes=False,
            )
        )
    return layers


def build():
    layout = chord_layout(
        ADJACENCY,
        names=(ORIGINS, DESTS),
        start_degree=90.0,
        gap_degree=1.0,
        track_height=0.12,
        label_pad=0.04,
    )
    # 25 个扇区按出现顺序循环取 9 色调色板（与内核 _base_chord 同口径）。
    names = list(dict.fromkeys(_values(layout.layer("sectors"), "label").tolist()))
    palette = {name: PALETTE[index % len(PALETTE)] for index, name in enumerate(names)}
    # ribbon（半透明 0.5，颜色按扇区标签）+ 扇区环（深灰描边）。
    plot = (
        ggplot(layout.table, aes(x="x", y="y", group="group", fill="label"))
        + geom_polygon(alpha=0.5)
    )
    plot = plot + geom_polygon(
        data=layout.layer("sectors"),
        mapping=aes(x="x", y="y", group="group", fill="label"),
        colour="#333333",
        linewidth=0.35,
        inherit_aes=False,
    )
    # 扇区标签：最外圈外沿切线排布，左右两侧 hjust 分组。
    for layer in _text_layers(layout.layer("labels"), size=1.9):
        plot = plot + layer
    plot = (
        plot
        + scale_fill_manual(values=palette)
        + scale_x_continuous(limits=(-1.0, 1.0))
        + scale_y_continuous(limits=(-1.0, 1.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": list(SIZE)}