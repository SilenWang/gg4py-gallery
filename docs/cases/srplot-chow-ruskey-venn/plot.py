"""图形示例：Chow-Ruskey Venn 图（4 集合矩形划分）（SRplot「ChowRuskey venn diagram」复刻）。

源：SRplot「multi type venn diagram」页面的 ChowRuskey venn diagram 段落
https://www.bioinformatics.com.cn/plot_basic_multi_type_venn_diagram_103_en
（页面无源码，按示例数据与内核证据复刻）。

原页教学点是「集合超过 3 个时圆形 Venn 画不下全部交集，改用矩形划分
（ChowRuskey 式）展示每个交集」。复刻沿用同一种输入形状，数据用内核证据
脚本的 4 集合确定性数据：DESeq / RPKM / FQ / TC，15 个非空交集（空交集
不占面积、画不出）；区域计数逐值内联进本文件（掩码 bit0=DESeq … bit3=TC，
LSB 在前，全文见 data/regions.csv）。布局用内核
``ggcore.layout.venn.chow_ruskey_layout``：从整块正方形开始按集合顺序逐位
递归二分（切分轴先竖后横交替），每个非空交集恰好一个矩形、面积严格正比
计数（固定顺序、无随机数）；画图只走现有 ``geom_polygon`` / ``geom_text``，
区域标签为 ``A&B`` 形式、计数写在区域中心、图例在右侧列出区域名。

SIL-1248 seq 147，内核证据 examples/sil1209/layout_venn.py 的 plot_147()。
"""

import numpy as np

from ggcore.layout.venn import chow_ruskey_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import element_text, rel, theme

#: 4.4 × 3.6 英寸，与内核证据脚本同幅。
SIZE = [4.4, 3.6]

#: 4 个集合（输入顺序即位序：bit0=DESeq … bit3=TC）。
CHOW_NAMES = ("DESeq", "RPKM", "FQ", "TC")

#: 4 集合的区域计数（掩码 → 计数；SRplot ChowRuskey 示例数据，与内核证据脚本
#: layout_venn.py 的 CHOW_4 同一份）。0 计数的区域（含空交集 0b0000）不占面积。
CHOW_4 = {
    0b0001: 500,
    0b0010: 188,
    0b0100: 31,
    0b1000: 189,
    0b0011: 146,
    0b0101: 18,
    0b1001: 31,
    0b0110: 1,
    0b1010: 2,
    0b1100: 2,
    0b0111: 0,
    0b1011: 2,
    0b1101: 0,
    0b1110: 0,
    0b1111: 304,
}

#: 区域配色（与内核 examples/sil1209/layout_venn.py 的 PALETTE 一致）。
PALETTE = (
    "#4C78A8",
    "#F58518",
    "#54A24B",
    "#E45756",
    "#72B7B2",
    "#B279A2",
    "#FF9DA6",
    "#9D755D",
)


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


def _bounds(result):
    """布局主表的坐标范围（矩形顶点）。"""
    x = result.table.column("x").values
    y = result.table.column("y").values
    return {
        "xmin": float(np.min(x)),
        "xmax": float(np.max(x)),
        "ymin": float(np.min(y)),
        "ymax": float(np.max(y)),
    }


def build():
    sets = _sets_from_regions(CHOW_NAMES, CHOW_4)
    result = chow_ruskey_layout(sets)

    # 每个区域一个矩形：填色按区域编号，中心写计数，图例列区域名。
    regions = result.layer("rectangles")
    labels = result.layer("labels")
    fills = {
        label: PALETTE[index % len(PALETTE)]
        for index, label in enumerate(regions.column("label").values.tolist())
    }
    bounds = _bounds(result)

    plot = (
        ggplot(result.table, aes(x="x", y="y", group="group", fill="label"))
        + geom_polygon(colour="#333333", linewidth=0.6, alpha=0.85)
        + geom_text(
            data=labels,
            mapping=aes(x="x", y="y", label="label"),
            size=2.2,
            colour="#111111",
            inherit_aes=False,
        )
        + scale_fill_manual(values=fills, name="region")
        + scale_x_continuous(limits=(bounds["xmin"], bounds["xmax"]))
        + scale_y_continuous(limits=(bounds["ymin"], bounds["ymax"]))
        + coord_fixed()
        + theme_void()
        + theme(
            **{
                "legend.position": "right",
                "legend.text": element_text(size=5.5),
                "legend.title": element_text(size=6.0),
                "legend.key.size": rel(0.55),
            }
        )
        + labs(title="ChowRuskey venn · 4 sets")
    )
    return {"plot": plot, "size": SIZE}