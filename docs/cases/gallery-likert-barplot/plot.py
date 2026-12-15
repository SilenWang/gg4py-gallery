"""Likert 发散条形图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/likert-barplot.html
原图：Likert 量表的 diverging barplot，以中性类别为中心向两侧发散。

口径：5 档响应（Strongly disagree → Strongly agree），6 个题目（Q1–Q6）。
数据为固定计数（非随机），保证重跑一致。`geom_likert` 是 gg4py 的独立 geom，
以中性类别中点为 0 向两侧展开，x 轴标签用百分比格式。
"""

from ggcore.geom.likert import likert_axis_labels
from ggcore.plot import (
    aes,
    geom_likert,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_discrete,
    sec_axis,
    theme_minimal,
)
from ggio.frame import to_column_table

SIZE = [8.0, 5.0]

#: Likert 的 5 档响应（从最负到最正）。
LEVELS = ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]
LEVEL_ORDER = {level: index + 1 for index, level in enumerate(LEVELS)}
LEVEL_COLOURS = {
    "Strongly disagree": "#B2182B",
    "Disagree": "#EF8A62",
    "Neutral": "#D9D9D9",
    "Agree": "#67A9CF",
    "Strongly agree": "#2166AC",
}
ITEMS = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]
#: 每个 item 的 5 档计数（行序 = LEVELS）。
LIKERT_COUNTS = [
    [8, 12, 20, 35, 25],
    [5, 9, 16, 38, 32],
    [18, 22, 25, 20, 15],
    [4, 7, 12, 40, 37],
    [12, 18, 28, 26, 16],
    [7, 11, 19, 33, 30],
]


def _likert_rows() -> dict[str, list]:
    rows: dict[str, list] = {"item": [], "n": [], "response": [], "order": []}
    for item, counts in zip(ITEMS, LIKERT_COUNTS, strict=True):
        for level, count in zip(LEVELS, counts, strict=True):
            rows["item"].append(item)
            rows["n"].append(float(count))
            rows["response"].append(level)
            rows["order"].append(float(LEVEL_ORDER[level]))
    return rows


def build():
    data = to_column_table(_likert_rows())
    p = (
        ggplot(data, aes(x="n", y="item", fill="response", order="order"))
        + geom_likert(width=0.82, colour="white", linewidth=0.3)
        + scale_fill_manual(values=LEVEL_COLOURS, name=None)
        + scale_y_discrete(limits=list(reversed(ITEMS)))
        + scale_x_continuous(
            limits=(-90, 90),
            breaks=[-80, -40, 0, 40, 80],
            expand=(0, 0),
            labels=likert_axis_labels,
            sec_axis=sec_axis(lambda value: value, breaks=[-80, -40, 0, 40, 80], name="count"),
        )
        + labs(
            title="Likert items",
            subtitle="diverging bars centred on the neutral category",
            x="share of responses",
            y=None,
        )
        + theme_minimal()
    )
    return {"plot": p, "size": SIZE}