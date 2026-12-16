"""和弦图：四种环状图类型（R Graph Gallery「Available circular chart types with circlize」复刻）。

源：https://r-graph-gallery.com/226-plot-types-for-circular-plot.html

原页 R（circlize）用 `sample(letters[1:8], 1000)` + `rnorm` / `runif` 画
Circular scatterplot / Circular line chart / Vertical ablines / Circular
histogram 四联图。gallery 复刻沿用「一张数据、2×2 四种类型」的版式，数据换成
内核 `examples/sil1209/layout_chord.py` 的 `plot_31` 同一条确定性合成数据
（`default_rng(1231)`，800 点、8 扇区）：

- 散点 / 折线 / 竖线 / 直方图四格各画一次 `circular_layout()` +
  `circular_points()` / `circular_rect()` / `circular_axis()`；
- 折线按扇区 `theta` 排序后 `geom_path`，竖线用 `geom_segment`，直方图用
  `geom_polygon`（`circular_rect` 的弧形箱）；
- 组合走 `{"gtable": …}` 契约：`wrap_plots` 的 `Patchwork` 不是 ggplot 对象，
  出图前折成 gtable（与 `gallery-network-layouts` 同一条路径）；
- T3 降级口径：circlize 的轨道 / 刻度 / 配色不逐点数值对拍，只做布局断言 +
  站点渲染器基线 + 人工视觉签收（SIL-1248 report §4.1）。

布局在 `ggcore.layout.chord`，画图只走现有 geom，不新增 geom、不改 IR / 渲染器。
"""

import numpy as np
from ggcore.layout import (
    assemble_table,
    circular_axis,
    circular_layout,
    circular_points,
    circular_rect,
)
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
    wrap_plots,
)
from ggcore.theme import element_text, theme

#: 8 个扇区（R 的 `letters[1:8]`）。
SECTORS = tuple("abcdefgh")

#: 四种图类型（与内核复刻的标题一致）。
CHART_TYPES = (
    "Circular scatterplot",
    "Circular line chart",
    "Vertical ablines",
    "Circular histogram",
)

#: 7.2 × 6.4 英寸，与内核复刻同幅。
SIZE = [7.2, 6.4]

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


def _stack(tables):
    """纵向拼若干 ``ColumnTable``（列名一致）。"""
    valid = [table for table in tables if table is not None and table.nrows]
    names = valid[0].names
    columns = {
        name: np.concatenate([np.asarray(table.column(name).values) for table in valid])
        for name in names
    }
    return assemble_table(columns)


def _values(table, name):
    return np.asarray(table.column(name).values)


def _with_column(table, name, values):
    columns = {column: np.asarray(table.column(column).values) for column in table.names}
    columns[name] = np.asarray(values)
    return assemble_table(columns)


def _tracks(seed, n=800):
    """8 个扇区的确定性散点数据（与原页 `data.frame` 同形状）。"""
    rng = np.random.default_rng(seed)
    factors = np.repeat(np.array(list("abcdefgh")), n // 8)
    x = rng.normal(size=factors.size)
    y = rng.random(factors.size)
    sectors = {name: x[factors == name] for name in "abcdefgh"}
    heights = {name: y[factors == name] for name in "abcdefgh"}
    return sectors, heights


def _points(layout, x, y):
    """每扇区的 ``(x, y)`` → 画布坐标表（带 ``sector`` / ``group`` 列）。"""
    tables = []
    for name, values in x.items():
        table = circular_points(layout, name, values, y=y[name])
        count = table.nrows
        table = _with_column(table, "sector", np.full(count, name, dtype=object).astype(str))
        table = _with_column(table, "group", np.full(count, name, dtype=object).astype(str))
        tables.append(table)
    return _stack(tables)


def _segments(layout, x, y0, y1):
    """``type="h"`` 的竖线：每个 x 从 y0 到 y1。"""
    tables = []
    for name, values in x.items():
        base = circular_points(layout, name, values, y=y0[name])
        top = circular_points(layout, name, values, y=y1[name])
        table = assemble_table(
            {
                "x": _values(base, "x"),
                "y": _values(base, "y"),
                "xend": _values(top, "x"),
                "yend": _values(top, "y"),
                "sector": np.full(base.nrows, name, dtype=object).astype(str),
                "group": np.full(base.nrows, name, dtype=object).astype(str),
            }
        )
        tables.append(table)
    return _stack(tables)


def _histogram_counts(x, bins=8):
    """每扇区一份直方图：``({name: counts}, {name: edges}, 最大计数)``。"""
    counts = {}
    edges = {}
    for name, values in x.items():
        bucket, edge = np.histogram(values, bins=bins)
        counts[name] = bucket.astype(np.float64)
        edges[name] = edge
    return counts, edges, int(max(bucket.max() for bucket in counts.values()))


def _histogram_rects(layout, counts, edges):
    tables = []
    for name, bucket in counts.items():
        table = circular_rect(
            layout,
            name,
            edges[name][:-1],
            edges[name][1:],
            np.zeros(bucket.size),
            bucket,
        )
        table = _with_column(table, "sector", np.full(table.nrows, name, dtype=object).astype(str))
        tables.append(table)
    return _stack(tables)


def _text_layers(table, size, colour="#222222"):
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


def _axis_layers(axis, size=1.7, colour="#555555"):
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


def _base_circular(layout, axis=None):
    """白底灰边的环 + 可选刻度（circlize 默认轨道样式）。"""
    plot = ggplot(layout.table, aes(x="x", y="y", group="group")) + geom_polygon(
        fill="#FFFFFF", colour="#999999", linewidth=0.3
    )
    if axis is not None:
        for layer in _axis_layers(axis):
            plot = plot + layer
    return (
        plot
        + scale_x_continuous(limits=(-1.0, 1.0))
        + scale_y_continuous(limits=(-1.0, 1.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )


def _chart_type_panel(kind, sectors, heights):
    if kind == "histogram":
        counts, edges, tallest = _histogram_counts(sectors, bins=8)
        layout = circular_layout(
            sectors, tracks=(0.4,), gap_degree=1.0, ylim=(0.0, float(max(tallest, 1)))
        )
        rects = _histogram_rects(layout, counts, edges)
        axis = circular_axis(layout, major=3, minor=1, length=0.025)
        return (
            _base_circular(layout, axis=axis)
            + geom_polygon(
                data=rects,
                mapping=aes(x="x", y="y", group="group"),
                fill="#69B3A2",
                colour="#3D6B60",
                linewidth=0.2,
                inherit_aes=False,
            )
        )
    layout = circular_layout(sectors, tracks=(0.4,), gap_degree=1.0)
    axis = circular_axis(layout, major=3, minor=1, length=0.025)
    points = _points(layout, sectors, heights)
    base = _base_circular(layout, axis=axis)
    if kind == "scatter":
        return base + geom_point(
            data=points, mapping=aes(x="x", y="y"), colour="#69B3A2", size=0.5, inherit_aes=False
        )
    if kind == "line":
        ordered = []
        for name in SECTORS:
            table = assemble_table(
                {
                    column: _values(points, column)[_values(points, "sector") == name]
                    for column in points.names
                }
            )
            order = np.argsort(_values(table, "theta"))
            table = assemble_table({column: _values(table, column)[order] for column in table.names})
            ordered.append(table)
        return base + geom_path(
            data=_stack(ordered),
            mapping=aes(x="x", y="y", group="group"),
            colour="#E45756",
            linewidth=0.7,
            inherit_aes=False,
        )
    segments = _segments(
        layout,
        sectors,
        {name: np.zeros(sectors[name].size) for name in SECTORS},
        heights,
    )
    return base + geom_segment(
        data=segments,
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        colour="#F58518",
        linewidth=0.45,
        inherit_aes=False,
    )


def build(metrics=None):
    sectors, heights = _tracks(1231, n=800)
    panels = []
    for kind, title in zip(("scatter", "line", "abline", "histogram"), CHART_TYPES, strict=True):
        panel = _chart_type_panel(kind, sectors, heights)
        panels.append(panel + labs(title=title) + theme(**{"plot.title": element_text(size=7.5)}))
    figure = wrap_plots(*panels, ncol=2)
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }