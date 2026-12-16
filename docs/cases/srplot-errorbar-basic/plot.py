"""误差线柱状图（SRplot 023 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_bar_with_errorbar_plot_023_en
页面不公开 R 源码；按 demo 数据（023_basic_errorbar_en.xlsx，group × value 共
60 行：Ctrl / 4h / 24h 各 20 个重复）与表单默认参数还原。输入 2 列：第一列
组名，第二列数值（至多 30 组）。

口径：

- 柱高为组均值，误差线为 mean ± 样本标准差（n − 1，表单 Adds on 默认
  「mean SD」）；聚合值内联在 `ROWS`，原始 60 行见 data/errorbar-basic-demo.csv；
- NPG 前三色按组序上色（对页面输出图做了像素检查：Ctrl = #E64B35、
  4h = #4DBBD5、24h = #00A087，与 025 复刻 `srplot-errorbar` 同一配色序）；
- X 轴类别顺序钉住数据行序（Ctrl → 4h → 24h，离散轴默认按字母序会重排）；
- 图例在面板上方横排（页面输出图的图例在顶部），轴标签用表单默认 group / value。

与 025 复刻（`srplot-errorbar`，均值折线 ± 误差线）不同：本例是柱状图版本。
数据内联：浏览器编辑器没有磁盘，`plot.py` 必须自包含。
"""

from ggcore.plot import (
    aes,
    geom_col,
    geom_errorbar,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 6 × 6 英寸（页面表单 figure width / height 默认 6.0）。
SIZE = [6, 6]

#: 页面 demo 原始值按组聚合后的均值与 mean ± sd 上下界（sd 取样本标准差 n − 1）。
#: 原始表（每组 20 个重复，共 60 行）见 data/errorbar-basic-demo.csv。
ROWS = [
    ("Ctrl", 10.6050, 6.1052, 15.1048),
    ("4h", 19.7350, 15.3196, 24.1504),
    ("24h", 26.1000, 22.3258, 29.8742),
]

#: 页面表单默认 NPG 配色序，按组序上色（像素检查自页面输出图）。
GROUPS = ["Ctrl", "4h", "24h"]
COLOURS = {"Ctrl": "#E64B35", "4h": "#4DBBD5", "24h": "#00A087"}


def build():
    table = to_column_table(
        {
            "group": [row[0] for row in ROWS],
            "mean": [row[1] for row in ROWS],
            "lower": [row[2] for row in ROWS],
            "upper": [row[3] for row in ROWS],
        }
    )
    p = (
        ggplot(table, aes(x="group", y="mean", ymin="lower", ymax="upper", fill="group"))
        + geom_col(width=0.7)
        + geom_errorbar(width=0.35, linewidth=0.8)
        + scale_fill_manual(values=COLOURS)
        + scale_x_discrete(limits=GROUPS)
        + labs(x="group", y="value")
        + theme_bw()
        + theme(
            **{
                # 页面输出图的图例在面板上方横排；只去次网格。
                "legend.position": "top",
                "panel.grid.minor": element_blank(),
            }
        )
    )
    return {"plot": p, "size": SIZE}