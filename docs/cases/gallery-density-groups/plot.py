"""图形示例：多组密度曲线 + 曲线旁标注（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/135-stacked-density-graph.html
原图：`geom_density(alpha = 0.6)` + `scale_fill_viridis(discrete = TRUE)` +
`geom_text(data = annot, ...)`。

口径：原页外部 `probly.csv` 不下载，用四段固定种子的合成样本复刻分布形状
（0–100 的概率打分，n = 400/组）；`theme_ipsum()` 用 `theme_minimal()` 近似。
"""

import numpy as np
from ggcore.plot import (
    aes,
    geom_density,
    geom_text,
    ggplot,
    labs,
    scale_colour_viridis_d,
    scale_fill_viridis_d,
)
from ggcore.theme import theme, theme_minimal
from ggio.frame import to_column_table

SIZE = [8.0, 4.8]

#: 四组分布的均值与标准差（0–100 的概率打分，参考图的四列数据）。
GROUPS = {
    "Almost No Chance": (6.0, 5.0),
    "About Even": (50.0, 14.0),
    "Probable": (65.0, 16.0),
    "Almost Certainly": (81.0, 12.0),
}
PER_GROUP = 400

#: 组名写在各自峰附近（x, y 是密度坐标）。
LABELS = {
    "Almost No Chance": (20.0, 0.085),
    "About Even": (33.0, 0.033),
    "Probable": (70.0, 0.030),
    "Almost Certainly": (88.0, 0.033),
}


def data():
    """四段固定种子的正态样本，夹到 0–100（概率打分的取值范围）。"""
    rng = np.random.default_rng(7)
    value: list[float] = []
    text: list[str] = []
    for name, (mean, sd) in GROUPS.items():
        sample = np.clip(rng.normal(mean, sd, PER_GROUP), 0.0, 100.0)
        value.extend(float(item) for item in sample)
        text.extend([name] * PER_GROUP)
    return to_column_table({"value": value, "text": text})


def label_data():
    """组名的位置（x / y 是密度坐标）——和曲线颜色共用同一个 `text` 标度。"""
    return to_column_table(
        {
            "x": [x for x, _ in LABELS.values()],
            "y": [y for _, y in LABELS.values()],
            "text": list(LABELS),
        }
    )


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="value", colour="text", fill="text"))
        + geom_density(adjust=1.0, alpha=0.6)
        + scale_fill_viridis_d()
        + scale_colour_viridis_d()
        + geom_text(
            data=label_data(),
            mapping=aes(x="x", y="y", label="text", colour="text"),
            inherit_aes=False,
            hjust=0,
            size=4.5,
        )
        + labs(x="Assigned Probability (%)", y=None)
        + theme_minimal()
        + theme(**{"legend.position": "none"})
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
