"""蜂群图 + 箱线（SRplot 027 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_beeswarm_box_plot_027
页面不公开 R 源码；按页面 demo 数据（10 个基因 × 6 个样本列 A1–A3 / B1–B3 的
表达值矩阵）与表单参数还原。输入是 N 列带表头的表达值，每个样本列一列蜂群。

口径（SIL-1248 seq 165，「缺统计节点/数据侧可预计算」）：

- 蜂群布局用确定性贪心占位算法（按值排序，保证任两点中心距 ≥ 2×点半径），
  与 `gallery-beeswarm-basic`（SIL-1248 seq 15 的 T3 兜底）同一写法；不与
  SRplot 的布局算法逐值对拍。样本就是页面 demo 的 10 × 6 表达值，无随机数；
- 箱线按列预计算：Q1 / 中位线 / Q3 按 R `quantile(type = 7)` 线性插值，须为
  Tukey 口径（1.5 × IQR 栅栏内的最值），两端画帽；几何列在 `build()` 里显式
  算好，只用核心 `geom_point` / `geom_rect` / `geom_segment`，不需内核新能力；
- 页面的「附加其他图形」是互斥选项（不加 / 加 box / 加「王」字形三分位线）；
  本例取 box 变体（case-id 即 beeswarm-boxplot），三分位信息已由 Q1 / 中位线 /
  Q3 表达，不再叠加横线；
- 点按组着色（A 列 #4C78A8、B 列 #F58518，内核证据调色板前两色）；箱线白底
  黑描边、画在蜂群之上；图幅 6 × 5 in，theme_bw。

数据内联：浏览器编辑器没有磁盘，`plot.py` 必须自包含；原始矩阵见
data/beeswarm-demo.csv。
"""

import math

from ggcore.plot import (
    aes,
    geom_point,
    geom_rect,
    geom_segment,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 图幅 6 × 5 in。
SIZE = [6.0, 5.0]

#: 页面 demo：10 个基因 × 6 个样本列的表达值（gene1–gene10，A1–A3 / B1–B3）。
COLUMNS = ["A1", "A2", "A3", "B1", "B2", "B3"]
VALUES = {
    "A1": [11.33, 11.5, 13.14, 13.15, 13.16, 14.0, 15.0, 17.0, 17.61, 18.06],
    "A2": [11.33, 11.5, 13.14, 13.25, 13.14, 13.15, 13.16, 17.0, 17.61, 18.06],
    "A3": [11.33, 11.5, 13.14, 13.25, 13.5, 13.14, 13.15, 13.16, 17.61, 18.06],
    "B1": [13.25, 13.5, 15.24, 13.14, 13.15, 13.16, 18.24, 19.2, 20.5, 20.64],
    "B2": [13.25, 13.5, 15.24, 13.14, 13.25, 15.5, 18.24, 19.2, 20.5, 20.64],
    "B3": [13.25, 13.5, 15.24, 15.24, 13.14, 15.5, 18.24, 19.2, 20.5, 20.64],
}

#: 组颜色：内核证据调色板前两色（A 组 / B 组）。
FILLS = {"A": "#4C78A8", "B": "#F58518"}

#: 蜂群贪心占位的画布换算（pt/数据单位）：图幅 432 × 360 pt，面板约
#: 372 × 315 pt，x 跨 6 个单位、y 跨 11 个单位（轴限见 build()）。取保守值
#: （y 方向略小于真实换算）保证占位距离不被低估。
X_PER_UNIT = 62.0
Y_PER_UNIT = 28.0
#: 点直径 1.4（mm，geom_point size 口径）→ 半径 pt。
POINT_SIZE = 1.4

#: 轴限：y 覆盖数据范围（11.33–20.64）留白，x 两侧各留半个列位。
XLIMITS = [0.5, 6.5]
YLIMITS = [10.5, 21.5]

#: 箱线几何：箱宽 / 帽宽（x 数据单位）。
BOX_WIDTH = 0.45
CAP_WIDTH = 0.22


def swarm_offsets(
    values: list[float],
    center: float,
    *,
    x_per_unit: float,
    y_per_unit: float,
    radius_pt: float,
) -> list[float]:
    """确定性蜂群列偏移：按值排序贪心占位，保证任两点中心距 ≥ 2×半径。

    与 `gallery-beeswarm-basic` 同一算法；返回 x 数据坐标。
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


def quantile_type7(sorted_values: list[float], q: float) -> float:
    """R `quantile(type = 7)` 的线性插值分位数（输入须已排序）。"""
    position = q * (len(sorted_values) - 1)
    low = math.floor(position)
    high = math.ceil(position)
    fraction = position - low
    return sorted_values[low] * (1.0 - fraction) + sorted_values[high] * fraction


def box_stats(values: list[float]) -> dict[str, float]:
    """一列数据的箱线五数 + Tukey 须（1.5 × IQR 栅栏内的最值）。"""
    ordered = sorted(values)
    q1 = quantile_type7(ordered, 0.25)
    q2 = quantile_type7(ordered, 0.5)
    q3 = quantile_type7(ordered, 0.75)
    iqr = q3 - q1
    low_fence = q1 - 1.5 * iqr
    high_fence = q3 + 1.5 * iqr
    inside = [value for value in ordered if low_fence <= value <= high_fence]
    return {
        "q1": q1,
        "q2": q2,
        "q3": q3,
        "whisker_low": min(inside),
        "whisker_high": max(inside),
    }


def build():
    # 蜂群点：每列一组，x 是贪心占位后的列内偏移。
    frame = {"x": [], "y": [], "group": []}
    for index, column in enumerate(COLUMNS):
        values = VALUES[column]
        offsets = swarm_offsets(
            values,
            float(index + 1),
            x_per_unit=X_PER_UNIT,
            y_per_unit=Y_PER_UNIT,
            radius_pt=POINT_SIZE / 2.0 * 72.0 / 25.4,
        )
        group = "A" if column.startswith("A") else "B"
        frame["x"].extend(offsets)
        frame["y"].extend(values)
        frame["group"].extend([group] * len(values))

    # 箱线几何：须（竖线 + 两端帽）→ 白底箱体 → 中位线（分三层画，中位线
    # 压在箱体之上）。
    whiskers = {"x": [], "y": [], "xend": [], "yend": []}
    rects = {"xmin": [], "xmax": [], "ymin": [], "ymax": []}
    medians = {"x": [], "y": [], "xend": [], "yend": []}
    for index, column in enumerate(COLUMNS):
        stats = box_stats(VALUES[column])
        center = float(index + 1)
        half_box = BOX_WIDTH / 2.0
        half_cap = CAP_WIDTH / 2.0
        # 须：箱体边缘到栅栏内最值的竖线。
        whiskers["x"].extend([center, center])
        whiskers["y"].extend([stats["q3"], stats["q1"]])
        whiskers["xend"].extend([center, center])
        whiskers["yend"].extend([stats["whisker_high"], stats["whisker_low"]])
        # 两端帽：须端处的短横线。
        for level in (stats["whisker_high"], stats["whisker_low"]):
            whiskers["x"].append(center - half_cap)
            whiskers["y"].append(level)
            whiskers["xend"].append(center + half_cap)
            whiskers["yend"].append(level)
        rects["xmin"].append(center - half_box)
        rects["xmax"].append(center + half_box)
        rects["ymin"].append(stats["q1"])
        rects["ymax"].append(stats["q3"])
        # 中位线：箱体内的横线。
        medians["x"].append(center - half_box)
        medians["y"].append(stats["q2"])
        medians["xend"].append(center + half_box)
        medians["yend"].append(stats["q2"])

    p = (
        ggplot()
        + geom_point(
            data=to_column_table(frame),
            mapping=aes(x="x", y="y", colour="group"),
            size=POINT_SIZE,
            shape=19,
        )
        + geom_segment(
            data=to_column_table(whiskers),
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour="black",
            linewidth=0.4,
        )
        + geom_rect(
            data=to_column_table(rects),
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            fill="white",
            colour="black",
            linewidth=0.4,
        )
        + geom_segment(
            data=to_column_table(medians),
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour="black",
            linewidth=0.7,
        )
        + scale_colour_manual(values=FILLS)
        + scale_x_continuous(
            breaks=[float(index + 1) for index in range(len(COLUMNS))],
            labels=COLUMNS,
            limits=XLIMITS,
            expand=(0.0, 0.0),
        )
        + scale_y_continuous(limits=YLIMITS, expand=(0.0, 0.0))
        + labs(x=None, y=None, colour=None)
        + theme_bw()
        + theme(**{"panel.grid.minor": element_blank()})
    )
    return {"plot": p, "size": SIZE}