"""环状散点图：8 扇区圆环 + 外置刻度（R Graph Gallery「Introduction to the circlize package」复刻）。

源：https://r-graph-gallery.com/224-basic-circular-plot.html

原页 R（circlize）三步建环状图：

    data = data.frame(
        factor = sample(letters[1:8], 1000, replace = TRUE),
        x = rnorm(1000),
        y = runif(1000)
    )
    circos.initialize(factors = data$factor, x = data$x)
    circos.trackPlotRegion(factors = data$factor, y = data$y,
                           panel.fun = function(x, y) { circos.axis() })
    circos.trackPoints(data$factor, data$x, data$y, col = "blue", pch = 16, cex = 0.5)

复刻口径（改编内核 `examples/sil1209/layout_chord.py::plot_29`，B3-CHORD
环状/弦图布局，SIL-1222；SIL-1248 判定 render+check 通过）：

- 8 个扇区 a–h：原页 `sample(letters[1:8], 1000)` 的随机扇区归属无跨语言
  等价，改用 `default_rng(1229)` 的确定性数据——每扇区 125 个点，x 取正态
  抽样、y 取均匀抽样（与内核 `_tracks(1229)` 逐值一致）；扇区弧长 ∝ 各自
  x 抽样范围，扇区间 1° 缝；
- 轨道高 0.4（circlize 默认轨道），白底灰边（`fill = "#FFFFFF"` /
  `colour = "#999999"`，即 circlize track 的默认样式）；
- `circos.axis()` 对应 `circular_axis(major = 3, minor = 1)`：外置主刻度 3
  等分 + 每档 1 个次刻度，刻度标签 1.7 pt；
- 散点 colour `#4C78A8` 对应原页的 `col = "blue"`，size 0.45 对应 `cex = 0.5`；
- 全部走现有 `geom_polygon` / `geom_point` / `geom_segment` / `geom_text`，
  布局在 `ggcore.layout.chord`，不新增 geom、不改 IR / 渲染器。

T3 降级口径：无 circlize 逐值对拍（T2 只覆盖行 27/28/34/36 的弦图）；扇区角
由公式算出（构造性精确），轨道 / 点位置按几何断言 + 人工视觉签收
（SIL-1248 report §4.1）。
"""

import numpy as np
from ggcore.layout import assemble_table, circular_axis, circular_layout, circular_points
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: 8 个扇区（R 的 `letters[1:8]`）。
SECTORS = tuple("abcdefgh")

#: 4.4 × 4.4 英寸，与内核复刻同幅。
SIZE = [4.4, 4.4]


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


def _tracks(seed=1229, n=1000):
    """8 个扇区的确定性散点数据（原页 ``sample + rnorm + runif`` 的替代）。"""
    rng = np.random.default_rng(seed)
    factors = np.repeat(np.array(list(SECTORS)), n // 8)
    x = rng.normal(size=factors.size)
    y = rng.random(factors.size)
    sectors = {name: x[factors == name] for name in SECTORS}
    heights = {name: y[factors == name] for name in SECTORS}
    return sectors, heights


def _points(layout, sectors, heights):
    """每扇区的 ``(x, y)`` → 画布坐标表（y 按 ylim 归一化到轨道内）。"""
    tables = []
    for name, values in sectors.items():
        tables.append(circular_points(layout, name, values, y=heights[name], track=0))
    return _stack(tables)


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


def _axis_layers(axis, *, size=1.7, colour="#555555"):
    """刻度线（主粗次细）+ 刻度标签。"""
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
    sectors, heights = _tracks()
    # 环状布局：单条 0.4 高的轨道，扇区间 1° 缝。
    layout = circular_layout(sectors, tracks=(0.4,), gap_degree=1.0)
    points = _points(layout, sectors, heights)
    axis = circular_axis(layout, major=3, minor=1, length=0.025, minor_length=0.012)
    # 底图：白底灰边的扇区环（circlize track 的默认样式）。
    plot = ggplot(layout.table, aes(x="x", y="y", group="group")) + geom_polygon(
        fill="#FFFFFF", colour="#999999", linewidth=0.3
    )
    for layer in _axis_layers(axis):
        plot = plot + layer
    plot = (
        plot
        + geom_point(
            data=points, mapping=aes(x="x", y="y"), colour="#4C78A8", size=0.45, inherit_aes=False
        )
        + scale_x_continuous(limits=(-1.0, 1.0))
        + scale_y_continuous(limits=(-1.0, 1.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": list(SIZE)}