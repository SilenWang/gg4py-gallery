"""图形示例：分组蜂群图（3 组 × 2 子组的确定性列偏移，R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/374-grouped-beeswarm-with-ggbeeswarm.html
原页用 ggbeeswarm 的 `geom_beeswarm()` 画 iris 的 Sepal.Length 按 Species
分组、按组着色（`scale_color_manual` + `theme_minimal`）。

口径（SIL-1248 seq 16，内核证据 `examples/sil1209/eq_geoms.py` 的 `plot_16()`，
等价 geom 写法，check 通过 + 12 例经 ggsave 重绘 SVG/PNG；蜂群两例 T3 兜底
之一）：仓库没有 ggbeeswarm 的参考环境，按内核证据布局由显式贪心算法给出
——3 组（A/B/C）× 2 子组（u/v），每个子组占一列（组中心 ±0.28），按值排序
占位，保证任两点中心距 ≥ 2×点半径（点直径 1.6 mm，占位步长 3×半径），
不与 ggbeeswarm 的列算法逐值对拍；点按子组着色（u / v 取内核调色板前
两色，`geom_point` size = 1.6、shape = 19 实心圆）。样本为每子组 12 个
确定性正态分位点（`statistics.NormalDist.inv_cdf`，无随机数，跨平台一致）。
"""

import math
import statistics

from ggcore.plot import (
    aes,
    geom_point,
    ggplot,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 发色顺序与内核 sil1209 产线同规则（超出调色板长度时循环）。
PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2", "#FF9DA6"]

SIZE = [4, 3]

#: 与内核证据同口径：3 组 × 2 子组，每子组 12 个确定性正态分位点（均值, 标准差）。
GROUPS = {
    ("A", "u"): (4.2, 0.45),
    ("A", "v"): (4.8, 0.55),
    ("B", "u"): (5.6, 0.60),
    ("B", "v"): (6.2, 0.50),
    ("C", "u"): (6.6, 0.55),
    ("C", "v"): (7.2, 0.65),
}

GROUP_NAMES = ("A", "B", "C")
SUBGROUPS = ("u", "v")

#: 与内核证据同口径的画布界限（x 留出三组蜂群的中心位，y 覆盖样本范围）。
BOUNDS = {"x": [0.5, 3.5], "y": [0.0, 10.0]}


def normal_samples(count: int, mean: float, sd: float) -> list[float]:
    """确定性的正态分位点样本（无随机数，跨平台一致）。"""
    dist = statistics.NormalDist()
    return [mean + sd * dist.inv_cdf((index + 0.5) / count) for index in range(count)]


def swarm_offsets(
    values: list[float],
    center: float,
    *,
    x_per_unit: float = 72.0,
    y_per_unit: float = 21.6,
    radius_pt: float = 1.6 / 2.0 * 72.0 / 25.4,
) -> list[float]:
    """确定性蜂群列偏移：按值排序贪心占位，保证任两点中心距 ≥ 2×半径。

    与内核 `examples/sil1209/eq_geoms.py` 的 `_swarm_columns` 同算法：
    `x_per_unit` / `y_per_unit` 是「1 个数据单位 = 多少 pt」的保守上界
    （按整页 288×216 pt 计），占位步长取 3×半径，给面板边距留余量。
    """
    step = 3.0 * radius_pt
    order = sorted(range(len(values)), key=lambda index: (values[index], index))
    placed: list[tuple[float, float]] = []
    x_pt = [0.0] * len(values)
    for index in order:
        y_pt = values[index] * y_per_unit
        chosen = 0.0
        for ring in range(0, 64):
            candidates = (0.0,) if ring == 0 else (ring * step, -ring * step)
            picked = None
            for offset in candidates:
                if all(
                    math.hypot(offset - px, y_pt - py) >= 2.0 * radius_pt - 1e-9
                    for px, py in placed
                ):
                    picked = offset
                    break
            if picked is not None:
                chosen = picked
                break
        placed.append((chosen, y_pt))
        x_pt[index] = center * x_per_unit + chosen
    return [value / x_per_unit for value in x_pt]


def build():
    frame = {"x": [], "y": [], "group": [], "subgroup": [], "colour": []}
    for index, name in enumerate(GROUP_NAMES):
        for sub_index, subgroup in enumerate(SUBGROUPS):
            mean, sd = GROUPS[(name, subgroup)]
            values = normal_samples(12, mean, sd)
            # 子组各占一列：组中心 ±0.28（内核证据同口径）。
            center = float(index + 1) + (-0.28 if sub_index == 0 else 0.28)
            xs = swarm_offsets(values, center)
            frame["x"].extend(xs)
            frame["y"].extend(values)
            frame["group"].extend([name] * len(values))
            frame["subgroup"].extend([subgroup] * len(values))
            frame["colour"].extend([subgroup] * len(values))
    # 点按子组着色（内核证据 plot_16 同口径）：按出现顺序发色。
    fills = {
        key: PALETTE[index % len(PALETTE)]
        for index, key in enumerate(dict.fromkeys(frame["subgroup"]))
    }
    p = (
        ggplot(to_column_table(frame), aes(x="x", y="y", colour="colour"))
        + geom_point(size=1.6, shape=19)
        + scale_colour_manual(values=fills)
        + scale_x_continuous(limits=BOUNDS["x"], expand=(0.0, 0.0))
        + scale_y_continuous(limits=BOUNDS["y"], expand=(0.0, 0.0))
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}