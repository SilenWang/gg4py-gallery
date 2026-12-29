"""瀑布图（SBIM Graph Gallery）：56 位患者的靶病灶较基线变化百分比。

页面四张图里取「BOR 着色 + ±阈值线」这一张为主图：每根条按最佳疗效
（BOR：CR / PR / SD / PD）着色，叠加 +20% 与 -30% 两条参考线。
条是「从 0 到变化值」的区间，用 `geom_rect()` 显式给 xmin/xmax/ymin/ymax，
跨 0 向上 / 向下；`ylim` 覆盖 -100..100。

数据是**复刻示意数据**（页面 demo 用 `runif` / `sample` 现生成，不可复现）：
56 行按 value 降序，形态对齐页面（顶部一个强阳性 30、中段 -12..18 一带、
尾部负值），BOR 覆盖全部四色（PD×1、SD×52、PR×2、CR×1），剂量 80/150 交替。
页面的「按剂量着色」变体没有并入：fill 只能映射一套配色，BOR 与剂量二选一，
主图保留 BOR（临床语义更强）；剂量列仍保留在数据里备查。
"""

from ggcore.plot import (
    aes,
    geom_hline,
    geom_rect,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

#: 页面 BOR 配色（R 的 8 位 hex 带 alpha：B2 ≈ 70% 不透明）。
BOR_COLORS = {
    "CR": "#00A087B2",
    "PR": "#4DBBD5B2",
    "SD": "#3C5488B2",
    "PD": "#DC0000B2",
}

#: 56 位患者的较基线变化百分比（降序；复刻示意数据）。
VALUES = [
    30.0, 17.8, 17.4, 17.2, 16.8, 15.7, 14.9, 14.8,
    14.2, 14.0, 13.7, 12.7, 12.3, 10.9, 10.1, 9.4,
    8.3, 8.2, 8.1, 7.5, 7.3, 7.0, 5.7, 5.6,
    5.1, 4.7, 4.3, 4.0, 2.7, 2.1, 1.8, 1.6,
    -0.3, -1.1, -3.0, -5.0, -5.2, -5.6, -5.7, -6.6,
    -6.7, -6.8, -6.9, -7.7, -7.9, -8.4, -9.1, -9.4,
    -9.7, -9.9, -10.5, -11.0, -11.5, -24.6, -31.2, -47.8,
]
#: 剂量（mg）：80 / 150 交替，各 28 例。
DOSES = [
    80, 150, 80, 150, 80, 150, 80, 150,
    80, 150, 80, 150, 80, 150, 80, 150,
    80, 150, 80, 150, 80, 150, 80, 150,
    80, 150, 80, 150, 80, 150, 80, 150,
    80, 150, 80, 150, 80, 150, 80, 150,
    80, 150, 80, 150, 80, 150, 80, 150,
    80, 150, 80, 150, 80, 150, 80, 150,
]
#: 最佳疗效（与 VALUES 逐行对应）：PD×1、SD×52、PR×2、CR×1。
BORS = [
    "PD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD",
    "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD",
    "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD",
    "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "SD", "PR", "PR", "CR",
]

#: 阈值线：疾病进展 +20%、部分缓解 -30%（页面 lty=5 → longdash）。
THRESHOLDS = (20.0, -30.0)


def rows():
    centres = list(range(1, len(VALUES) + 1))
    return {
        "patient": centres,
        "value": VALUES,
        "dose": DOSES,
        "bor": BORS,
        # 条宽 0.7，跨 0：正值向上、负值向下。
        "xmin": [centre - 0.35 for centre in centres],
        "xmax": [centre + 0.35 for centre in centres],
        "ymin": [min(0.0, value) for value in VALUES],
        "ymax": [max(0.0, value) for value in VALUES],
    }


def build():
    table = to_column_table(rows())
    p = (
        ggplot(table)
        + geom_rect(
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="bor"),
        )
        + scale_fill_manual(
            values=BOR_COLORS,
            limits=("CR", "PR", "SD", "PD"),
            name="Best Overall Response",
        )
        + geom_hline(
            yintercept=THRESHOLDS[0],
            linetype="longdash",
            linewidth=0.9 / 2.845276,
            colour="#000000",
        )
        + geom_hline(
            yintercept=THRESHOLDS[1],
            linetype="longdash",
            linewidth=0.9 / 2.845276,
            colour="#000000",
        )
        + scale_x_continuous(
            limits=(0.0, 57.0),
            breaks=list(range(0, 56, 5)),
            expand=(0.0, 0.0),
        )
        + scale_y_continuous(limits=(-100.0, 100.0), expand=(0.0, 0.0))
        + labs(
            x=None,
            y="Percentage change from baseline",
            title="Waterfall plot for Target Lesion Tumor Size",
        )
        + theme_minimal()
    )
    return {"plot": p, "size": [8.0, 5.0]}