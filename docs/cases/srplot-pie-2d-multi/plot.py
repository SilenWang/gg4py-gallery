"""多种类型 2D 饼图：SRplot「multi types of 2D pie」复刻。

源：https://www.bioinformatics.com.cn/plot_multi_types_2d_pie_by_tastypie_128_en

原页是 tastypie 风格的教学页：同一份构成数据可以画成整饼 / 甜甜圈 / 半饼等
多种 2D 饼形态。本例按内核已验证示例 `examples/sil1209/geom_1221.py` 的
`plot_156` 复刻（SIL-1221 B2-GEOM；SIL-1248 seq 156 证据：geom_1221.py 实跑
render+check 通过）：三张饼并排——整饼（inner_radius = 0）、甜甜圈
（inner_radius = 0.2）、半饼（sweep = π），每张饼 4 个扇区
（North / South / East / West，权重逐值内联）；`geom_pie(start = 0, direction = -1)`
顺时针起笔，白色细描边分隔扇区；半饼下方补一条 `geom_segment` 基线，三张饼
下方各一个 `geom_text` 形态标签（full / donut / half）；`coord_fixed()` 保证
饼是正圆；三张饼共享一份 4 键图例（`scale_fill_manual(name = None)`）。
数据逐值内联，浏览器不跑 RNG、不读磁盘。

T3 降级（SIL-1221 / SIL-1248 report §4.1）：tastypie 不在 refs-ext 参考清单
里，不与 R 包逐点数值对拍；以内核几何夹具（3 饼 × 4 扇区 = 12 个 polygon、
图例合并为 4 个键）+ 双渲染器门槛 + 人工视觉签收为准。
"""

import math

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_pie,
    geom_segment,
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

#: 4 个扇区（图例键序）与权重；逐值内联。
PIE_CATEGORIES = ["North", "South", "East", "West"]
PIE_WEIGHTS = [4.0, 3.0, 2.0, 1.0]

#: 扇区配色（内核 geom_1221.py PALETTE 的前 4 色，同源）。
PIE_COLOURS = {
    "North": "#4C78A8",
    "South": "#F58518",
    "East": "#54A24B",
    "West": "#E45756",
}

#: 三种饼形态：(x 中心, inner_radius, sweep 总张角)。
#: 整饼（full）/ 甜甜圈（donut）/ 半饼（half，张角 π）。
PIE_SHAPES = [
    (1.0, 0.0, 2.0 * math.pi),
    (2.0, 0.2, 2.0 * math.pi),
    (3.0, 0.0, math.pi),
]

#: 形态标签（geom_text，放在每张饼下方）。
SHAPE_LABELS = ["full", "donut", "half"]


def _pie_types_rows() -> dict[str, list]:
    rows: dict[str, list] = {
        "x": [],
        "y": [],
        "value": [],
        "category": [],
        "radius": [],
        "inner_radius": [],
        "sweep": [],
    }
    for x, inner, sweep in PIE_SHAPES:
        for category, weight in zip(PIE_CATEGORIES, PIE_WEIGHTS, strict=True):
            rows["x"].append(x)
            rows["y"].append(1.0)
            rows["value"].append(weight)
            rows["category"].append(category)
            rows["radius"].append(0.42)
            rows["inner_radius"].append(inner)
            rows["sweep"].append(sweep)
    return rows


def build():
    data = to_column_table(_pie_types_rows())
    p = (
        ggplot(
            data,
            aes(
                x="x",
                y="y",
                value="value",
                fill="category",
                radius="radius",
                inner_radius="inner_radius",
                sweep="sweep",
            ),
        )
        + geom_pie(start=0.0, direction=-1, colour="white", linewidth=0.3)
        # 半饼的平边基线（只画在第三张饼下方）。
        + geom_segment(
            data=to_column_table({"xmin": [2.58], "xmax": [3.42], "y": [1.0]}),
            mapping=aes(x="xmin", y="y", xend="xmax", yend="y"),
            colour="#4D4D4D",
            linewidth=0.4,
            inherit_aes=False,
        )
        + geom_text(
            data=to_column_table(
                {
                    "x": [1.0, 2.0, 3.0],
                    "y": [0.35, 0.35, 0.35],
                    "label": SHAPE_LABELS,
                }
            ),
            mapping=aes(x="x", y="y", label="label"),
            size=3.0,
            show_legend=False,
            inherit_aes=False,
        )
        + coord_fixed()
        + scale_x_continuous(limits=(0.4, 3.6), expand=(0, 0))
        + scale_y_continuous(limits=(0.2, 1.8), expand=(0, 0))
        + scale_fill_manual(values=PIE_COLOURS, name=None)
        + labs(title="Multi types of 2D pie", x=None, y=None)
        + theme_void()
    )
    return {"plot": p, "size": SIZE}