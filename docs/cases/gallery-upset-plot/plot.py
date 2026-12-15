"""UpSet 图：4 个类型集合的交集频次（R Graph Gallery「Upset plot」复刻）。

源：https://r-graph-gallery.com/upset-plot.html

原页是 UpSetR 的 Banana genome 6 集合示例（`fromExpression()` + `upset()`），
教学点是「交集表达式 → UpSet 矩阵：上方柱状是频次、下方点阵是集合归属、
左侧是集合大小」。复刻沿用同一种输入形状，数据换成内核证据的 4 集合确定性
数据（UpSetR 的 ``movies`` 风格类型集合 Action / Comedy / Drama / Romance，
13 个非空交集），与内核 examples/sil1209/layout_venn.py 的 plot_106() 同一条。

口径：

- 交集频次逐值内联（``UP_SET_4``：掩码 → 计数；掩码 bit0=Action、bit1=Comedy、
  bit2=Drama、bit3=Romance，LSB 在前），``_sets_from_regions()`` 按「每个交集
  组合有多少元素」铺出元素 id，布局计数与输入逐位可核对（全文见
  data/regions.csv，标志列同为 LSB 在前）；
- 布局用内核 ``ggcore.layout.venn.upset_layout``：上半是交集柱（柱高 = 频次，
  严格相等），下半是集合 / 交集点阵（实点 = 该交集的元素，连接线 = 集合归属），
  左侧是集合名与大小；
- 画图只走现有 ``geom_rect`` / ``geom_segment`` / ``geom_point`` / ``geom_text``，
  不新增 geom、不改 IR / 渲染器；
- T3 降级口径（SIL-1248 report §4.1）：UpSetR 自己的柱位 / 主题不逐像素对拍，
  几何 / 计数断言 + 人工视觉签收。
"""

import numpy as np

from ggcore.layout import column_table
from ggcore.layout.venn import upset_layout
from ggcore.plot import (
    aes,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: 4.4 × 3.6 英寸，与内核复刻同幅。
SIZE = [4.4, 3.6]

#: 4 个类型集合（UpSetR 的 ``movies`` 风格）。
SETS = ("Action", "Comedy", "Drama", "Romance")

#: 交集频次（掩码 → 计数）；掩码 bit0=Action、bit1=Comedy、bit2=Drama、
#: bit3=Romance（LSB 在前）。与内核 examples/sil1209/layout_venn.py 的
#: UP_SET_4 逐值一致（全文见 data/regions.csv）。
UP_SET_4 = {
    0b0001: 120,
    0b0010: 90,
    0b0100: 60,
    0b1000: 40,
    0b0011: 55,
    0b0101: 35,
    0b0110: 30,
    0b0111: 25,
    0b1001: 12,
    0b1010: 8,
    0b1011: 6,
    0b1100: 5,
    0b1111: 18,
}


def _sets_from_regions(names, regions):
    """``{掩码: 计数}`` → ``{集合名: 元素 id}``（同一元素出现在掩码里的每个集合）。"""
    members = {name: [] for name in names}
    for mask, count in regions.items():
        for index in range(int(count)):
            item = f"g{mask}-{index}"
            for bit, name in enumerate(names):
                if mask >> bit & 1:
                    members[name].append(item)
    return members


def build():
    members = _sets_from_regions(SETS, UP_SET_4)
    result = upset_layout(members)
    # 单面板 UpSet：上半是交集柱（柱高 = 频次），下半是集合 / 交集点阵。
    bars = result.table
    matrix = result.layer("matrix")
    segments = result.layer("segments")
    count = float(bars.column("count").values.max())
    sets = int(result.meta["sets"])
    row_gap = count * 0.42 / max(sets - 1, 1)
    offset = -count * 0.42 - count * 0.10
    filled = matrix.column("filled").values
    columns = matrix.names
    dot_table = column_table({name: matrix.column(name).values[filled] for name in columns})
    dot_y = dot_table.column("y").values * row_gap + offset
    dots = column_table(
        {
            "x": dot_table.column("x").values,
            "y": dot_y,
            "set": dot_table.column("set").values,
        }
    )
    seg = column_table(
        {
            "x": segments.column("x").values,
            "y": segments.column("y").values * row_gap + offset,
            "xend": segments.column("xend").values,
            "yend": segments.column("yend").values * row_gap + offset,
        }
    )
    # 集合名与大小写在点阵左侧（x 固定，y 跟随行距）。
    names_table = result.layer("set_sizes")
    name_y = names_table.column("y").values * row_gap + offset
    names_draw = column_table(
        {"x": np.full(name_y.size, -0.95), "y": name_y, "label": names_table.column("label").values}
    )
    size_draw = column_table(
        {
            "x": np.full(name_y.size, -1.45),
            "y": name_y,
            "label": [str(int(value)) for value in names_table.column("count").values],
        }
    )
    n_cols = int(result.meta["columns"])
    plot = (
        ggplot()
        + geom_rect(
            data=bars,
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            fill="#4C78A8",
            colour="#2F4B66",
            linewidth=0.3,
            inherit_aes=False,
        )
        + geom_segment(
            data=seg,
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour="#555555",
            linewidth=0.8,
            inherit_aes=False,
        )
        + geom_point(
            data=dots,
            mapping=aes(x="x", y="y"),
            size=2.6,
            colour="#111111",
            inherit_aes=False,
        )
        + geom_text(
            data=result.layer("labels"),
            mapping=aes(x="x", y="y", label="label"),
            size=2.4,
            vjust=-0.4,
            inherit_aes=False,
        )
        + geom_text(
            data=names_draw,
            mapping=aes(x="x", y="y", label="label"),
            size=2.7,
            hjust=1.0,
            inherit_aes=False,
        )
        + geom_text(
            data=size_draw,
            mapping=aes(x="x", y="y", label="label"),
            size=2.4,
            colour="#666666",
            hjust=1.0,
            inherit_aes=False,
        )
        + scale_x_continuous(limits=(-1.9, n_cols - 0.2))
        + scale_y_continuous(limits=(offset - row_gap * 0.9, count * 1.12))
        + theme_void()
        + theme(**{"legend.position": "none"})
        + labs(title="Upset plot · 4 sets")
    )
    return {"plot": plot, "size": SIZE}