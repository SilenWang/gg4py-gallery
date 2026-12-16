"""图形示例：比例 Venn 图（3 集合）（SRplot 复刻）。

源：SRplot「二 / 三集合比例 Venn 图」
https://www.bioinformatics.com.cn/plot_basic_proportional_2_or_3_venn_diagram_028_en
（页面无源码，按 demo 数据与表单参数复刻）。

口径：3 个集合 DESeq / RPKM / FQ；区域计数取自 SIL-1215 的核验夹具（一组
可实现的圆排布，面积误差 ≤ 1%），内联进本文件（全文见 data/regions.csv）。
布局用内核 `ggcore.layout.venn.venn_layout`（比例圆）；交集区域半透明叠色
（alpha 0.45），区域计数与集合名用文字标注，图例不画。
"""

import math

import numpy as np

from ggcore.layout import column_table
from ggcore.layout.venn import venn_layout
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
from ggcore.theme import theme

SIZE = [4.4, 3.6]

PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#E45756"]

#: 3 集合比例 Venn 的区域计数（掩码 → 计数；SIL-1215 核验夹具，面积误差 ≤ 1%）。
VENN_3 = {0b001: 722, 0b010: 722, 0b011: 140, 0b100: 572, 0b101: 290, 0b110: 290, 0b111: 263}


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
    sets = _sets_from_regions(("DESeq", "RPKM", "FQ"), VENN_3)
    result = venn_layout(sets)
    table = result.table
    shapes = result.layer("shapes")

    x = table.column("x").values
    y = table.column("y").values
    xmin, xmax = float(np.min(x)), float(np.max(x))
    ymin, ymax = float(np.min(y)), float(np.max(y))
    pad_x = (xmax - xmin) * 0.08
    pad_y = (ymax - ymin) * 0.08

    names = shapes.column("label").values.tolist()
    fills = {label: PALETTE[index % len(PALETTE)] for index, label in enumerate(names)}
    # 集合名放在每个圆的外侧（沿「圆心 → 外」的方向再外推一点）。
    name_x: list[float] = []
    name_y: list[float] = []
    name_labels: list[str] = []
    for index, name in enumerate(names):
        if name == "core":
            continue
        cx = float(shapes.column("x").values[index])
        cy = float(shapes.column("y").values[index])
        a = float(shapes.column("a").values[index])
        b = float(shapes.column("b").values[index])
        norm = math.hypot(cx, cy)
        angle = math.atan2(cy, cx) if norm > 1e-9 else -math.pi / 2
        name_x.append(cx + (a + b) * 0.55 * math.cos(angle))
        name_y.append(cy + (a + b) * 0.55 * math.sin(angle))
        name_labels.append(name)
    names_table = column_table(
        {"x": np.array(name_x), "y": np.array(name_y), "label": name_labels}
    )

    plot = (
        ggplot(table, aes(x="x", y="y", group="group", fill="label"))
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
        + labs(title="Venn diagram · 3 sets")
    )
    return {"plot": plot, "size": SIZE}