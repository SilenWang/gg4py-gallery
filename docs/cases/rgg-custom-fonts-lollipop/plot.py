"""功夫在字体上的散点 + 标签（R Graph Gallery「Custom fonts in R and ggplot2」）。

原页用 showtext / ragg 换自定义字族，这里保留几何与排版：4 个对角点、
一枚叠在 (3, 2) 上的 label、三条带字族的轴/标题文字。字体本身用受管字族的
默认字面（浏览器里没有 Hydrophilia Iced / Special Elite）。
"""

from ggcore.plot import (
    aes,
    annotate,
    geom_point,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

DATA = {
    "x": [1.0, 2.0, 3.0, 4.0],
    "y": [1.0, 2.0, 3.0, 4.0],
}

LABEL = "This is Hydrophilia Iced!"


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="x", y="y"))
        + geom_point(size=10, colour="#5F9EA0")
        + annotate("label", x=3.0, y=2.0, label=LABEL, size=7)
        + scale_x_continuous(limits=(0.5, 4.5), expand=(0, 0))
        + scale_y_continuous(limits=(0.5, 4.5), expand=(0, 0))
        + labs(
            x="Horizontal Label",
            y="Vertical label too!",
            title="Do you like titles with nice-looking fonts?",
        )
        + theme_minimal()
    )
    return {"plot": p, "size": [6.0, 5.0]}
