"""花瓣图：8 个样本与核心共有元素的花瓣图（SRplot「flower plot」复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_flower_plot_039_en

原页教学点是「以核心样本为中心，用花瓣展示多个样本的交集：每片花瓣是一个
样本，中心圆是共有核心，面积与计数成正比」。复刻沿用内核证据脚本 plot_129()
的同一份确定性数据：8 个样本（S1–S8，大小 1300 → 410）共享 58 个核心元素，
与内核 examples/sil1209/layout_venn.py 的 plot_129() 同一条。

口径：

- 数据内联：``FLOWER_SIZES`` 是各样本的总元素数，``FLOWER_CORE`` 是共有核心；
  ``flower_sets()`` 铺出「核心 + 各样本自有元素」，布局计数与输入逐位可核对；
- 布局用内核 ``ggcore.layout.venn.flower_layout``：花瓣（椭圆）绕中心圆环布，
  面积 ∝ 计数、相邻花瓣不重叠（内核断言 ≤0.5%），8 片会触发环放大
  （``ring_scale`` > 1），花瓣与中心圆之间用细线段连接（stems 层）；
- 集合名放在每片花瓣沿「圆心 → 外」方向的外侧，区域计数写在区域中心；
  画图只走现有 ``geom_polygon`` / ``geom_segment`` / ``geom_text``，
  不新增 geom、不改 IR / 渲染器；
- T3 降级口径（SIL-1248 report §4.1）：SRplot 页面无源码、plotrix 的花瓣角度 /
  配色不逐点对齐，只做几何 / 计数断言 + 站点渲染器基线 + 人工视觉签收。

SIL-1248 seq 129，内核证据 examples/sil1209/layout_venn.py 的 plot_129()
（render+check 通过，5 例）。
"""

import math

import numpy as np

from ggcore.layout import column_table
from ggcore.layout.venn import flower_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: 4.4 × 3.6 英寸，与内核证据脚本同幅。
SIZE = [4.4, 3.6]

#: 8 个样本（SRplot flower plot 的示例口径）与各自的总元素数。
FLOWER_LABELS = ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8")
FLOWER_SIZES = (1300, 1180, 940, 880, 760, 640, 520, 410)
#: 所有样本共有的核心元素数。
FLOWER_CORE = 58

#: 花瓣配色（与内核 examples/sil1209/layout_venn.py 的 PALETTE 一致）。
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


def flower_sets():
    """每个样本自有元素 + 所有样本共有的 core（与内核 flower_sets() 同一条）。"""
    core = [f"core-{index}" for index in range(FLOWER_CORE)]
    members = {}
    for name, size in zip(FLOWER_LABELS, FLOWER_SIZES, strict=True):
        members[name] = list(core) + [f"{name}-{index}" for index in range(size - FLOWER_CORE)]
    return members


def build():
    result = flower_layout(flower_sets())

    # 圆 / 椭圆轮廓（半透明叠色）+ 区域计数 + 样本名。
    shapes = result.layer("shapes")
    names = shapes.column("label").values.tolist()
    a = shapes.column("a").values
    b = shapes.column("b").values
    # 坐标范围取主表（离散化后的多边形顶点）——shapes 层只有圆心 / 半轴，
    # 椭圆顶点会伸出圆心之外，用圆心算 limits 会把花瓣裁掉（与内核 _bounds 同口径）。
    table_x = result.table.column("x").values
    table_y = result.table.column("y").values
    xmin, xmax = float(np.min(table_x)), float(np.max(table_x))
    ymin, ymax = float(np.min(table_y)), float(np.max(table_y))
    pad_x = (xmax - xmin) * 0.08
    pad_y = (ymax - ymin) * 0.08
    fills = {
        label: PALETTE[index % len(PALETTE)] for index, label in enumerate(names)
    }

    # 集合名放在每片花瓣的外侧（沿「圆心 → 外」的方向再外推一点）；core 不写名。
    cx_all = shapes.column("x").values
    cy_all = shapes.column("y").values
    name_x = []
    name_y = []
    name_labels = []
    for index, name in enumerate(names):
        if name == "core":
            continue
        cx, cy = float(cx_all[index]), float(cy_all[index])
        norm = math.hypot(cx, cy)
        angle = math.atan2(cy, cx) if norm > 1e-9 else -math.pi / 2
        name_x.append(cx + (float(a[index]) + float(b[index])) * 0.55 * math.cos(angle))
        name_y.append(cy + (float(a[index]) + float(b[index])) * 0.55 * math.sin(angle))
        name_labels.append(name)
    names_table = column_table(
        {
            "x": np.array(name_x, dtype=np.float64),
            "y": np.array(name_y, dtype=np.float64),
            "label": name_labels,
        }
    )

    plot = (
        ggplot(result.table, aes(x="x", y="y", group="group", fill="label"))
        + geom_polygon(alpha=0.45, colour="#333333", linewidth=0.6)
        + geom_text(
            data=result.layer("labels"),
            mapping=aes(x="x", y="y", label="label"),
            size=2.8,
            inherit_aes=False,
        )
        + geom_text(
            data=names_table,
            mapping=aes(x="x", y="y", label="label"),
            size=3.2,
            fontface="bold",
            inherit_aes=False,
        )
        + scale_fill_manual(values=fills)
        + scale_x_continuous(limits=(xmin - pad_x, xmax + pad_x))
        + scale_y_continuous(limits=(ymin - pad_y, ymax + pad_y))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
        + labs(title="Flower plot · 8 samples")
    )
    # 花瓣图只放大环半径，花瓣与中心圆之间会留缝；用细线把两者连起来。
    stems = result.layers.get("stems")
    if stems is not None:
        plot = plot + geom_segment(
            data=stems,
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour="#8A8A8A",
            linewidth=0.7,
            inherit_aes=False,
        )
    return {"plot": plot, "size": SIZE}