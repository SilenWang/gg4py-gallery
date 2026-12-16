"""和弦图：同一页多张弦图（R Graph Gallery「Display several chord diagrams on same figure」复刻）。

源：https://r-graph-gallery.com/229-several-circular-plots-in-a-figure.html

原页 R（circlize）用 `layout()` 在同一张画布上摆多张弦图。gallery 复刻沿用
「3×3 九宫格、每格一张 8×8 弦图」的版式，数据换成内核
`examples/sil1209/layout_chord.py` 的 `plot_34` 同一条确定性合成数据
（每格 `default_rng(3400 + panel)`，8×8 矩阵、20 条随机流量）：

- 每格独立 `chord_layout()`：8 个扇区、`gap_degree=2`、`track_height=0.06`、
  `link_height=0.9`；
- 流量 ribbon 与扇区环都走 `geom_polygon`，颜色按格偏移取 9 色调色板
  （`scale_fill_identity`）；九宫格里不画扇区标签（与原页一致）；
- 组合走 `{"gtable": …}` 契约：`wrap_plots` 的 `Patchwork` 不是 ggplot 对象，
  出图前折成 gtable（与 `gallery-network-layouts` 同一条路径）；
- T3 降级口径：随机流量矩阵与 circlize 的弦图布局不逐点数值对拍，只做布局断言 +
  站点渲染器基线 + 人工视觉签收（SIL-1248 report §4.1）。

布局在 `ggcore.layout.chord`，画图只走现有 geom，不新增 geom、不改 IR / 渲染器。
"""

import numpy as np
from ggcore.layout import assemble_table, chord_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    ggplot,
    scale_fill_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
    wrap_plots,
)
from ggcore.theme import theme

#: 9 色循环调色板（与内核复刻一致）。
PALETTE = [
    "#4C78A8",
    "#F58518",
    "#54A24B",
    "#E45756",
    "#72B7B2",
    "#B279A2",
    "#FF9DA6",
    "#9D755D",
    "#8C6D31",
]

#: 6.8 × 6.8 英寸，与内核复刻同幅。
SIZE = [6.8, 6.8]


def _values(table, name):
    return np.asarray(table.column(name).values)


def _with_column(table, name, values):
    columns = {column: np.asarray(table.column(column).values) for column in table.names}
    columns[name] = np.asarray(values)
    return assemble_table(columns)


def _mini_chord(panel):
    """每格：8 个扇区、20 条随机流量、每条一个颜色。"""
    rng = np.random.default_rng(3400 + panel)
    matrix = np.zeros((8, 8), dtype=np.float64)
    for _ in range(20):
        source, target = (int(value) for value in rng.integers(0, 8, 2))
        matrix[source, target] += float(rng.integers(1, 10))
    if matrix.sum() == 0:
        matrix[0, 1] = 1.0
    layout = chord_layout(
        matrix, start_degree=90.0, gap_degree=2.0, track_height=0.06, link_height=0.9
    )
    flows = layout.layer("flows").nrows
    colours = [PALETTE[(panel * 7 + index) % len(PALETTE)] for index in range(flows)]
    names = list(_values(layout.layer("sectors"), "label").tolist())
    sector_colours = {
        name: PALETTE[(panel * 3 + index) % len(PALETTE)] for index, name in enumerate(names)
    }
    groups = _values(layout.table, "group").astype(int)
    figure = ggplot(
        _with_column(layout.table, "fill", np.asarray(colours)[groups]),
        aes(x="x", y="y", group="group", fill="fill"),
    ) + geom_polygon(alpha=0.55)
    figure = figure + geom_polygon(
        data=_with_column(
            layout.layer("sectors"),
            "fill",
            [sector_colours[name] for name in _values(layout.layer("sectors"), "label")],
        ),
        mapping=aes(x="x", y="y", group="group", fill="fill"),
        colour="#333333",
        linewidth=0.2,
        inherit_aes=False,
    )
    figure = (
        figure
        + scale_fill_identity()
        + scale_x_continuous(limits=(-1.0, 1.0))
        + scale_y_continuous(limits=(-1.0, 1.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return figure


def build(metrics=None):
    figures = [_mini_chord(panel) for panel in range(9)]
    figure = wrap_plots(*figures, ncol=3)
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }