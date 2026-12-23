"""平行坐标图：6 个车型 × 5 个数值轴（R Graph Gallery「Parallel coordinates chart with ggplot2」复刻）。

源：https://r-graph-gallery.com/web-lemurs-parallel-plot.html

原页用 ggrepel 的 ``geom_text_repel()`` 在 2 轴（性别）的狐猴最大年龄平行坐标
图上自动摆放物种标签。本例复刻「平行坐标 + 每根轴独立归一化 + 右端标签自动
避让」的教学点；数据与避让算法都换成内核的确定性实现。

口径（SIL-1248 seq 110，B3-LABEL/TEXTPATH，T3）：

- 平行坐标不是内核的独立 layout：每根轴把原始值按 ``[min, max]`` 归一化到
  ``[0, 1]``，再用 ``geom_line`` / ``geom_point`` 按车型连线；轴本身用
  ``geom_segment`` 竖线画出（与内核证据 examples/sil1209/layout_label.py 的
  ``plot_110()`` 同构，render+check 通过）；
- 右端车型标签的避让走内核 ``ggcore.layout.label.repel_labels()``：8 方向 ×
  24 环贪心候选 + 成对排斥松弛，确定性（无随机扰动）；ggrepel 的位置本身随
  迭代 / 随机扰动变化，不逐值对拍，验收是「bbox 两两不重叠 + 1 pt 余量」
  （内核 tests/test_layout_label.py）；
- 面板几何不是估的：先构建不含标签层的基础图，用 ``plot_layout()`` 拿面板的
  物理尺寸与含 expand 的范围，再在真实版面坐标里做避让；基础图用
  ``coord_cartesian()`` 锁死范围，加标签不会改变面板几何；
- 引线（``geom_segment``）只为真正移开的标签画；
- 原页的狐猴数据（2 轴）不复刻，改用内核证据的 1974 年 Motor Trend 车型
  6 车 × 5 轴（price / mpg / cyl / hp / wt）；原页的自定义字体 / 背景色 /
  图例不复刻，主题用 ``theme_void()`` 并隐藏图例。
- 布局在 ``build()`` 里跑：浏览器与构建期用同一份度量表
  （``ggcore.metrics.fallback.default_metrics()``），同一段文字在两端量出同
  一个数，IR 逐字节一致。
"""

from gg4py.datasets import load_dataset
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
LABEL_SIZE_PT = 7.6
_PT_PER_MM = 72.0 / 25.4

#: 标签 bbox 之间的最小间隙（验收门槛 1 pt）。
MARGIN_PT = 1.0

#: 平行坐标的 5 根轴（与内核证据 examples/sil1209/layout_label.py 同序）。
AXES = ("price", "mpg", "cyl", "hp", "wt")

#: 6 个车型的 price（不是 mtcars 列，保留原值）与显示顺序；其余 4 列从
#: `ggio.datasets.load_dataset("mtcars")` 取数。
PRICES = {
    "Toyota Corolla": 3.5,
    "Cadillac Fleetwood": 21.5,
    "Camaro Z28": 13.9,
    "Honda Civic": 9.4,
    "Merc 230": 10.4,
    "Lincoln Continental": 22.4,
}


def _parallel_rows() -> dict[str, list[float]]:
    """`price / mpg / cyl / hp / wt` 五轴（mpg / cyl / hp / wt 来自 mtcars）。"""
    mtcars = load_dataset("mtcars")
    index = {str(model): i for i, model in enumerate(mtcars.column("model").values)}
    mpg = mtcars.column("mpg").values
    cyl = mtcars.column("cyl").values
    hp = mtcars.column("hp").values
    wt = mtcars.column("wt").values
    return {
        name: [
            price,
            float(mpg[index[name]]),
            float(cyl[index[name]]),
            float(hp[index[name]]),
            float(wt[index[name]]),
        ]
        for name, price in PRICES.items()
    }


#: 车型配色（内核证据 CARS_COLOURS 的前 6 色，同源）。
CARS_COLOURS = (
    "#4C72B0",
    "#DD8452",
    "#55A868",
    "#C44E52",
    "#8172B3",
    "#937860",
)


def build():
    metrics = default_metrics()
    parallel_rows = _parallel_rows()
    names = list(parallel_rows)
    raw = [parallel_rows[name] for name in names]
    # 每根轴按 [min, max] 归一化到 [0, 1]：平行坐标的标准做法，量纲不同的
    # 列才能画在同一张图上；常数列的 span 兜底为 1（与内核证据一致）。
    low = [min(column) for column in zip(*raw, strict=True)]
    high = [max(column) for column in zip(*raw, strict=True)]
    span = [hi - lo if hi - lo > 0.0 else 1.0 for lo, hi in zip(low, high, strict=True)]
    normalised = [
        [(value - lo) / sp for value, lo, sp in zip(row, low, span, strict=True)] for row in raw
    ]
    axis_x = [float(index) for index in range(len(AXES))]

    rows: dict[str, list] = {"axis": [], "value": [], "name": []}
    for name, series in zip(names, normalised, strict=True):
        rows["axis"].extend(axis_x)
        rows["value"].extend(series)
        rows["name"].extend([name] * len(axis_x))
    table = to_column_table(rows)
    axis_table = to_column_table(
        {
            "x": axis_x,
            "ymin": [0.0] * len(axis_x),
            "ymax": [1.0] * len(axis_x),
            "label": list(AXES),
        }
    )
    base = (
        ggplot(table, aes(x="axis", y="value", group="name", colour="name"))
        + geom_line(linewidth=0.9, alpha=0.9)
        + geom_point(size=1.2)
        + geom_segment(
            data=axis_table,
            mapping=aes(x="x", y="ymin", xend="x", yend="ymax"),
            colour="#BDBDBD",
            linewidth=0.6,
            inherit_aes=False,
        )
        + scale_colour_manual(values=dict(zip(names, CARS_COLOURS, strict=False)), name="model")
        + coord_cartesian(xlim=(-0.55, len(AXES) - 0.05), ylim=(-0.08, 1.08))
        + theme_void()
        + theme(**{"legend.position": "none"})
        + PLOT_MARGIN
        + labs(title="Parallel coordinates chart with ggplot2")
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
    # 标签锚在每条折线的右端（最后一根轴）；障碍是这些端点本身，
    # 标签让开彼此、也让开折线端点。
    end_x = [float(axis_x[-1])] * len(names)
    end_y = [float(series[-1]) for series in normalised]
    result = repel_labels(
        end_x,
        end_y,
        names,
        panel=panel,
        panel_size_pt=panel_size_pt,
        size_pt=LABEL_SIZE_PT,
        margin_pt=MARGIN_PT,
        point_padding_pt=1.4,
        step_pt=3.0,
        obstacles=(end_x, end_y, 0.9),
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
