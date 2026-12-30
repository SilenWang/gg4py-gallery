"""冲积图：三线治疗路径的 TYPCURE 式流转（SBIM Graph Gallery「Alluvial diagram」复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/sankey_plot/alluvial_plot.html

原页教学 ggalluvial 的两种冲积图：患者治疗路径（TYPCURE 多阶段）与 M1/M3/M6
响应流转；geom_stratum 画各列层矩形、geom_flow 画 x-spline 冲积分支，
geom_alluvium 可一次画完。页面共 2 张图。gallery 复刻主图的「治疗路径」版式：
三列 = First line / Second line / Third line，类别 = 治疗手段（外科 / 化疗 /
放疗 / 靶向 / 免疫 / 观察），权重列 n 驱动层矩形高度与冲积带粗细。

复刻口径：

- 输入是 48 行「First line / Second line / Third line / n」的列式表，逐值内联
  在 `PATHS`：820 名患者按治疗手段的三阶段流转（一线 4 类 → 二线 4 类 →
  三线 3 类，三列各自守恒 820），离线生成后内联，不用内置数据集；
- 布局走 `ggcore.layout.sankey.alluvial_layout`（纯 numpy：按列分层 + 输入
  顺序锁定列内次序 + 流量带贝塞尔离散），节点宽 0.05、无列内缝，
  `order="input"`；布局 x 铺 [-0.30, 1.18]、y 铺 [0.07, 1.0]；
- 两侧标签槽：画布 x 标度再往外扩到 [-0.42, 1.30]，首列标签放节点左缘外
  （x = xmin - 0.025）、末列放右缘外（x = xmax + 0.025），中间列的类别名
  内嵌进节点（白色粗体）；列名（First line / Second line / Third line）
  放在各列节点中心、画布下沿 y = 0.033；
- 配色在数据侧给同一治疗手段跨列同色（「列名#类别」11 个键，外科 / 化疗 /
  放疗 / 靶向 / 免疫 / 观察六色），即 ggalluvial 里多阶段配色由数据侧给
  类别顺序的口径；
- 画法只走现有图元：流量带 `geom_polygon`（alpha 0.6）、节点 `geom_rect`
  （白边 0.35）、标签 `geom_text`；`coord_fixed()` 锁比例。

T3 降级口径：冲积节点 y 坐标与 ggalluvial 不逐点一致（分层与排序算法不同），
流量带是贝塞尔离散而非 geom_flow 的 x-spline；原页第二张图（M1/M3/M6 响应
流转冲积图）不复刻。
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

#: 48 行三阶段治疗路径（820 名患者，三列各自守恒）：
#: 一线 化疗 290 / 外科 210 / 免疫 170 / 放疗 150 →
#: 二线 化疗 322 / 观察 190 / 免疫 158 / 靶向 150 →
#: 三线 观察 349 / 化疗 240 / 免疫 231。
PATHS = {
    "First line": [
        'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Chemotherapy',
        'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Chemotherapy',
        'Surgery', 'Surgery', 'Surgery', 'Surgery', 'Surgery', 'Surgery',
        'Surgery', 'Surgery', 'Surgery', 'Surgery', 'Surgery', 'Surgery',
        'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Immunotherapy',
        'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Immunotherapy',
        'Radiotherapy', 'Radiotherapy', 'Radiotherapy', 'Radiotherapy', 'Radiotherapy', 'Radiotherapy',
        'Radiotherapy', 'Radiotherapy', 'Radiotherapy', 'Radiotherapy', 'Radiotherapy', 'Radiotherapy',
    ],
    "Second line": [
        'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Targeted therapy', 'Targeted therapy', 'Targeted therapy',
        'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Observation', 'Observation', 'Observation',
        'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Targeted therapy', 'Targeted therapy', 'Targeted therapy',
        'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Observation', 'Observation', 'Observation',
        'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Targeted therapy', 'Targeted therapy', 'Targeted therapy',
        'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Observation', 'Observation', 'Observation',
        'Chemotherapy', 'Chemotherapy', 'Chemotherapy', 'Targeted therapy', 'Targeted therapy', 'Targeted therapy',
        'Immunotherapy', 'Immunotherapy', 'Immunotherapy', 'Observation', 'Observation', 'Observation',
    ],
    "Third line": [
        'Chemotherapy', 'Immunotherapy', 'Observation', 'Chemotherapy', 'Immunotherapy', 'Observation',
        'Chemotherapy', 'Immunotherapy', 'Observation', 'Chemotherapy', 'Immunotherapy', 'Observation',
        'Chemotherapy', 'Immunotherapy', 'Observation', 'Chemotherapy', 'Immunotherapy', 'Observation',
        'Chemotherapy', 'Immunotherapy', 'Observation', 'Chemotherapy', 'Immunotherapy', 'Observation',
        'Chemotherapy', 'Immunotherapy', 'Observation', 'Chemotherapy', 'Immunotherapy', 'Observation',
        'Chemotherapy', 'Immunotherapy', 'Observation', 'Chemotherapy', 'Immunotherapy', 'Observation',
        'Chemotherapy', 'Immunotherapy', 'Observation', 'Chemotherapy', 'Immunotherapy', 'Observation',
        'Chemotherapy', 'Immunotherapy', 'Observation', 'Chemotherapy', 'Immunotherapy', 'Observation',
    ],
    "n": [
        62.0, 29.0, 39.0, 20.0, 26.0, 24.0,
        7.0, 25.0, 12.0, 4.0, 4.0, 38.0,
        48.0, 22.0, 30.0, 9.0, 11.0, 10.0,
        3.0, 9.0, 4.0, 6.0, 5.0, 53.0,
        14.0, 7.0, 9.0, 7.0, 9.0, 8.0,
        13.0, 43.0, 22.0, 3.0, 3.0, 32.0,
        30.0, 14.0, 18.0, 7.0, 10.0, 9.0,
        3.0, 11.0, 6.0, 4.0, 3.0, 35.0,
    ],
}

#: 11 个节点的配色（「列名#类别」）：同一治疗手段跨列同色。
PALETTE = {
    "First line#Chemotherapy": "#DD8452",
    "First line#Surgery": "#4C72B0",
    "First line#Immunotherapy": "#8172B3",
    "First line#Radiotherapy": "#55A868",
    "Second line#Chemotherapy": "#DD8452",
    "Second line#Targeted therapy": "#C44E52",
    "Second line#Immunotherapy": "#8172B3",
    "Second line#Observation": "#937860",
    "Third line#Chemotherapy": "#DD8452",
    "Third line#Immunotherapy": "#8172B3",
    "Third line#Observation": "#937860",
}

INK = "#2B2B2B"
PAPER = "#FFFFFF"
#: 标签字号（mm，ggplot2 口径）。
FONT = 2.2

#: 5.4 × 4.0 英寸，与冲积复刻（srplot-alluvial）同幅。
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
        PATHS,
        ["First line", "Second line", "Third line"],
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
    for layer, name in enumerate(("First line", "Second line", "Third line")):
        rows = np.flatnonzero(layer_of == layer)
        axis["x"].append(float((xmin[rows].min() + xmax[rows].max()) / 2.0))
        axis["y"].append(0.033)
        axis["label"].append(name)
    plot = _text(plot, axis, size=FONT - 0.2, colour=INK, fontface="bold", vjust=0.5)
    plot = (
        plot
        + labs(title="Patient treatment paths across three lines of therapy (alluvial)")
        + theme(**{"plot.title": element_text(size=9.2, face="bold", hjust=0.0)})
    )
    return {"plot": plot, "size": SIZE}