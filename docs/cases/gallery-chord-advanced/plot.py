"""和弦图：6 国移民矩阵、只画严格高于 60% 分位的 14 条流量（R Graph Gallery「Advanced chord diagram with R and circlize」复刻）。

源：https://r-graph-gallery.com/122-a-circular-plot-with-the-circlize-package.html

原页 R（circlize，示例出自 stackoverflow 的 Jazzuro）用经典 6 国移民矩阵画
`chordDiagram()`，并做了高度定制：入向半区留白 + 整圈白线 + 逐扇区刻度。
gallery 复刻改编内核 `examples/sil1209/layout_chord.py::plot_27`
（B3-CHORD 环状/弦图布局，SIL-1222；SIL-1248 判定 render+check 通过）：

- 移民矩阵与 R 原文逐值一致（行 = 出发国、列 = 到达国，单位 1e4）；
- 原页是 `subset(df2, m > quantile(m, 0.6))`（严格大于）；内核 API 的 `reduce`
  语义是「≥ reduce」，所以把阈值抬到分位值的下一个浮点数（`np.nextafter`），
  保留 14 条流量而不是 15 条；
- 白色底板 = 逐扇区 `circular_rect` 留白（入向半区 0.0–col_sum 留白 +
  0.30–0.32 的整圈白线），压在按国家着色的扇区之上，还原原页的环状刻度带；
- 刻度走 `circular_axis()`：0–70 步长 5 的主刻度 + 次刻度，按各扇区 xlim
  过滤（内核复刻给覆盖最大扇区的 0–75 序列）；
- ribbon / 扇区 / 标签全部走现有 `geom_polygon` / `geom_text` / `geom_segment`，
  布局在 `ggcore.layout.chord`，不新增 geom、不改 IR / 渲染器。

T3 降级口径：ribbon 的贝塞尔形状与 circlize 不逐点数值对拍（几何断言 + 双渲染器
门槛 + 人工视觉签收，SIL-1248 report §4.1）；原页的交互高亮不在静态站实现。
"""

import numpy as np
from ggcore.layout import assemble_table, chord_layout, circular_axis, circular_rect
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: 6 个出发 / 到达国（方阵，行 = 出发、列 = 到达）。
COUNTRIES = ("Australia", "India", "China", "Japan", "Thailand", "Malaysia")

#: R 原文（行 122）的移民矩阵，单位 1e4（与内核复刻逐值一致）。
MIGRATION = (
    np.array(
        [
            [1, 35000, 10000, 7000, 70000, 60000],
            [150000, 1, 7000, 8000, 30000, 90000],
            [90000, 10000, 1, 175000, 22000, 110000],
            [180000, 12000, 40000, 1, 120000, 14000],
            [15000, 25000, 5000, 11000, 1, 30000],
            [10000, 8000, 4000, 18000, 40000, 1],
        ],
        dtype=np.float64,
    )
    / 1e4
)

#: 行 122 的扇区 / 连线颜色（R 里的 r/g/b 列）。
COUNTRY_COLOURS = {
    "Australia": "#FF3333",
    "India": "#FF9933",
    "China": "#FFFF33",
    "Japan": "#99FF33",
    "Thailand": "#33FF33",
    "Malaysia": "#33FF99",
}

#: 4.8 × 4.8 英寸，与内核复刻同幅。
SIZE = [4.8, 4.8]


def _values(table, name):
    return np.asarray(table.column(name).values)


def _stack(tables):
    """纵向拼若干 ``ColumnTable``（列名一致）。"""
    valid = [table for table in tables if table is not None and table.nrows]
    names = valid[0].names
    columns = {
        name: np.concatenate([np.asarray(table.column(name).values) for table in valid])
        for name in names
    }
    return assemble_table(columns)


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
    # 原页是严格大于 60% 分位；`reduce` 是「≥」，阈值抬到下一个浮点数保留 14 条。
    quantile = float(np.quantile(MIGRATION, 0.6))
    threshold = float(np.nextafter(quantile, np.inf))
    layout = chord_layout(
        MIGRATION,
        names=COUNTRIES,
        start_degree=90.0,
        gap_degree=4.0,
        track_height=0.1,
        reduce=threshold,
        link_order="value",
        label_pad=0.09,
    )
    totals = MIGRATION.sum(axis=1) + MIGRATION.sum(axis=0)
    col_sums = MIGRATION.sum(axis=0)
    # R 片段的「入向半区留白 + 整圈白线」：底板仍是按国家着色的扇区。
    blanks = []
    for index, name in enumerate(COUNTRIES):
        blanks.append(circular_rect(layout, name, 0.0, float(col_sums[index]), 0.0, 0.30))
        blanks.append(circular_rect(layout, name, 0.0, float(totals[index]), 0.30, 0.32))
    blank_table = _stack(blanks)
    axis = circular_axis(
        layout,
        # 覆盖最大扇区（Australia 62.7）的刻度序列，circular_axis() 按各扇区 xlim 过滤。
        major=np.arange(0.0, 75.0, 5.0),
        minor=1,
        length=0.02,
        minor_length=0.01,
        label_pad=0.012,
    )
    # ribbon（半透明，颜色按扇区标签）+ 扇区环（深灰描边）。
    plot = (
        ggplot(layout.table, aes(x="x", y="y", group="group", fill="label"))
        + geom_polygon(alpha=200 / 255)
    )
    plot = plot + geom_polygon(
        data=layout.layer("sectors"),
        mapping=aes(x="x", y="y", group="group", fill="label"),
        colour="#333333",
        linewidth=0.35,
        inherit_aes=False,
    )
    # 白色底板：入向半区留白 + 整圈白线，压在扇区之上。
    plot = plot + geom_polygon(
        data=blank_table,
        mapping=aes(x="x", y="y", group="group"),
        fill="white",
        colour="white",
        inherit_aes=False,
    )
    # 刻度线：主刻度粗、次刻度细。
    ticks = axis["ticks"]
    major = _values(ticks, "major")
    for is_major in (1.0, 0.0):
        mask = major == is_major
        if not np.any(mask):
            continue
        subset = assemble_table({name: _values(ticks, name)[mask] for name in ticks.names})
        plot = plot + geom_segment(
            data=subset,
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            linewidth=0.32 if is_major else 0.18,
            colour="#555555",
            inherit_aes=False,
        )
    # 刻度标签 + 国家标签。
    if axis["labels"].nrows:
        for layer in _text_layers(axis["labels"], size=1.7, colour="#555555"):
            plot = plot + layer
    for layer in _text_layers(layout.layer("labels"), size=2.9):
        plot = plot + layer
    plot = (
        plot
        + scale_fill_manual(values=COUNTRY_COLOURS)
        + scale_x_continuous(limits=(-1.0, 1.0))
        + scale_y_continuous(limits=(-1.0, 1.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": list(SIZE)}