"""UpSet 集合交集图：超过 6 个数据集的交集频次（SRplot「upset plot for more than 6 data sets」复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_upsetR_plot_009_en

原页教学点是「以线连接的点表示多个集合的交集关系：左下条形是各集合大小，
右下点阵是集合归属，右上柱状是交集频次」。复刻沿用同一种输入形状，数据换成
内核证据脚本 plot_119() 的 7 个癌种集合（BRCA / LUAD / COAD / PRAD / HNSC /
LIHC / KIRC，共享一个小核心），与内核 examples/sil1209/layout_venn.py 的
plot_119() 同一条。

口径：

- 交集频次逐值内联（``UP_SET_7``：掩码 → 计数；掩码 bit0=BRCA、bit1=LUAD、
  bit2=COAD、bit3=PRAD、bit4=HNSC、bit5=LIHC、bit6=KIRC，LSB 在前），
  ``_sets_from_regions()`` 按「每个交集组合有多少元素」铺出元素 id，布局计数
  与输入逐位可核对；
- 布局用内核 ``ggcore.layout.venn.upset_layout``：上半是交集柱（柱高 = 频次，
  严格相等），下半是集合 / 交集点阵（实点 = 该交集的元素，连接线 = 集合归属），
  左侧是集合名与大小；
- 画图只走现有 ``geom_rect`` / ``geom_segment`` / ``geom_point`` / ``geom_text``，
  不新增 geom、不改 IR / 渲染器；
- T3 降级口径（SIL-1248 report §4.1）：UpSetR 自己的柱位 / 主题不逐像素对拍，
  几何 / 计数断言 + 人工视觉签收。

SIL-1248 seq 119，内核证据 examples/sil1209/layout_venn.py 的 plot_119()
（render+check 通过，5 例）。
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

#: 4.4 × 3.6 英寸，与内核证据脚本同幅。
SIZE = [4.4, 3.6]

#: 7 个癌种集合（SRplot「more than 6 data sets」示例的集合数口径）。
SETS = ("BRCA", "LUAD", "COAD", "PRAD", "HNSC", "LIHC", "KIRC")

#: 交集频次（掩码 → 计数）；掩码 bit0=BRCA、bit1=LUAD、bit2=COAD、bit3=PRAD、
#: bit4=HNSC、bit5=LIHC、bit6=KIRC（LSB 在前）。与内核
#: examples/sil1209/layout_venn.py 的 UP_SET_7 逐值一致。
UP_SET_7 = {
    0b0000001: 36,
    0b0000010: 31,
    0b0000100: 27,
    0b0001000: 24,
    0b0010000: 21,
    0b0100000: 18,
    0b1000000: 15,
    0b0000011: 9,
    0b0000110: 8,
    0b0001100: 7,
    0b0011000: 6,
    0b0110000: 5,
    0b1100000: 4,
    0b0001001: 3,
    0b0010001: 2,
    0b0100001: 2,
    0b1111111: 11,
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
    members = _sets_from_regions(SETS, UP_SET_7)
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
        + labs(title="Upset plot · 7 sets")
    )
    return {"plot": plot, "size": SIZE}