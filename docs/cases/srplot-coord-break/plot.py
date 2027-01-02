from ggcore.plot import (
    aes,
    coord_break,
    geom_col,
    ggplot,
    labs,
    scale_fill_manual,
    theme_minimal,
)
from ggio.frame import to_column_table

#: 6.4 × 4.4 英寸（与内核示例同幅）；IR Scene.size = 460.8 × 316.8 pt。
SIZE = [6.4, 4.4]

#: 6 个处理组的响应值：三组在低量级、三组在高量级；断口 (300, 900) 挖掉中间。
GROUPS = ["A", "B", "C", "D", "E", "F"]
VALUES = [120.0, 165.0, 240.0, 980.0, 1040.0, 1120.0]
BREAK = (300.0, 900.0)
#: 低/高量级各一色（与内核示例同色）。
COLORS = {"low": "#4C78A8", "high": "#F58518"}


def build():
    data = to_column_table(
        {"group": GROUPS, "value": VALUES, "tier": ["low"] * 3 + ["high"] * 3}
    )
    plot = (
        ggplot(data, aes(x="group", y="value", fill="tier"))
        + geom_col(width=0.68)
        + coord_break(y=[BREAK])
        + scale_fill_manual(values=COLORS)
        + theme_minimal()
        + labs(
            title="Bar plot with truncation",
            subtitle="y-axis break (300, 900): linear within segments, nothing drawn across the break",
            x="Treatment",
            y="Response",
            fill=None,
        )
    )
    return {"plot": plot, "size": SIZE}