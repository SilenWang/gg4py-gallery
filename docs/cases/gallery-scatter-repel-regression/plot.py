"""散点图 + 二次回归拟合 + 残差最大 8 点的自动避让标签（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-scatterplot-corruption-and-human-development.html
原页用 cowplot + ggrepel 在「corruption perception / human development」散点上
叠回归拟合线，并用 geom_text_repel() 自动摆开标签；本例复刻「回归拟合 +
标签自动避让」的教学点，数据换成内核证据的 1974 年 Motor Trend 车型
（mpg / wt），统计与避让都换成内核的确定性实现。

口径（SIL-1248 seq 3，B3-LABEL-AVOID，T3）：复刻走内核证据
examples/sil1209/layout_label.py 的 plot_3()（render+check 通过，7 例之一；
受管字体环境）：

- 回归拟合不是估的：numpy.polyfit 二次拟合在 build() 里算（确定性），
  拟合线按 64 点网格画 geom_line；
- 标签避让走内核 ggcore.layout.label.repel_labels()：只标残差绝对值最大的
  8 个点（与原例「只标离群车」的意图一致），障碍 = 全部 16 个数据点
  （半径 1.2 pt），8 方向 × 24 环贪心候选 + 成对排斥松弛，确定性
  （无随机扰动）；ggrepel 的位置本身随迭代 / 随机扰动变化，不逐值对拍，
  验收是「bbox 两两不重叠 + 1 pt 余量」（内核 tests/test_layout_label.py）；
- 面板几何不是估的：先构建不含标签层的基础图，用 plot_layout() 拿面板的
  物理尺寸与含 expand 的范围，再在真实版面坐标里做避让；标签层只画在面板
  内部，基础图又用 coord_cartesian() 锁死范围，所以加标签不会改变面板几何；
- 引线（geom_segment）只为真正移开的标签画；
- 原页的 CPI / HDI 数据换成 1974 年 Motor Trend 车型的 16 个车名
  （mpg / wt，全文见 data/cars.csv，与内核证据逐值一致）。

布局在 build() 里跑：浏览器与构建期用同一份度量表
（ggcore.metrics.fallback.default_metrics()），同一段文字在两端量出同一
个数，IR 逐字节一致。
"""

import numpy as np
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
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸，与内核证据同幅。
SIZE = [4.0, 3.0]

#: 页面四边留 4 pt：标签 bbox 允许贴到面板边，页面本身要留出抗锯齿 / 字形外沿的余量。
PLOT_MARGIN = theme(**{"plot.margin": margin(4, 4, 4, 4)})

#: 标签字号（pt）；``geom_text(size=)`` 的单位是 mm，这里统一换算。
LABEL_SIZE_PT = 8.5
_PT_PER_MM = 72.0 / 25.4

#: 标签 bbox 之间的最小间隙（验收门槛 1 pt）。
MARGIN_PT = 1.0

#: 只标残差绝对值最大的 8 个点（与内核证据 plot_3 同口径）。
CHOSEN_COUNT = 8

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
    wt = np.asarray(table.column("wt").values, dtype=np.float64)
    mpg = np.asarray(table.column("mpg").values, dtype=np.float64)
    # 二次回归拟合：polyfit 在 build() 里算（确定性），64 点网格画拟合线。
    grid = np.linspace(1.3, 5.7, 64)
    fit = np.polyval(np.polyfit(wt, mpg, 2), grid)
    base = (
        ggplot(table, aes(x="wt", y="mpg"))
        + geom_point(size=2.0, colour="#8C8C8C", alpha=0.8)
        + geom_line(
            data=to_column_table({"wt": grid, "mpg": fit, "fit": ["quadratic"] * grid.size}),
            mapping=aes(x="wt", y="mpg", group="fit"),
            colour="#C44E52",
            linewidth=1.1,
            inherit_aes=False,
        )
        + coord_cartesian(xlim=(1.3, 5.7), ylim=(9.0, 35.5))
        + theme_void()
        + PLOT_MARGIN
        + labs(title="Scatterplot with regression fit and text repel")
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
    # 只标残差最大的 8 个点，和原例「只标离群车」的意图一致；
    # 障碍 = 全部 16 个数据点（半径 1.2 pt），标签不压数据点。
    residual = mpg - np.polyval(np.polyfit(wt, mpg, 2), wt)
    chosen = np.argsort(-np.abs(residual))[:CHOSEN_COUNT]
    result = repel_labels(
        wt[chosen],
        mpg[chosen],
        table.column("model").values[chosen],
        panel=panel,
        panel_size_pt=panel_size_pt,
        size_pt=LABEL_SIZE_PT,
        margin_pt=MARGIN_PT,
        point_padding_pt=2.2,
        step_pt=4.5,
        obstacles=(wt, mpg, 1.2),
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
