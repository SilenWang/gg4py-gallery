"""SRplot 复刻：0/1 二分类状态图（0,1 binary category plot）。

源：https://www.bioinformatics.com.cn/plot_basic_01_123_category_plot_008_en
demo 数据 5 行 × 7 列（gene + A1/A2/A3/B1/B2/B3），单元格取值 0 或 1：
0 = 未甲基化、1 = 甲基化。每格画一个点，两态用不同颜色区分，
x 轴为样本、y 轴为基因（gene1 在最上面，与页面示例图一致）。

口径：图例名沿用页面表单的默认值（0 = down、1 = up），两色取示例图的纯红 /
纯绿；面板是黑边框 + 无网格线，x 轴每个样本一根短刻度——与示例图的方框面板一致。

轴顺序用 `Column` 的 categorical 水平声明（不是 `scale_*_discrete(limits=)`）：
v0.1.1 起（SIL-1100）`limits=` 也会接管轴标签、与几何位置同源；本案例仍用
categorical 水平，让点的 `codes()` 与标签直接同源于 `Column.levels`。水平
自底向上写成 gene5…gene1，逐行对齐。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_point,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_colour_manual,
    theme_bw,
)
from ggcore.theme import (
    element_blank,
    element_line,
    element_rect,
    element_text,
    margin,
    theme,
)

SIZE = [4.58, 7.53]

SAMPLES = ["A1", "A2", "A3", "B1", "B2", "B3"]

#: 页面 demo 数据（行 = 基因，列 = 样本）；0 = unmethylated，1 = methylated。
STATUS = {
    "gene1": [1, 1, 0, 1, 1, 1],
    "gene2": [1, 0, 0, 1, 1, 0],
    "gene3": [1, 0, 0, 1, 0, 1],
    "gene4": [0, 1, 0, 1, 0, 1],
    "gene5": [0, 1, 0, 0, 1, 0],
}

#: 离散轴从下往上、从左往右：gene1 落在最上面，A1 落在最左面（同上游示例图）。
GENES_BOTTOM_UP = list(reversed(list(STATUS)))
SAMPLES_LEFT_RIGHT = list(SAMPLES)

#: 0 = unmethylated（down）、1 = methylated（up）；两色取示例图的纯红 / 纯绿。
COLOURS = {"down": "#FF0000", "up": "#00FF00"}


def _factor(values: list[str], levels: list[str]) -> Column:
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


def table() -> ColumnTable:
    """宽表 melt 成长表（每格一行），两个离散轴都声明 categorical 水平。"""
    genes: list[str] = []
    samples: list[str] = []
    status: list[str] = []
    for gene, row in STATUS.items():
        for sample, value in zip(SAMPLES, row, strict=True):
            genes.append(gene)
            samples.append(sample)
            status.append("down" if value == 0 else "up")
    return ColumnTable(
        [
            ("gene", _factor(genes, GENES_BOTTOM_UP)),
            ("sample", _factor(samples, SAMPLES_LEFT_RIGHT)),
            ("status", Column("str", status)),
        ]
    )


def build():
    p = (
        ggplot(table(), aes(x="sample", y="gene", colour="status"))
        # 一个格子只有一个大圆点，直径约 30 pt（与示例图同口径）。
        + geom_point(size=14.2)
        + scale_colour_manual(values=COLOURS)
        # 图例 key 用和图里同口径的大圆点（主题的 key 默认按字号缩）。
        + guides(colour=guide_legend(override_aes={"size": 8}))
        + labs(x=None, y=None, colour=None)
        + theme_bw()
        + theme(
            **{
                "panel.grid": element_blank(),
                "panel.grid.major": element_blank(),
                "panel.grid.minor": element_blank(),
                "panel.border": element_rect(colour="black", linewidth=0.8),
                "axis.ticks": element_line(colour="black", linewidth=0.6),
                "axis.text.x": element_text(size=14),
                "axis.text.y": element_text(size=15),
                "plot.margin": margin(20, 15, 8, 30),
                "legend.position": "bottom",
                "legend.text": element_text(size=10),
            }
        )
    )
    return {"plot": p, "size": SIZE}
