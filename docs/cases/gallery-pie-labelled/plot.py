from ggcore.plot import (
    aes,
    coord_polar,
    geom_bar,
    geom_text,
    ggplot,
    position_stack,
    scale_fill_brewer,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

DATA = {
    # 单柱：x 是常量（R 里的 `x = ""`），五组只靠 fill 堆叠成一根柱。
    "group": ["A", "B", "C", "D", "E"],
    "value": [13, 7, 9, 21, 2],
    "x": ["", "", "", "", ""],
}

SIZE = [6, 6]


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="x", y="value", fill="group"))
        + geom_bar(stat="identity", width=1, colour="white", linewidth=0.8)
        + coord_polar(theta="y", start=0)
        + geom_text(
            aes(label="group"),
            position=position_stack(vjust=0.5),
            size=4.5,
            colour="white",
        )
        + scale_fill_brewer(palette="Set1")
        + theme_void()
        # 图例在右侧，留出边距避免标签贴到画布边缘。
        + theme(**{"plot.margin": margin(10, 65, 10, 10)})
    )
    return {"plot": p, "size": SIZE}
