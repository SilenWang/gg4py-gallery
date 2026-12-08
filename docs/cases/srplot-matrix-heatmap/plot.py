"""图形示例：矩阵热图（SRplot 064 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_matrix_heatmap_064_en
原图：5 行 × 5 列矩阵，颜色表示数值（如基因表达量），单元格之间用白色网格线
分隔，右侧一条竖直色标。

口径：按页面默认表单参数还原——图幅 8×6 in、YlGnBu 配色、色标 0–50、
白色网格线 1 pt、矩形（不裁三角）、不标注数值、正方形单元格、Arial。
数据取页面内嵌 demo（`sample` 行头 + `a`–`e` 行）。
"""

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_tile,
    ggplot,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import element_blank, element_text, theme
from ggio.frame import to_column_table

SIZE = [8.0, 6.0]

#: 页面 demo 的列名（矩阵第一行，除左上角）。
COLUMNS = ["A", "B", "C", "D", "E"]
#: 页面 demo 的行名（矩阵第一列，除左上角）。
ROWS = ["a", "b", "c", "d", "e"]
#: 与 `ROWS` 同序的 5×5 数值矩阵。
VALUES = [
    [50, 16, 24, 31, 15],
    [30, 46, 34, 21, 25],
    [40, 26, 14, 11, 35],
    [20, 16, 44, 21, 45],
    [20, 16, 44, 21, 45],
]
#: 色标范围：页面的 min / center / max 表单留空时按数据范围铺满 0–50。
LIMITS = (0.0, 50.0)
#: YlGnBu（浅黄 → 青 → 深蓝），对应页面默认色板。
COLOURS = ("#FFFFD9", "#C7E9B4", "#41B6C4", "#225EA8", "#081D58")


def build():
    rows = {"x": [], "y": [], "value": []}
    # 第一行在最上方：`a` 给 y=5，`e` 给 y=1（离散 y 轴默认自下而上）。
    for index, values in enumerate(VALUES):
        y = len(ROWS) - index
        for column, value in enumerate(values):
            rows["x"].append(float(column + 1))
            rows["y"].append(float(y))
            rows["value"].append(float(value))
    table = to_column_table(rows)
    p = (
        ggplot(table, aes(x="x", y="y", fill="value"))
        # 网格线直接画成单元格的白色描边（页面默认 1 pt / #FFFFFF）。
        + geom_tile(colour="#FFFFFF", linewidth=1.0)
        + scale_fill_gradientn(
            colours=COLOURS,
            limits=LIMITS,
            name="",
        )
        + scale_x_continuous(
            breaks=tuple(range(1, len(COLUMNS) + 1)),
            labels=COLUMNS,
            limits=(0.5, len(COLUMNS) + 0.5),
            expand=(0, 0),
        )
        + scale_y_continuous(
            breaks=tuple(range(1, len(ROWS) + 1)),
            labels=ROWS[::-1],
            limits=(0.5, len(ROWS) + 0.5),
            expand=(0, 0),
        )
        + coord_fixed()
        + labs(x=None, y=None)
        + theme_minimal()
        + theme(
            **{
                "panel.grid": element_blank(),
                "axis.text": element_text(size=11, colour="#000000"),
                # 页面把行名旋转 90°（竖排），与列名横向排列相对。
                "axis.text.y": element_text(angle=90, hjust=0.5, vjust=0.5),
                "axis.title": element_blank(),
                "legend.title": element_blank(),
            }
        )
    )
    return {"plot": p, "size": SIZE}
