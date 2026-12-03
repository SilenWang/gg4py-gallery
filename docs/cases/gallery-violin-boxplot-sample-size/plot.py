"""图形示例：带箱线与样本量的小提琴图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/violin_and_boxplot_ggplot2.html
原图：`geom_violin(width = 1.4)` 外套 `geom_boxplot(width = 0.1)`，x 轴标签带每组 n。

口径：

- `hrbrthemes::theme_ipsum()` 不是 gg4py 的依赖，用 `theme_minimal()` 近似版式；
- 原图每次运行重抽样，这里钉固定种子，分布形状保持一致；
- B 组在原图里由两段不同分布拼成（均值 13 与 18，各 500 点），照样保留。
"""

import random

from ggcore.plot import (
    aes,
    geom_boxplot,
    geom_violin,
    ggplot,
    labs,
    scale_fill_viridis_d,
)
from ggcore.theme import element_text, theme, theme_minimal
from ggio.frame import to_column_table

SIZE = [7, 5]
#: (组名, 样本量, 均值, 标准差)
GROUPS = (
    ("A", 500, 10.0, 5.0),
    ("B", 500, 13.0, 1.0),
    ("B", 500, 18.0, 1.0),
    ("C", 20, 25.0, 4.0),
    ("D", 100, 12.0, 1.0),
)


def data():
    rng = random.Random(11)
    name: list[str] = []
    value: list[float] = []
    for label, n, mean, sd in GROUPS:
        name.extend([label] * n)
        value.extend(rng.gauss(mean, sd) for _ in range(n))
    return {"name": name, "value": value}


def build():
    rows = data()
    counts = {label: rows["name"].count(label) for label in dict.fromkeys(rows["name"])}
    axis = [f"{label}\nn={counts[label]}" for label in rows["name"]]
    table = to_column_table({"myaxis": axis, "value": rows["value"], "name": rows["name"]})
    p = (
        ggplot(table, aes(x="myaxis", y="value", fill="name"))
        + geom_violin(width=1.4)
        + geom_boxplot(width=0.1, colour="grey", alpha=0.2)
        + scale_fill_viridis_d()
        + theme_minimal()
        + theme(**{"legend.position": "none", "plot.title": element_text(size=11)})
        + labs(title="A violin wrapping a boxplot", x="")
    )
    return {"plot": p, "size": SIZE}
