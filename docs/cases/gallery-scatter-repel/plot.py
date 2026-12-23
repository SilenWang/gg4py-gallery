"""散点图 + 自动避让标签：16 个车名（R Graph Gallery「Scatterplot with automatic text repel」复刻）。

源：https://r-graph-gallery.com/web-scatterplot-and-ggrepel.html

原页用 ggrepel 的 ``geom_text_repel()`` 在 palmerpenguins 散点上画随机名字，
让重叠的标签自动让开彼此、让开数据点与画布边缘。本例复刻「标签自动避让」的
教学点；数据与避让算法都换成内核的确定性实现。

口径（SIL-1248 seq 2，B3-LABEL-AVOID，T3）：

- 标签避让走内核 ``ggcore.layout.label.repel_labels()``：8 方向 × 24 环的贪心
  候选 + 成对排斥松弛，确定性（无随机扰动）；ggrepel 的位置本身随迭代 / 随机
  扰动变化，不逐值对拍，验收是「bbox 两两不重叠 + 1 pt 余量」（内核
  tests/test_layout_label.py、examples/sil1209/layout_label.py 的 ``plot_2()``
  ``--check``，受管字体环境 render+check 通过）；
- 面板几何不是估的：先构建不含标签层的基础图，用 ``plot_layout()`` 拿面板的
  物理尺寸与含 expand 的范围，再在真实版面坐标里做避让；标签层只画在面板内部，
  基础图又用 ``coord_cartesian()`` 锁死范围，所以加标签不会改变面板几何；
- 引线（``geom_segment``）只为真正移开的标签画；
- 原页的随机名字（randomNames）换成 1974 年 Motor Trend 车型的 16 个车名
  （mpg / wt，全文见 data/cars.csv，与内核证据逐值一致）；
- 布局在 ``build()`` 里跑：浏览器与构建期用同一份度量表
  （``ggcore.metrics.fallback.default_metrics()``），同一段文字在两端量出同一
  个数，IR 逐字节一致。
"""

from gg4py.datasets import load_dataset
from ggcore.build import build_plot
from ggcore.geom.scene import plot_layout
from ggcore.layout import repel_labels
from ggcore.metrics.fallback import default_metrics
from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸，与内核复刻同幅。
SIZE = [4.0, 3.0]

#: 页面四边留 4 pt：标签 bbox 允许贴到面板边，页面本身要留出抗锯齿 / 字形外沿的余量。
PLOT_MARGIN = theme(**{"plot.margin": margin(4, 4, 4, 4)})

#: 标签字号（pt）；``geom_text(size=)`` 的单位是 mm，这里统一换算。
LABEL_SIZE_PT = 8.5
_PT_PER_MM = 72.0 / 25.4

#: 标签 bbox 之间的最小间隙（验收门槛 1 pt）。
MARGIN_PT = 1.0

#: 1974 年 Motor Trend 车型的 16 行顺序（数值从 `load_dataset("mtcars")` 取）。
CARS_ORDER = (
    "Toyota Corolla",
    "Fiat 128",
    "Honda Civic",
    "Lotus Europa",
    "Fiat X1-9",
    "Porsche 914-2",
    "Merc 240D",
    "Datsun 710",
    "Merc 230",
    "Toyota Corona",
    "Hornet 4 Drive",
    "Valiant",
    "Chrysler Imperial",
    "Camaro Z28",
    "Cadillac Fleetwood",
    "Lincoln Continental",
)


def _cars_table():
    mtcars = load_dataset("mtcars")
    rows = {
        str(model): (float(mpg), float(wt))
        for model, mpg, wt in zip(
            mtcars.column("model").values,
            mtcars.column("mpg").values,
            mtcars.column("wt").values,
            strict=True,
        )
    }
    return to_column_table(
        {
            "model": list(CARS_ORDER),
            "mpg": [rows[name][0] for name in CARS_ORDER],
            "wt": [rows[name][1] for name in CARS_ORDER],
        }
    )


def build():
    metrics = default_metrics()
    table = _cars_table()
    base = (
        ggplot(table, aes(x="wt", y="mpg"))
        + geom_point(size=2.2, colour="#4C72B0", alpha=0.85)
        + coord_cartesian(xlim=(1.3, 5.7), ylim=(9.0, 35.5))
        + theme_void()
        + PLOT_MARGIN
        + labs(title="Scatterplot with automatic text repel")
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
    result = repel_labels(
        table.column("wt").values,
        table.column("mpg").values,
        table.column("model").values,
        panel=panel,
        panel_size_pt=panel_size_pt,
        size_pt=LABEL_SIZE_PT,
        margin_pt=MARGIN_PT,
        point_padding_pt=2.2,
        step_pt=4.5,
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
