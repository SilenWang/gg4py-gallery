"""折线图 + 线尾自动避让标签：四条序列的末端国名（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-line-chart-with-labels-at-end-of-line.html

原页（Cédric Scherer 的 Big Mac Index 教学）用 ggrepel 的 ``geom_text_repel()``
把国名贴在每条折线的末端——「线尾标签」是折线图最易读的一种标注；原页还用
ggtext 的 ``element_markdown()`` 做富文本副标题。本例复刻「线尾标签」的教学点；
数据与避让算法都换成内核的确定性实现。

口径（SIL-1248 seq 17，B3-LABEL/TEXTPATH，T3）：

- 标签避让走内核 ``ggcore.layout.label.repel_labels()``：8 方向 × 24 环的贪心
  候选 + 成对排斥松弛，确定性（无随机扰动）；ggrepel 的位置本身随迭代 / 随机
  扰动变化，不逐值对拍，验收是「bbox 两两不重叠 + 1 pt 余量」（内核
  tests/test_layout_label.py）；
- 富文本降级（report §4.1）：原页的 ggtext markdown 富文本副标题压平为纯文本
  标题，线尾标签本身即纯文本，无额外降级；
- 面板几何不是估的：先构建不含标签层的基础图，用 ``plot_layout()`` 拿面板的
  物理尺寸与含 expand 的范围，再在真实版面坐标里做避让；标签层只画在面板内部，
  基础图又用 ``coord_cartesian()`` 锁死范围，所以加标签不会改变面板几何；
- 标签锚在每条线末端右侧 0.35 个数据单位处，末端点本身作为障碍物让标签让开；
  引线（``geom_segment``）只为真正移开的标签画；
- 图例在量面板几何之前关掉：线尾标签已承担「哪条线是谁」的说明，留着图例会占走
  右侧宽度、面板变窄，布局坐标会落不到最终图上；
- 四条序列为手写常量（2018–2023，与内核证据 examples/sil1209/layout_label.py 的
  LINE_YEARS / LINE_SERIES 逐值一致；全文见 data/series.csv）；
- 布局在 ``build()`` 里跑：浏览器与构建期用同一份度量表
  （``ggcore.metrics.fallback.default_metrics()``），同一段文字在两端量出同一
  个数，IR 逐字节一致。
"""

from ggcore.build import build_plot
from ggcore.geom.scene import plot_layout
from ggcore.layout import repel_labels
from ggcore.metrics.fallback import default_metrics
from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_colour_manual,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸，与内核复刻同幅。
SIZE = [4.0, 3.0]

#: 页面四边留 4 pt：标签 bbox 允许贴到面板边，页面本身要留出抗锯齿 / 字形外沿的余量。
PLOT_MARGIN = theme(**{"plot.margin": margin(4, 4, 4, 4)})

#: 标签字号（pt）；``geom_text(size=)`` 的单位是 mm，这里统一换算。
LABEL_SIZE_PT = 8.3
_PT_PER_MM = 72.0 / 25.4

#: 标签 bbox 之间的最小间隙（验收门槛 1 pt）。
MARGIN_PT = 1.0

#: 折线图的四条序列（2018–2023，手写常量，与内核证据 examples/sil1209/layout_label.py
#: 的 LINE_YEARS / LINE_SERIES 逐值一致；全文见 data/series.csv）。
LINE_YEARS = [2018, 2019, 2020, 2021, 2022, 2023]
LINE_SERIES = {
    "North": [12.4, 13.1, 10.8, 14.2, 15.9, 16.4],
    "South": [8.1, 8.6, 7.2, 9.4, 10.1, 10.8],
    "East": [5.6, 6.2, 5.1, 6.8, 7.4, 8.2],
    "West": [3.1, 3.4, 2.9, 4.0, 4.6, 5.3],
}

#: 序列配色（与内核证据 CARS_COLOURS 前四色逐值一致）。
SERIES_COLOURS = {
    "North": "#4C72B0",
    "South": "#DD8452",
    "East": "#55A868",
    "West": "#C44E52",
}


def build():
    metrics = default_metrics()
    rows = {"year": [], "value": [], "series": []}
    for name, values in LINE_SERIES.items():
        for year, value in zip(LINE_YEARS, values, strict=True):
            rows["year"].append(float(year))
            rows["value"].append(float(value))
            rows["series"].append(name)
    table = to_column_table(rows)
    base = (
        ggplot(table, aes(x="year", y="value", colour="series", group="series"))
        + geom_line(linewidth=1.0)
        + geom_point(size=1.4)
        + scale_colour_manual(values=SERIES_COLOURS, name="series")
        + coord_cartesian(xlim=(2017.6, 2024.2), ylim=(2.0, 17.6))
        + theme_void()
        # 图例必须在量面板几何之前关掉：线尾标签已承担说明职责，留着图例会占走
        # 右侧宽度，面板变窄，布局坐标会落不到最终图上。
        + theme(**{"legend.position": "none"})
        + PLOT_MARGIN
        + labs(title="Line chart with labels at end of lines")
    )
    # 真实面板几何：不含标签层的基础图决定面板的物理尺寸与含 expand 的范围；
    # 标签层只画在面板内部，加标签不会改变它。
    built = build_plot(base)
    layout = plot_layout(built, width_in=SIZE[0], height_in=SIZE[1], metrics=metrics)
    first = built.panels[0]
    box = layout.panel_boxes[first.panel]
    panel = (
        float(first.panel_params.x_range[0]),
        float(first.panel_params.x_range[1]),
        float(first.panel_params.y_range[0]),
        float(first.panel_params.y_range[1]),
    )
    panel_size_pt = (box.width_cm / 2.54 * 72.0, box.height_cm / 2.54 * 72.0)
    # 标签锚在每条线末端右侧 0.35 个数据单位处；末端点本身作为障碍物。
    last_year = float(LINE_YEARS[-1])
    x = [last_year + 0.35] * len(LINE_SERIES)
    y = [float(values[-1]) for values in LINE_SERIES.values()]
    result = repel_labels(
        x,
        y,
        list(LINE_SERIES),
        panel=panel,
        panel_size_pt=panel_size_pt,
        size_pt=LABEL_SIZE_PT,
        margin_pt=MARGIN_PT,
        point_padding_pt=1.6,
        step_pt=3.0,
        obstacles=(
            [last_year] * len(LINE_SERIES),
            y,
            1.0,
        ),
        metrics=metrics,
    )
    plot = base + geom_text(
        data=result.table,
        mapping=aes(x="x", y="y", label="label"),
        size=LABEL_SIZE_PT / _PT_PER_MM,
        colour="#222222",
        inherit_aes=False,
    )
    # 引线只为真正移开的标签画。
    leaders = result.layers.get("leaders")
    if leaders is not None and leaders.nrows:
        plot = plot + geom_segment(
            data=leaders,
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour="#9A9A9A",
            linewidth=0.45,
            inherit_aes=False,
        )
    return {"plot": plot, "size": SIZE}