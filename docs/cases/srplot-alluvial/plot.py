"""冲积图：Titanic 乘员的 Class × Sex × Survived 三列流向（SRplot「Alluvial plot」复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_alluvial_plot_017_en

SRplot 的冲积图页（微生信，页面不公开源码）教学的是「多列从属关系 → 冲积图」
这一种输入：页面示例用 ceRNA 的 circRNA–miRNA–mRNA 三列网络。gallery 复刻取
同一种三列加权流向版式，数据换成确定性的公开数据集（内核
`examples/sil1209/sankey.py` 的 `plot_120` 同一条）：R `datasets::Titanic`
的 16 个组合（Class 4 类 × Sex 2 类 × Survived 2 类，总人数 2201），
三列节点之间按人数成带。

复刻口径：

- 输入是 16 行「Class / Sex / Survived / n」的列式表，逐值内联在 `TITANIC`；
  权重列 `n` 驱动节点高度与流量带粗细；
- 布局走 `ggcore.layout.sankey.alluvial_layout`（纯 numpy：按列分层 + 输入
  顺序锁定列内次序 + 流量带贝塞尔离散），节点宽 0.05、无列内缝，
  `order="input"`；布局 x 铺 [-0.30, 1.18]、y 铺 [0.07, 1.0]；
- 两侧标签槽：画布 x 标度再往外扩到 [-0.42, 1.30]，首列标签放节点左缘外
  （x = xmin - 0.025）、末列放右缘外（x = xmax + 0.025），中间列的类别名
  内嵌进节点（白色粗体）；
- 列名（Class / Sex / Survived）放在各列节点中心、画布下沿 y = 0.033；
- 画法只走现有图元：流量带 `geom_polygon`（alpha 0.6）、节点 `geom_rect`
  （白边 0.35）、标签 `geom_text`；`coord_fixed()` 锁比例；
- 配色按「列名#类别」给 8 个节点上色（与内核复刻的「120」色板一致）。

T3 降级口径：冲积节点 y 坐标与 SRplot / R 不逐点对齐（分层与排序算法不同），
只做几何断言 + 人工视觉签收（SIL-1248 report §4.1）；原页的 ceRNA 语义属于
数据侧（任意三列网络都可进同一布局），本复刻用 Titanic 演示同一版式。
"""

import numpy as np
from ggcore.layout.sankey import alluvial_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import element_text, theme
from ggio.frame import to_column_table

#: R `datasets::Titanic` 的 16 个组合（总人数 2201）：Class × Sex × Survived。
TITANIC = {
    "Class": [
        "1st",
        "1st",
        "1st",
        "1st",
        "2nd",
        "2nd",
        "2nd",
        "2nd",
        "3rd",
        "3rd",
        "3rd",
        "3rd",
        "Crew",
        "Crew",
        "Crew",
        "Crew",
    ],
    "Sex": ["Male", "Male", "Female", "Female"] * 4,
    "Survived": ["No", "Yes", "No", "Yes"] * 4,
    "n": [
        118.0,
        62.0,
        4.0,
        141.0,
        154.0,
        25.0,
        13.0,
        93.0,
        422.0,
        88.0,
        106.0,
        90.0,
        670.0,
        192.0,
        3.0,
        20.0,
    ],
}

#: 8 个节点的配色（「列名#类别」，与内核复刻的「120」色板一致）。
PALETTE = {
    "Class#1st": "#4C72B0",
    "Class#2nd": "#DD8452",
    "Class#3rd": "#55A868",
    "Class#Crew": "#C44E52",
    "Sex#Male": "#8172B3",
    "Sex#Female": "#DA8BC3",
    "Survived#No": "#937860",
    "Survived#Yes": "#CCB974",
}

INK = "#2B2B2B"
PAPER = "#FFFFFF"
#: 标签字号（mm，ggplot2 口径）。
FONT = 2.2

#: 5.4 × 4.0 英寸，与内核复刻同幅。
SIZE = [5.4, 4.0]


def _column(result, name: str) -> np.ndarray:
    return np.asarray(result.table.column(name).values)


def _text(plot, frame: dict[str, list], **kwargs):
    """在底图上加一层文本；空 frame 直接返回原图。"""
    if not frame["x"]:
        return plot
    return plot + geom_text(
        data=to_column_table(frame),
        mapping=aes(x="x", y="y", label="label"),
        inherit_aes=False,
        **kwargs,
    )


def build():
    # 布局：三列按输入顺序锁定次序；两侧各留一段标签槽（布局内缩、标度外扩）。
    result = alluvial_layout(
        TITANIC,
        ["Class", "Sex", "Survived"],
        weight="n",
        xlim=(-0.30, 1.18),
        ylim=(0.07, 1.0),
        node_width=0.05,
        node_gap=0.0,
        order="input",
    )
    bands = result.layer("bands")
    table = result.table
    # 底图：流量带（fill 按「列名#类别」上色）+ 节点矩形。
    plot = (
        ggplot(bands, aes(x="x", y="y", group="group", fill="key"))
        + geom_polygon(colour=PAPER, linewidth=0.0, alpha=0.6)
        + geom_rect(
            data=table,
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="name"),
            inherit_aes=False,
            colour=PAPER,
            linewidth=0.35,
        )
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(-0.42, 1.30), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 两端列的标签放到画布外侧（那里没有流量带）；中间列的类别名内嵌进节点。
    xmin = _column(result, "xmin")
    xmax = _column(result, "xmax")
    y = _column(result, "y")
    layer_of = _column(result, "layer").astype(int)
    labels = _column(result, "label").tolist()
    left = {"x": [], "y": [], "label": []}
    right = {"x": [], "y": [], "label": []}
    for row in range(table.nrows):
        if layer_of[row] == 0:
            left["x"].append(float(xmin[row]) - 0.025)
            left["y"].append(float(y[row]))
            left["label"].append(str(labels[row]))
        elif layer_of[row] == 2:
            right["x"].append(float(xmax[row]) + 0.025)
            right["y"].append(float(y[row]))
            right["label"].append(str(labels[row]))
    for frame in (left, right):
        plot = _text(plot, frame, size=FONT - 0.2, colour=INK)
    middle = {
        "x": _column(result, "x")[layer_of == 1].tolist(),
        "y": y[layer_of == 1].tolist(),
        "label": [labels[row] for row in range(table.nrows) if layer_of[row] == 1],
    }
    plot = _text(plot, middle, size=FONT - 0.5, colour=PAPER, fontface="bold")
    # 列名：各列节点中心、画布下沿。
    axis = {"x": [], "y": [], "label": []}
    for layer, name in enumerate(("Class", "Sex", "Survived")):
        rows = np.flatnonzero(layer_of == layer)
        axis["x"].append(float((xmin[rows].min() + xmax[rows].max()) / 2.0))
        axis["y"].append(0.033)
        axis["label"].append(name)
    plot = _text(plot, axis, size=FONT - 0.2, colour=INK, fontface="bold", vjust=0.5)
    plot = (
        plot
        + labs(title="Titanic survivors by class and sex (alluvial)")
        + theme(**{"plot.title": element_text(size=9.2, face="bold", hjust=0.0)})
    )
    return {"plot": plot, "size": SIZE}