"""图形示例：子弹图（SRplot 078 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_bullet_chart_078_en
原图：六个质控指标，每行三段性能区间 + 实际值横条 + 目标竖线。

口径：区间背景与 0 → actual 的横条都用 `geom_rect`（单独一份数据、不继承底图
映射），目标线用 `geom_segment`（四个端点全部显式写进层内 `aes()`）。
"""

from ggcore.plot import (
    aes,
    geom_rect,
    geom_segment,
    ggplot,
    labs,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [7.6, 4.4]

#: 6 行 × 4 列：指标、实际值、目标值、单位。
METRICS = ["Read depth", "Mapping rate", "Duplication", "Q30 bases", "GC content", "Coverage"]
ACTUAL = [72.4, 91.2, 54.8, 88.6, 61.3, 78.5]
TARGET = [80.0, 95.0, 60.0, 90.0, 55.0, 85.0]
#: 统一的性能区间（百分比），三段颜色由浅到深。
BANDS = [(0.0, 60.0, "#EDEDED"), (60.0, 85.0, "#F6D9B8"), (85.0, 100.0, "#CFE8CF")]


def build():
    rows = {"metric": [], "position": [], "actual": [], "target": []}
    for i, metric in enumerate(METRICS):
        rows["metric"].append(metric)
        rows["position"].append(float(i))
        rows["actual"].append(ACTUAL[i])
        rows["target"].append(TARGET[i])

    bands = {"xmin": [], "xmax": [], "ymin": [], "ymax": [], "band": []}
    for i in range(len(METRICS)):
        for low, high, _ in BANDS:
            bands["xmin"].append(low)
            bands["xmax"].append(high)
            bands["ymin"].append(i - 0.32)
            bands["ymax"].append(i + 0.32)
            bands["band"].append(f"{low:g}-{high:g}")

    bars = {
        "xmin": [0.0] * len(METRICS),
        "xmax": ACTUAL,
        "ymin": [i - 0.15 for i in range(len(METRICS))],
        "ymax": [i + 0.15 for i in range(len(METRICS))],
    }
    marks = {
        "target": TARGET,
        "ymin_metric": [i - 0.4 for i in range(len(METRICS))],
        "ymax_metric": [i + 0.4 for i in range(len(METRICS))],
    }
    p = (
        ggplot(to_column_table(rows), aes(x="actual", y="position"))
        # 区间背景：单独一份数据，不继承底图的 x / y 映射。
        + geom_rect(
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="band"),
            data=to_column_table(bands),
            inherit_aes=False,
            colour="white",
            linewidth=0.4,
        )
        # 实际值：0 → actual 的横条。
        + geom_rect(
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            data=to_column_table(bars),
            inherit_aes=False,
            fill="#3C6E9E",
        )
        # 目标标记：一条跨过柱高的竖线。
        + geom_segment(
            aes(x="target", xend="target", y="ymin_metric", yend="ymax_metric"),
            data=to_column_table(marks),
            inherit_aes=False,
            linewidth=1.6,
            colour="#1F1F1F",
        )
        + scale_y_continuous(
            breaks=[float(i) for i in range(len(METRICS))],
            labels=METRICS,
        )
        + labs(title="QC performance against targets", x="Score (%)", y=None)
        + theme_bw()
        + theme(
            **{
                "panel.grid": element_blank(),
                "legend.position": "top",
                "legend.title": element_blank(),
            }
        )
    )
    return {"plot": p, "size": SIZE}
