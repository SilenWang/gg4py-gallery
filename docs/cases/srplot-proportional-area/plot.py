"""比例圆面积图：SRplot「proportional square/circle area chart」复刻。

源：https://www.bioinformatics.com.cn/plot_basic_proportional_circle_squre_area_chart_021_en

原页是「比例方块/圆面积图」教学页：每个类别一个圆，圆的**面积**正比于该
类别的数值（不是半径），直观比较占比。本例按内核已验证示例
`examples/sil1209/geom_1221.py` 的 `plot_122` 复刻（SIL-1221 B2-GEOM；SIL-1248
seq 122 证据：geom_1221.py 实跑 render+check 通过）：`geom_circle` 画 5 个圆，
半径按面积的平方根缩放（`r = 0.45 · sqrt(value / max)`，保证圆面积 ∝ 数值），
`coord_fixed()` 保持正圆，圆内白字标数值，白色细描边分隔；数据逐值内联，
浏览器不跑 RNG、不读磁盘。方块版同页示例见 `docs/cases/srplot-x4-proportional-squares`。

T3 降级（SIL-1221 / SIL-1248 report §4.1）：ggforce 不在 refs-ext 参考清单里，
不与 R 包逐点数值对拍；以内核几何夹具（圆面积比 = 数值比）+ 双渲染器门槛 +
人工视觉签收为准。
"""

from math import sqrt

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_circle,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸（与内核复刻同幅）；IR Scene.size = 288 × 216 pt。
SIZE = [4.0, 3.0]

#: 5 个类别与其数值（逐值内联）。
CATEGORIES = ["A", "B", "C", "D", "E"]
VALUES = [10.0, 22.0, 35.0, 48.0, 60.0]

#: 配色（内核 geom_1221.py PALETTE 的前 5 色，同源）。
COLOURS = {
    "A": "#4C78A8",
    "B": "#F58518",
    "C": "#54A24B",
    "D": "#E45756",
    "E": "#72B7B2",
}

#: 最大圆半径（数据单位）；半径按 sqrt(value/max) 缩放，圆面积 ∝ 数值。
MAX_RADIUS = 0.45


def _area_radius(value: float, *, largest: float) -> float:
    """半径按面积的平方根缩放（圆面积 ∝ r²）。"""
    return MAX_RADIUS * sqrt(value / largest)


def _circle_rows() -> dict[str, list]:
    largest = max(VALUES)
    rows: dict[str, list] = {"x": [], "y": [], "r": [], "category": [], "label": []}
    for index, (category, value) in enumerate(zip(CATEGORIES, VALUES, strict=True)):
        rows["x"].append(float(index + 1))
        rows["y"].append(1.0)
        rows["r"].append(_area_radius(value, largest=largest))
        rows["category"].append(category)
        rows["label"].append(f"{value:.0f}")
    return rows


def build():
    data = to_column_table(_circle_rows())
    p = (
        ggplot(data, aes(x="x", y="y", r="r", fill="category", label="label"))
        + geom_circle(colour="white", linewidth=0.6)
        + geom_text(size=2.8, show_legend=False)
        + coord_fixed()
        + scale_x_continuous(limits=(0.4, 5.6), expand=(0, 0))
        + scale_y_continuous(limits=(0.3, 1.7), expand=(0, 0))
        + scale_fill_manual(values=COLOURS, name=None)
        + labs(title="Proportional circle area", x=None, y=None)
        + theme_void()
    )
    return {"plot": p, "size": SIZE}