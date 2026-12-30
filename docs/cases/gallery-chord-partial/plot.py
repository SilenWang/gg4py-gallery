"""环状图局部：4 个扇区里只画扇区 a 的弧、竖线与内侧刻度（R Graph Gallery「Draw part of the circular chart only」复刻）。

源：https://r-graph-gallery.com/230-draw-part-of-the-circular-plot-only.html

原页 R（circlize）：

    factors <- letters[1:4]
    x1 <- runif(100)
    y1 <- runif(100)
    circos.par("track.height" = 0.7, "canvas.xlim" = c(0, 1),
               "canvas.ylim" = c(0, 1), "gap.degree" = 0, "clock.wise" = FALSE)
    circos.initialize(factors = factors, xlim = c(0, 1))
    circos.trackPlotRegion(factors = factors, ylim = c(0, 1), bg.border = NA)
    circos.updatePlotRegion(sector.index = "a", bg.border = "grey", bg.lwd = 0.2)
    circos.lines(x1, y1, pch = 16, cex = 0.5, type = "h", col = "#69b3a2", lwd = 3)
    circos.axis(h = "bottom", labels.cex = 0.4, direction = "inside")

教学点是「只露出环状图的一部分」：``canvas.xlim / canvas.ylim`` 把视口裁到第一
象限，于是 4 个扇区里只有从 0° 逆时针排在 0–90° 的扇区 a 可见。复刻与内核
``examples/sil1209/layout_chord.py`` 的 ``plot_35()`` 同一条：

- 4 个等宽扇区 a–d（``xlim = (0, 1)`` 固定每个扇区的数据范围，对应原页
  ``circos.initialize(..., xlim = c(0, 1))``），扇区 a 的 ``x1`` / ``y1`` 用
  ``default_rng(1235)`` 的两组独立 100 个均匀随机值（R 原文两次 ``runif(100)``
  无跨语言等价，换成固定种子的 numpy 抽样，确定性可复现）；
- 布局走 ``ggcore.layout.circular_layout``：半径 1.0（占画布 1 个数据单位，
  与原图外圈半径 / 画布宽 = 86.2% 一致）、起始 90° 顺时针到 0°（原图扇区 a 占第一
  象限，x = 0 在 90° / 顶部、x = 1 在 0° / 右侧，与图上的刻度 0→1 方向一致）、
  无缝（``gap_degree = 0``）、单条 ``0.7 × RADIUS`` 高的轨道（内半径 0.3、外半径
  1.0，与原图轨道高 0.7 一致）；
- 「只露出一个扇区」用坐标范围裁到第一象限实现（x / y 标度 ``(-0.10, 1.06)``，
  ``expand = (0, 0)``，给圆内原点留出与原图相近的左边 / 下边留白），
  环表只保留扇区 a 的弧多边形——等价于 R 的 ``canvas.xlim / canvas.ylim`` 视口裁剪；
- 扇区 a 的竖线（原页 ``type = "h"`` 的径向线）：``circular_points`` 把
  ``(x, y)`` 映到轨道内 / 外缘，y 按 circlize 默认 ``cell.padding = 0.02``
  压到 ``[0.02, 0.98]``，``geom_segment`` 连线，颜色 ``#69B3A2`` 与原页
  ``col = "#69b3a2"`` 一致；
- 刻度走 ``ggcore.layout.circular_axis``（``direction = "inside"``、只给扇区 a、
  ``major = 10`` / ``minor = 1``、主 / 细刻度长 0.0125 / 0.0062、标签内移 0.0022），
  对应原页 ``circos.axis(h = "bottom", labels.cex = 0.4, direction = "inside")``
  的 0, 0.1, …, 1 刻度；刻度线与刻度标签都画在原页同一侧（轨道内侧）。

T3 降级口径：原页的局部视口是 circlize 的画布裁剪，这里以坐标 limits 裁剪实现，
不与 circlize 逐点数值对拍（几何断言 + 人工视觉签收，SIL-1248 report §4.1）；
原页 ``circos.lines`` 的 ``lwd = 3`` 是设备像素口径，这里按原图实测 6px / 1344
收成 ``linewidth = 0.57``（ggplot2 毫米口径）；轨道 y 数据按 circlize 默认
``cell.padding = 0.02`` 映射，径向线两端与原图一样不贴边。布局在 ``ggcore.layout.chord``，画图只走现有
``geom_polygon`` / ``geom_segment`` / ``geom_text``，不新增 geom、不改 IR / 渲染器。
"""

import numpy as np
from ggcore.layout import assemble_table, circular_axis, circular_layout, circular_points
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: 4.2 × 4.2 英寸，与内核复刻同幅。
SIZE = [4.2, 4.2]

#: 4 个扇区（R 的 `letters[1:4]`）。
SECTORS = tuple("abcd")

#: 环的半径（数据坐标）。原图 canvas.xlim/ylim = (0, 1)，半径 1 正好占满画布；
#: 这里用 limits = (-0.10, 1.06) 给圆内原点留出与原图相近的左边 / 下边留白。
RADIUS = 1.0


def _values(table, name: str) -> np.ndarray:
    return np.asarray(table.column(name).values)


#: circlize 默认 ``cell.padding``（y 数据单位）：轨道有效数据区为 [0.02, 0.98]。
CELL_PAD = 0.02


def _segments(layout, x: dict, y0: dict, y1: dict, track: int = 0):
    """``type = "h"`` 的径向线：每个 x 从 y0 连到 y1（画布坐标的线段表）。"""
    tables = []
    for name, values in x.items():
        # 数据 y 经 cell.padding 压到 [0.02, 0.98]，与原图径向线两端留白一致。
        start = CELL_PAD + (1.0 - 2.0 * CELL_PAD) * y0[name]
        end = CELL_PAD + (1.0 - 2.0 * CELL_PAD) * y1[name]
        base = circular_points(layout, name, values, y=start, track=track)
        top = circular_points(layout, name, values, y=end, track=track)
        tables.append(
            assemble_table(
                {
                    "x": _values(base, "x"),
                    "y": _values(base, "y"),
                    "xend": _values(top, "x"),
                    "yend": _values(top, "y"),
                    "sector": np.full(base.nrows, name, dtype=object).astype(str),
                    "group": np.full(base.nrows, name, dtype=object).astype(str),
                }
            )
        )
    names = tables[0].names
    columns = {
        column: np.concatenate([np.asarray(table.column(column).values) for table in tables])
        for column in names
    }
    return assemble_table(columns)


def _text_layers(table, *, size: float, colour: str = "#222222") -> list:
    """刻度标签按 ``hjust`` 拆成两组 ``geom_text``（角度走 ``aes(angle=...)``）。"""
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


def _axis_layers(axis: dict, *, size: float = 1.0, colour: str = "#000000") -> list:
    """``circular_axis`` 的刻度线（主 / 次两档线宽）与刻度标签。"""
    ticks = axis["ticks"]
    major = _values(ticks, "major")
    layers = []
    for is_major in (1.0, 0.0):
        mask = major == is_major
        if not np.any(mask):
            continue
        subset = assemble_table({name: _values(ticks, name)[mask] for name in ticks.names})
        layers.append(
            geom_segment(
                data=subset,
                mapping=aes(x="x", y="y", xend="xend", yend="yend"),
                linewidth=0.34 if is_major else 0.30,
                colour=colour,
                inherit_aes=False,
            )
        )
    if axis["labels"].nrows:
        layers.extend(_text_layers(axis["labels"], size=size, colour=colour))
    return layers


def build():
    # 原页两次独立的 runif(100)：x1 决定竖线所在角度、y1 决定线长；
    # 用固定种子的两组均匀抽样做确定性替代。
    rng = np.random.default_rng(1235)
    x1 = rng.random(100)
    y1 = rng.random(100)
    sectors = {name: x1 for name in SECTORS}
    # 环状布局：等宽 4 扇区（xlim 0–1）、起始 90° 顺时针、无缝、轨道高 0.7 × 半径。
    layout = circular_layout(
        sectors,
        start_degree=90.0,
        gap_degree=0.0,
        direction="clockwise",
        tracks=(0.7 * RADIUS,),
        xlim={name: (0.0, 1.0) for name in SECTORS},
        radius=RADIUS,
    )
    # 扇区 a 的径向竖线：从轨道内缘（y = 0）连到数据值。
    segments = _segments(
        layout,
        {"a": x1},
        {"a": np.zeros_like(x1)},
        {"a": y1},
    )
    # 内侧刻度：只给扇区 a（对应原页 circos.axis(direction = "inside")）。
    # 原页 labels.cex = 0.4，主刻度 0–1 每 0.1 一档（0, 0.1, …, 1），细刻度 1 条。
    axis = circular_axis(
        layout,
        major=10,
        minor=1,
        length=0.0125,
        minor_length=0.0062,
        label_pad=0.0022,
        direction="inside",
        only=("a",),
    )
    # R 里用 canvas.xlim / canvas.ylim 做视口裁剪；这里只画扇区 a 的弧与刻度，
    # 坐标范围裁到第一象限（扇区 a 从 90° 顺时针到 0°，正好占 0–90°），
    # 等价于 R 的「只露出一个扇区」。
    ring = layout.table
    mask = _values(ring, "label") == "a"
    ring_a = assemble_table({name: _values(ring, name)[mask] for name in ring.names})
    figure = (
        ggplot(ring_a, aes(x="x", y="y", group="group"))
        + geom_polygon(fill="#FFFFFF", colour="#BEBEBE", linewidth=0.2)
        + scale_x_continuous(limits=(-0.10, 1.06), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(-0.10, 1.06), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 原页 circos.axis 的基线弧：沿轨道内缘的黑线（原图实测约 3px / 1344）。
    arc_x = np.linspace(0.0, 1.0, 181)
    arc_pts = circular_points(layout, "a", arc_x, y=np.zeros_like(arc_x), track=0)
    arc_xs = _values(arc_pts, "x")
    arc_ys = _values(arc_pts, "y")
    baseline = assemble_table(
        {
            "x": arc_xs[:-1],
            "y": arc_ys[:-1],
            "xend": arc_xs[1:],
            "yend": arc_ys[1:],
        }
    )
    for layer in _axis_layers(axis):
        figure = figure + layer
    figure = figure + geom_segment(
        data=baseline,
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        colour="#000000",
        linewidth=0.34,
        inherit_aes=False,
    )
    # 径向竖线：原页 col = "#69b3a2"。
    figure = figure + geom_segment(
        data=segments,
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        colour="#69B3A2",
        linewidth=0.57,
        lineend="round",
        inherit_aes=False,
    )
    return {"plot": figure, "size": SIZE}