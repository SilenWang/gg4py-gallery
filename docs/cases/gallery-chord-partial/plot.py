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

- 4 个等宽扇区 a–d，扇区内 x 用 ``default_rng(1235)`` 的 100 个均匀随机值
  （R 原文 ``runif(100)`` 无跨语言等价，换成固定种子的 numpy 抽样，确定性可复现）；
- 布局走 ``ggcore.layout.circular_layout``：起始 0°、无缝（``gap_degree = 0``）、
  逆时针、单条 0.7 npc 高的轨道，与原页 ``circos.par`` 同参数；
- 「只露出一个扇区」用坐标范围裁到第一象限实现（x / y 标度 ``(0, 1.06)``），
  环表只保留扇区 a 的弧多边形——等价于 R 的 ``canvas.xlim / canvas.ylim`` 视口裁剪；
- 扇区 a 的竖线（原页 ``type = "h"`` 的径向线）：``circular_points`` 把
  ``(x, 0)`` 与 ``(x, x)`` 映到轨道内 / 外缘，``geom_segment`` 连线，
  颜色 ``#69B3A2`` 与原页 ``col = "#69b3a2"`` 一致；
- 刻度走 ``ggcore.layout.circular_axis``（``direction = "inside"``、只给扇区 a、
  ``major = 4`` / ``minor = 1``），对应原页 ``circos.axis(h = "bottom",
  direction = "inside")``；刻度线与刻度标签都画在原页同一侧（轨道内侧）。

T3 降级口径：原页的局部视口是 circlize 的画布裁剪，这里以坐标 limits 裁剪实现，
不与 circlize 逐点数值对拍（几何断言 + 人工视觉签收，SIL-1248 report §4.1）；
原页 ``circos.lines`` 的 ``lwd = 3`` 是设备像素口径，这里收成 ``linewidth = 0.8``
（ggplot2 毫米口径）。布局在 ``ggcore.layout.chord``，画图只走现有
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


def _values(table, name: str) -> np.ndarray:
    return np.asarray(table.column(name).values)


def _segments(layout, x: dict, y0: dict, y1: dict, track: int = 0):
    """``type = "h"`` 的径向线：每个 x 从 y0 连到 y1（画布坐标的线段表）。"""
    tables = []
    for name, values in x.items():
        base = circular_points(layout, name, values, y=y0[name], track=track)
        top = circular_points(layout, name, values, y=y1[name], track=track)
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


def _axis_layers(axis: dict, *, size: float = 1.7, colour: str = "#555555") -> list:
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
                linewidth=0.32 if is_major else 0.18,
                colour=colour,
                inherit_aes=False,
            )
        )
    if axis["labels"].nrows:
        layers.extend(_text_layers(axis["labels"], size=size, colour=colour))
    return layers


def build():
    # 扇区内的 x 数据：固定种子的均匀抽样（原页 runif(100) 的确定性替代）。
    rng = np.random.default_rng(1235)
    sectors = {name: rng.random(100) for name in SECTORS}
    # 环状布局：起始 0°、无缝、逆时针、单条 0.7 npc 轨道（circos.par 同参数）。
    layout = circular_layout(
        sectors,
        start_degree=0.0,
        gap_degree=0.0,
        direction="counterclockwise",
        tracks=(0.7,),
    )
    # 扇区 a 的径向竖线：从轨道内缘（y = 0）连到数据值。
    segments = _segments(
        layout,
        {"a": sectors["a"]},
        {"a": np.zeros(sectors["a"].size)},
        {"a": sectors["a"]},
    )
    # 内侧刻度：只给扇区 a（对应原页 circos.axis(direction = "inside")）。
    axis = circular_axis(layout, major=4, minor=1, length=0.03, direction="inside", only=("a",))
    # R 里用 canvas.xlim / canvas.ylim 做视口裁剪；这里只画扇区 a 的弧与刻度，
    # 坐标范围裁到第一象限（4 个扇区从 0° 逆时针排，扇区 a 正好占 0–90°），
    # 等价于 R 的「只露出一个扇区」。
    ring = layout.table
    mask = _values(ring, "label") == "a"
    ring_a = assemble_table({name: _values(ring, name)[mask] for name in ring.names})
    figure = (
        ggplot(ring_a, aes(x="x", y="y", group="group"))
        + geom_polygon(fill="#FFFFFF", colour="#999999", linewidth=0.3)
        + scale_x_continuous(limits=(0.0, 1.06))
        + scale_y_continuous(limits=(0.0, 1.06))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    for layer in _axis_layers(axis):
        figure = figure + layer
    # 径向竖线：原页 col = "#69b3a2"。
    figure = figure + geom_segment(
        data=segments,
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        colour="#69B3A2",
        linewidth=0.8,
        inherit_aes=False,
    )
    return {"plot": figure, "size": SIZE}