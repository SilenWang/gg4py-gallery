"""散点图 + 趋势线，标签沿线：沿路径文字（R Graph Gallery #362 复刻）。

源：https://r-graph-gallery.com/362-scatter-plot-with-trend-line-and-labels.html

原页用 geomtextpath 的 ``geom_labelsmooth()`` 把标签贴在趋势线上（iris 示例，
单条线性趋势）。本例复刻「标签骑在趋势线上」的教学点，按内核证据画线性 + 二次
两条趋势线，各带一条沿路径的标签。

口径（SIL-1248 seq 1，B3-TEXTPATH，T3）：

- 沿路径文字走内核 ``ggcore.layout.textpath.textpath_layout()``：数据坐标折线按
  0.25 pt 加密，逐 glyph 按弧长排字，切线角写进 IR 的 ``text.angle``；glyph
  锚点的弧长反演误差 ~1e−14 pt（验收门槛 0.5 pt，内核
  tests/test_layout_textpath.py）；geomtextpath 的观感不逐值对拍；
- 两条标签各沿自己的路径垂直偏移 +0.62 / −0.62 × 字高：红线（linear）的标签在
  线上方、绿线（quadratic）的标签在线下方，各让出半个多字高，互不压线；
- 原页是单条 lm 趋势 + theme_bw；本例按内核证据
  examples/sil1209/layout_label.py 的 ``plot_1()``（render+check 通过）：数据为
  1974 年 Motor Trend 车型的 mpg / wt（全文见 data/cars.csv），theme_void +
  页面四边 4 pt 留白，趋势系数由 ``numpy.polyfit`` 在 ``build()`` 里算（确定性，
  浏览器与构建期同一结果）；
- 布局在 ``build()`` 里跑：浏览器与构建期用同一份度量表
  （``ggcore.metrics.fallback.default_metrics()``），同一段文字在两端量出同一
  个数，IR 逐字节一致。
"""

import numpy as np
from gg4py.datasets import load_dataset
from ggcore.build import build_plot
from ggcore.geom.scene import plot_layout
from ggcore.layout import textpath_layout
from ggcore.metrics.fallback import default_metrics
from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_line,
    geom_point,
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
LABEL_SIZE_PT = 9.07
_PT_PER_MM = 72.0 / 25.4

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


def _polyfit(x, y, degree):
    """最小二乘的确定性实现（正规方程 + 高斯消元，纯 Python float）。

    `np.polyfit` 走 LAPACK，CPython 的 numpy 2.5 与 Pyodide 的 numpy 2.4 在
    末位浮点上可能不同；IR 是逐字节验收，所以这里不用 LAPACK。
    """
    matrix = [
        [sum(xi ** (i + j) for xi in x) for j in range(degree + 1)]
        + [sum(yi * xi**i for xi, yi in zip(x, y, strict=True))]
        for i in range(degree + 1)
    ]
    for col in range(degree + 1):
        pivot = max(range(col, degree + 1), key=lambda row: abs(matrix[row][col]))
        matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
        scale = matrix[col][col]
        matrix[col] = [value / scale for value in matrix[col]]
        for row in range(degree + 1):
            if row == col:
                continue
            factor = matrix[row][col]
            matrix[row] = [a - factor * b for a, b in zip(matrix[row], matrix[col], strict=True)]
    return [matrix[row][-1] for row in range(degree + 1)]


def build():
    metrics = default_metrics()
    table = _cars_table()
    mpg = np.asarray(table.column("mpg").values, dtype=np.float64)
    wt = np.asarray(table.column("wt").values, dtype=np.float64)
    # 趋势线：线性 + 二次拟合（确定性；浏览器与构建期同一结果）。
    grid = np.linspace(1.4, 5.6, 48)
    linear = _polyfit(list(wt), list(mpg), 1)
    quadratic = _polyfit(list(wt), list(mpg), 2)
    # 跨 CPython / Pyodide 的 numpy 版本 LAPACK 路径不同：把拟合值量化到 1e-6 再
    # 进 IR，既保留像素级几何，又不让末位浮点差漂到 IR 字节（SIL-1356）。
    linear_y = np.array(
        [
            sum(coefficient * value**power for power, coefficient in enumerate(linear))
            for value in grid
        ]
    )
    quadratic_y = np.array(
        [
            sum(coefficient * value**power for power, coefficient in enumerate(quadratic))
            for value in grid
        ]
    )

    base = (
        ggplot(table, aes(x="wt", y="mpg"))
        + geom_point(size=1.6, colour="#4C72B0", alpha=0.9)
        + geom_line(
            data=to_column_table({"wt": grid, "mpg": linear_y, "fit": ["linear"] * grid.size}),
            mapping=aes(x="wt", y="mpg", group="fit"),
            colour="#C44E52",
            linewidth=0.9,
            inherit_aes=False,
        )
        + geom_line(
            data=to_column_table(
                {"wt": grid, "mpg": quadratic_y, "fit": ["quadratic"] * grid.size}
            ),
            mapping=aes(x="wt", y="mpg", group="fit"),
            colour="#55A868",
            linewidth=0.9,
            inherit_aes=False,
        )
        + coord_cartesian(xlim=(1.3, 5.7), ylim=(9.0, 35.5))
        + theme_void()
        + PLOT_MARGIN
        + labs(title="Scatter plot with trend lines and labels on top")
    )
    # 真实面板几何：不含标签层的基础图决定面板的物理尺寸与含 expand 的范围。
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
    # 正偏移 = 屏幕上方：红线在上、绿线在下，各让出半个多字高。
    offset = LABEL_SIZE_PT * 0.62
    linear_result = textpath_layout(
        np.column_stack([grid, linear_y]),
        "linear trend",
        panel=panel,
        panel_size_pt=panel_size_pt,
        size_pt=LABEL_SIZE_PT,
        offset_pt=offset,
        just="centre",
    )
    quadratic_result = textpath_layout(
        np.column_stack([grid, quadratic_y]),
        "quadratic trend",
        panel=panel,
        panel_size_pt=panel_size_pt,
        size_pt=LABEL_SIZE_PT,
        offset_pt=-offset,
        just="centre",
    )
    plot = base
    for result, colour in ((linear_result, "#C44E52"), (quadratic_result, "#3E7D4F")):
        # 逐 glyph text 节点：一列一个标签，angle 走美学。
        plot = plot + geom_text(
            data=result.table,
            mapping=aes(x="x", y="y", label="label", angle="angle"),
            size=float(result.meta["size_pt"]) / _PT_PER_MM,
            colour=colour,
            fontface="bold",
            inherit_aes=False,
        )
    return {"plot": plot, "size": SIZE}
