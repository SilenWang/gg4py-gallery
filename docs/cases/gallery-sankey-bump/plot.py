"""桑基图 bump chart：2017–2021 的队伍名次变化（R Graph Gallery「Sankey Bump Chart in R with ggplot2 and ggsankey」复刻）。

源：https://r-graph-gallery.com/web-sankey-diagram-with-highlight.html

原页用 ggsankey 的 `geom_sankey_bump()` 画暑期电影类型的年代分布，并高亮三个
最常见类型。gallery 复刻取同一种「名次随时间变化」的 bump 版式与教学点
（每列一个完整排列、同一条队伍跨年连线），数据换成确定性的六支队伍名次
（内核 `examples/sil1209/sankey.py` 的 `plot_44` 同一条）：Alpha–Zeta 六队
2017–2021 五年的名次（1 = 最好），每一列是一个完整排列。

复刻口径：

- 输入是 24 条 `(source, target, value)` 连接（6 队 × 4 个跨年段，每段 1 单位），
  节点名带年份（`Alpha@2017`）；`layers` 显式把每个节点钉到对应年份列，
  `order="input"` 让输入顺序锁定列内名次（bump 图的语义就是名次）；
- 布局走 `ggcore.layout.sankey.sankey_layout`：节点宽 0.05、列内缝 0.012，
  x 铺 [0.02, 0.98]，y 铺 [0, 0.94]——顶部留出一条「年份」标签槽；
- 画法只走现有图元：流量带 `geom_polygon`（alpha 0.45）、节点 `geom_rect`
  （白边 0.35）、标签 `geom_text`；`coord_fixed()` 锁比例；
- 节点标签是深色粗体字叠在流量带上，按 T3 降级口径做**八向 halo**：8 个
  白色 text 垫底 + 1 个实心字（偏移 0.0018 ≈ 面板单位，口径同内核
  `examples/sil1209/eq_anno.py` 的 plot_113；IR 的 text 节点没有 stroke 字段，
  描边文字只能这样近似）；
- 年份标签放在每列节点中心、y = 0.972 的顶部槽里；
- 原页的悬停高亮交互不实现（gallery 是静态站）。

T3 降级口径：名次排布与 R / ggsankey 不逐点对齐（布局算法不同），只做几何
断言 + 人工视觉签收（SIL-1248 report §4.1）；原页的 genre 高亮 / 计数标签
属于数据侧扩展，不在本复刻范围。
"""

import numpy as np
from ggcore.layout.sankey import sankey_layout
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

#: 2017–2021 六支队伍的名次（1 = 最好）；每一列一个完整排列。
BUMP_YEARS = ("2017", "2018", "2019", "2020", "2021")
BUMP_RANKS = {
    "2017": ("Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta"),
    "2018": ("Beta", "Alpha", "Gamma", "Epsilon", "Delta", "Zeta"),
    "2019": ("Gamma", "Beta", "Alpha", "Epsilon", "Zeta", "Delta"),
    "2020": ("Gamma", "Beta", "Epsilon", "Alpha", "Zeta", "Delta"),
    "2021": ("Beta", "Gamma", "Epsilon", "Alpha", "Delta", "Zeta"),
}

#: 队伍配色（与内核复刻的「44」色板一致）。
PALETTE = {
    "Alpha": "#4C72B0",
    "Beta": "#DD8452",
    "Gamma": "#55A868",
    "Delta": "#C44E52",
    "Epsilon": "#8172B3",
    "Zeta": "#937860",
}

INK = "#2B2B2B"
PAPER = "#FFFFFF"
#: 标签字号（mm，ggplot2 口径）。
FONT = 2.2

#: 7.0 × 4.4 英寸，与内核复刻同幅（五列需要更宽的画布）。
SIZE = [7.0, 4.4]


def _bump_links():
    """同一条队伍跨年连线（每段 1 单位），节点名带年份。"""
    nodes: list[str] = []
    for year in BUMP_YEARS:
        nodes.extend(f"{team}@{year}" for team in BUMP_RANKS[year])
    links: list[tuple[str, str, float]] = []
    for left, right in zip(BUMP_YEARS, BUMP_YEARS[1:]):
        for team in BUMP_RANKS[left]:
            links.append((f"{team}@{left}", f"{team}@{right}", 1.0))
    return nodes, links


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


def _halo_text(plot, frame: dict[str, list], *, size: float, offset: float):
    """八向 halo：8 个白色 text 垫底 + 1 个实心深色粗体字（口径同内核 plot_113）。

    ``offset`` 单位与坐标相同（0.0018 与内核 ``plot_44`` 同值）。
    """
    eight = (
        (-offset, 0.0),
        (offset, 0.0),
        (0.0, -offset),
        (0.0, offset),
        (-offset, -offset),
        (-offset, offset),
        (offset, -offset),
        (offset, offset),
    )
    for nudge_x, nudge_y in eight:
        plot = _text(
            plot, frame, size=size, colour=PAPER, fontface="bold",
            nudge_x=nudge_x, nudge_y=nudge_y,
        )
    return _text(plot, frame, size=size, colour=INK, fontface="bold")


def build():
    # 布局：节点名带年份、layers 钉列、order="input" 锁名次；顶部留年份标签槽。
    nodes, links = _bump_links()
    layers = {
        f"{team}@{year}": index
        for index, year in enumerate(BUMP_YEARS)
        for team in BUMP_RANKS[year]
    }
    result = sankey_layout(
        links,
        nodes=nodes,
        layers=layers,
        labels={f"{team}@{year}": team for year in BUMP_YEARS for team in BUMP_RANKS[year]},
        xlim=(0.02, 0.98),
        ylim=(0.0, 0.94),
        node_width=0.05,
        node_gap=0.012,
        order="input",
    )
    # 流量带按队伍上色（同一队伍跨年同色，形成 bump 的「线条」）。
    team_fills = {
        f"{team}@{year}": PALETTE[team] for year in BUMP_YEARS for team in BUMP_RANKS[year]
    }
    bands = result.layer("bands")
    table = result.table
    plot = (
        ggplot(bands, aes(x="x", y="y", group="group", fill="key"))
        + geom_polygon(colour=PAPER, linewidth=0.0, alpha=0.45)
        + geom_rect(
            data=table,
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="name"),
            inherit_aes=False,
            colour=PAPER,
            linewidth=0.35,
        )
        + scale_fill_manual(values=team_fills)
        + scale_x_continuous(limits=(0.02, 0.98), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 节点标签：深色粗体 + 八向 halo（描边文字的 T3 降级口径）。
    frame = {
        "x": _column(result, "x").tolist(),
        "y": _column(result, "y").tolist(),
        "label": _column(result, "label").tolist(),
    }
    plot = _halo_text(plot, frame, size=FONT - 0.4, offset=0.0018)
    # 顶部年份槽：每列节点中心的年份。
    xmin = _column(result, "xmin")
    xmax = _column(result, "xmax")
    layer_of = _column(result, "layer").astype(int)
    years = {"x": [], "y": [], "label": []}
    for layer, year in enumerate(BUMP_YEARS):
        rows = np.flatnonzero(layer_of == layer)
        years["x"].append(float((xmin[rows].min() + xmax[rows].max()) / 2.0))
        years["y"].append(0.972)
        years["label"].append(year)
    plot = _text(plot, years, size=FONT - 0.1, colour=INK, fontface="bold")
    plot = (
        plot
        + labs(title="Team ranking 2017\u20132021 (sankey bump chart)")
        + theme(**{"plot.title": element_text(size=9.2, face="bold", hjust=0.0)})
    )
    return {"plot": plot, "size": SIZE}