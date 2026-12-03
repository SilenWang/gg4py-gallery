"""梯形漏斗图（SRplot 006）：逐层梯形、逐层配色。

每一层是一只 `geom_polygon`：上沿宽 = 本层数值，下沿宽 = 下一层数值
（最后一层收到自身宽度的 0.5），五层各取 NPG 色板的一色。
"""

from ggcore.plot import (
    aes,
    geom_polygon,
    geom_text,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

STAGES = ["visitor", "downloads", "customers", "invoice", "closed deal"]
VALUES = [39.0, 27.4, 20.6, 11.0, 2.0]
NPG = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
TOP_WIDTH = 0.9

#: 阶段 → 颜色（fill 列存阶段名，颜色表显式给出，不做 NPG 自我映射）。
STAGE_COLOURS = {f"stage{index}": colour for index, colour in enumerate(NPG)}


def rows():
    widest = max(VALUES)
    widths = [value / widest * TOP_WIDTH for value in VALUES]
    ys = [5.0 - index for index in range(len(VALUES))]
    xs, ys_out, groups, fills = [], [], [], []
    labels, label_x, label_y = [], [], []
    for index, y in enumerate(ys):
        top = widths[index]
        bottom = widths[index + 1] if index + 1 < len(widths) else widths[index] * 0.5
        y_top, y_bottom = y + 0.45, y - 0.45
        for x_value, y_value in (
            (-top / 2, y_top),
            (top / 2, y_top),
            (bottom / 2, y_bottom),
            (-bottom / 2, y_bottom),
        ):
            xs.append(x_value)
            ys_out.append(y_value)
            groups.append(f"stage{index}")
            fills.append(f"stage{index}")
        labels.append(f"{STAGES[index]}  {VALUES[index]:g}")
        label_x.append(-0.55)
        label_y.append(y)
    return {
        "x": xs,
        "y": ys_out,
        "group": groups,
        "fill": fills,
    }, {"label": labels, "label_x": label_x, "label_y": label_y}


def build():
    data, label_data = rows()
    table = to_column_table(data)
    labels = to_column_table(label_data)
    p = (
        ggplot(table)
        + geom_polygon(
            mapping=aes(x="x", y="y", group="group", fill="fill"),
            colour="white",
            linewidth=0.6 / 2.845276,
        )
        + scale_fill_manual(values=STAGE_COLOURS)
        + geom_text(
            data=labels,
            mapping=aes(x="label_x", y="label_y", label="label"),
            hjust=1,
            colour="#333333",
            size=3.5,
        )
        + scale_x_continuous(limits=(-0.92, 0.92), expand=(0, 0))
        + scale_y_continuous(limits=(0.3, 5.7), expand=(0, 0))
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": [6.0, 5.0]}
