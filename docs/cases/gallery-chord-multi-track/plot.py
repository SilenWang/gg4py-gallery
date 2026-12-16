"""和弦图：三条轨道的环状图（R Graph Gallery「Circular chart with several tracks」复刻）。

源：https://r-graph-gallery.com/227-add-several-tracks.html

原页 R（circlize）用 `sample(letters[1:8], 1000)` + `rnorm` / `runif` 在同一张
环状图上叠三条轨道：首轨小散点 + 刻度、第二轨大散点、第三轨竖线。gallery 复刻
沿用「三条轨道、只首轨带刻度」的版式，数据换成内核
`examples/sil1209/layout_chord.py` 的 `plot_32` 同一条确定性合成数据
（`default_rng(1232)`，800 点、8 扇区）：

- `circular_layout(tracks=(0.14, 0.14, 0.4), track_gap=0.02)` 生成三条轨道；
- 首轨 / 第二轨用 `circular_points()` 取坐标后 `geom_point`（大小与透明度不同）；
- 第三轨用 `circular_points()` 的内外缘算竖线端点，`geom_segment` 画 `type="h"`；
- 刻度只画在首轨（`circular_axis(track=0)`），与原页「只首轨有刻度」一致；
- T3 降级口径：circlize 的轨道颜色 / 刻度密度不逐点数值对拍，只做布局断言 +
  站点渲染器基线 + 人工视觉签收（SIL-1248 report §4.1）。

布局在 `ggcore.layout.chord`，画图只走现有 geom，不新增 geom、不改 IR / 渲染器。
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

#: 4.6 × 4.6 英寸，与内核复刻同幅。
SIZE = [4.6, 4.6]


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


def _points(layout, x, y, track=0):
    """每扇区的 ``(x, y)`` → 画布坐标表（带 ``sector`` / ``group`` 列）。"""
    tables = []
    for name, values in x.items():
        table = circular_points(layout, name, values, y=y[name], track=track)
        count = table.nrows
        table = _with_column(table, "sector", np.full(count, name, dtype=object).astype(str))
        table = _with_column(table, "group", np.full(count, name, dtype=object).astype(str))
        tables.append(table)
    return _stack(tables)


def _segments(layout, x, y0, y1, track=0):
    """``type="h"`` 的竖线：每个 x 从 y0 到 y1。"""
    tables = []
    for name, values in x.items():
        base = circular_points(layout, name, values, y=y0[name], track=track)
        top = circular_points(layout, name, values, y=y1[name], track=track)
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


def build():
    sectors, heights = _tracks(1232, n=800)
    layout = circular_layout(sectors, tracks=(0.14, 0.14, 0.4), track_gap=0.02, gap_degree=1.0)
    first = _points(layout, sectors, heights, track=0)
    second = _points(layout, sectors, heights, track=1)
    segments = _segments(
        layout,
        sectors,
        {name: np.zeros(sectors[name].size) for name in SECTORS},
        heights,
        track=2,
    )
    axis = circular_axis(layout, track=0, major=3, minor=1, length=0.02)
    plot = ggplot(layout.table, aes(x="x", y="y", group="group")) + geom_polygon(
        fill="#FFFFFF", colour="#999999", linewidth=0.3
    )
    for layer in _axis_layers(axis):
        plot = plot + layer
    plot = plot + geom_point(
        data=first,
        mapping=aes(x="x", y="y"),
        colour="#1A80B8",
        size=0.45,
        alpha=0.5,
        inherit_aes=False,
    )
    plot = plot + geom_point(
        data=second,
        mapping=aes(x="x", y="y"),
        colour="#E58CCB",
        size=0.7,
        alpha=0.5,
        inherit_aes=False,
    )
    plot = plot + geom_segment(
        data=segments,
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        colour="#E58C1A",
        linewidth=0.4,
        alpha=0.6,
        inherit_aes=False,
    )
    plot = (
        plot
        + scale_x_continuous(limits=(-1.0, 1.0))
        + scale_y_continuous(limits=(-1.0, 1.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": SIZE}