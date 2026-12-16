"""图形示例：蜂群图（确定性列偏移，R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/373-basic-beeswarm-with-ggbeeswarm.html
原页用 ggbeeswarm 的 `geom_beeswarm()` 画 iris 各 species 的 petal 宽度。

口径（SIL-1248 seq 15，内核证据 `examples/sil1209/eq_geoms.py` 的 `plot_15()`，
等价 geom 写法，check 通过 + ggsave 重绘 SVG/PNG）：仓库没有 ggbeeswarm 的
参考环境，退 T3 兜底——布局由显式贪心算法给出（按值排序占位，保证任两点
中心距 ≥ 2×点半径），点按组着色；不与 ggbeeswarm 的列算法逐值对拍。
样本是确定性的正态分位点（`statistics.NormalDist.inv_cdf`，无随机数）。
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


def normal_samples(count: int, mean: float, sd: float) -> list[float]:
    """确定性的正态分位点样本（无随机数，跨平台一致）。"""
    dist = statistics.NormalDist()
    return [mean + sd * dist.inv_cdf((index + 0.5) / count) for index in range(count)]


def palette_for(keys) -> dict[str, str]:
    """按给定顺序发色；超过调色板长度时循环。"""
    ordered = list(keys)
    return {key: PALETTE[index % len(PALETTE)] for index, key in enumerate(ordered)}


def swarm_offsets(
    values: list[float],
    center: float,
    *,
    x_per_unit: float = 72.0,
    y_per_unit: float = 21.6,
    radius_pt: float = 1.6 / 2.0 * 72.0 / 25.4,
) -> list[float]:
    """确定性蜂群列偏移：按值排序贪心占位，保证任两点中心距 ≥ 2×半径。"""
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


GROUPS = {
    "setosa": normal_samples(12, 4.3, 0.55),
    "versicolor": normal_samples(12, 5.2, 0.70),
    "virginica": normal_samples(12, 6.1, 0.45),
    "other": normal_samples(12, 6.8, 0.85),
}

#: 与内核证据同口径的画布界限（x 留出四列蜂群的中心位，y 覆盖样本范围）。
BOUNDS = {"x": [0.5, 4.5], "y": [0.0, 10.0]}


def build():
    frame = {"x": [], "y": [], "group": [], "colour": []}
    for index, (name, values) in enumerate(GROUPS.items()):
        frame["x"].extend(swarm_offsets(values, float(index + 1)))
        frame["y"].extend(values)
        frame["group"].extend([name] * len(values))
        frame["colour"].extend([name] * len(values))
    fills = palette_for({name: None for name in GROUPS})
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