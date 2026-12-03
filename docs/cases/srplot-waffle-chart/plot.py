"""图形示例：半圆华夫图（SRplot 089 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_circle_waffle_plot_089_en
原图：4 个类别按百分比占满 100 个格子，卷成带中心空洞的半圆。

口径：100 个格子 = 角度 × 半径的矩形（`geom_rect` 拼 10 圈 × 10 段），
`coord_radial(theta = "x", start = 0, end = π)` 卷成半圆；不引第三方拼贴包。
"""

import math

from ggcore.plot import (
    aes,
    coord_radial,
    geom_rect,
    ggplot,
    labs,
    scale_fill_manual,
    theme_void,
)
from ggio.frame import to_column_table

SIZE = [6.4, 4.4]

#: 4 行 × 2 列：类别 + 百分比（相加 = 100）。
CATEGORIES = ["Stable", "Moderate", "At risk", "Lost"]
PERCENT = [46, 28, 18, 8]
#: 按类别名绑定颜色（离散 fill 轴按字母序，列表按行序绑定会错配）。
FILLS = {
    "Stable": "#4A90D9",
    "Moderate": "#59A14F",
    "At risk": "#F5B041",
    "Lost": "#C0504D",
}
#: 每圈 10 格，共 10 圈 = 100 格。
SECTORS = 10
RINGS = 10
#: 半圆的角度范围（弧度）与中心空洞占比。
ARC = math.pi
INNER = 0.22


def build():
    cells: list[str] = []
    for name, share in zip(CATEGORIES, PERCENT, strict=True):
        cells.extend([name] * share)
    rows = {"a0": [], "a1": [], "r0": [], "r1": [], "group": []}
    for index, name in enumerate(cells):
        ring, sector = divmod(index, SECTORS)
        rows["a0"].append(sector * ARC / SECTORS)
        rows["a1"].append((sector + 1) * ARC / SECTORS)
        rows["r0"].append(ring / RINGS)
        rows["r1"].append((ring + 1) / RINGS)
        rows["group"].append(name)
    p = (
        ggplot(
            to_column_table(rows),
            aes(xmin="a0", xmax="a1", ymin="r0", ymax="r1", fill="group"),
        )
        + geom_rect(colour="white", linewidth=0.5)
        + scale_fill_manual(values=FILLS, name=None)
        + coord_radial(theta="x", start=0.0, end=ARC, inner_radius=INNER, expand=False)
        + labs(title="Trial retention", subtitle="each cell = 1% of enrolled patients")
        + theme_void()
    )
    return {"plot": p, "size": SIZE}
