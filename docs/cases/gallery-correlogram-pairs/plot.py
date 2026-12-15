"""相关矩阵散点图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/correlogram.html
原图：`car::scatterplotMatrix()` 对 6 个数值变量铺一张 n×n 散点矩阵，
对角线标变量名、行/列共享刻度。

口径（T3 降级）：
- 对角线用变量名（等价 `scatterplotMatrix(diagonal = FALSE)`），不画 car 默认的
  单变量密度或平滑回归线；
- 外沿变量名用独立文本格实现（左侧竖排 + 顶部横排），保证格子严格等分；
- 数据为合成数据（固定种子），模拟 mtcars 的直觉相关结构。
"""

import numpy as np

from ggcore.layout.pairs import pairs_layout, pairs_limits, pairs_ranges
from ggcore.plot import (
    aes,
    align_scales,
    annotate,
    coord_fixed,
    geom_point,
    ggplot,
    plot_layout,
    plot_spacer,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
    wrap_plots,
)
from ggcore.theme import element_rect, margin, theme
from ggio.frame import from_dict

SIZE = [8.6, 8.6]

#: 6 个变量，顺序就是矩阵的行列顺序。
FEATURES = ("mpg", "disp", "hp", "drat", "wt", "qsec")
#: 对角线 / 顶部用的短名。
SHORT = {
    "mpg": "MPG",
    "disp": "Disp",
    "hp": "HP",
    "drat": "Drat",
    "wt": "Wt",
    "qsec": "QSec",
}
#: 左侧外沿用的可读全名（竖排）。
LABELS = {
    "mpg": "Miles/(US) gallon",
    "disp": "Displacement (cu.in.)",
    "hp": "Gross horsepower",
    "drat": "Rear axle ratio",
    "wt": "Weight (1000 lbs)",
    "qsec": "1/4 mile time",
}

INK = "#333333"
BLUE = "#3B6FB6"
DIAGONAL_FILL = "#EFEFEF"

#: `geom_text(size=)` 的单位是 mm（ggplot2 同义）。
_DIAGONAL_SIZE_MM = 3.6
_STRIP_SIZE_MM = 2.9
_PANEL_MARGIN_PT = 1.6
_PANEL_MARGIN = margin(_PANEL_MARGIN_PT, _PANEL_MARGIN_PT, _PANEL_MARGIN_PT, _PANEL_MARGIN_PT)
_CELL = theme(
    **{
        "plot.margin": _PANEL_MARGIN,
        "panel.background": element_rect(fill="#FFFFFF", colour=None),
        "panel.border": element_rect(fill=None, colour="#D5D5D5", linewidth=0.4),
    }
)
_DIAGONAL = theme(
    **{
        "plot.margin": _PANEL_MARGIN,
        "panel.background": element_rect(fill=DIAGONAL_FILL, colour=None),
        "panel.border": element_rect(fill=None, colour="#D5D5D5", linewidth=0.4),
    }
)
_STRIP = theme(**{"plot.margin": margin(0, 0, 0, 0)})


def _pairs_data(n: int = 72) -> dict[str, np.ndarray]:
    """合成数据：weight 为主导变量，其余量按 mtcars 的直觉相关。"""
    rng = np.random.default_rng(1219)
    weight = rng.normal(3.2, 0.62, n)
    return {
        "mpg": 36.5 - 5.1 * weight + rng.normal(0.0, 1.7, n),
        "disp": 38.0 + 92.0 * weight + rng.normal(0.0, 15.0, n),
        "hp": 38.0 + 31.0 * weight + rng.normal(0.0, 12.0, n),
        "drat": 4.22 - 0.27 * weight + rng.normal(0.0, 0.24, n),
        "wt": weight,
        "qsec": 22.3 - 1.02 * weight + rng.normal(0.0, 0.55, n),
    }


def _scatter_panel(
    x: np.ndarray,
    y: np.ndarray,
    xlim: tuple[float, float],
    ylim: tuple[float, float],
):
    frame = from_dict({"x": x.tolist(), "y": y.tolist()})
    return (
        ggplot(frame, aes(x="x", y="y"))
        + geom_point(colour=BLUE, size=0.7, alpha=0.55, stroke=0)
        + theme_void()
        + _CELL
        + scale_x_continuous(limits=xlim, expand=(0.0, 0.0))
        + scale_y_continuous(limits=ylim, expand=(0.0, 0.0))
    )


def _diagonal_panel(name: str, xlim: tuple[float, float], ylim: tuple[float, float]):
    """对角线：变量名居中。"""
    return (
        ggplot()
        + annotate(
            "text",
            x=(xlim[0] + xlim[1]) / 2.0,
            y=(ylim[0] + ylim[1]) / 2.0,
            label=SHORT.get(name, name),
            colour=INK,
            size=_DIAGONAL_SIZE_MM,
            fontface="bold",
        )
        + theme_void()
        + _DIAGONAL
        + scale_x_continuous(limits=xlim, expand=(0.0, 0.0))
        + scale_y_continuous(limits=ylim, expand=(0.0, 0.0))
    )


def _strip_panel(label: str, *, angle: float):
    """外沿变量名：独立文本格。"""
    return (
        ggplot()
        + annotate("text", x=0.5, y=0.5, label=label, angle=angle, colour=INK, size=_STRIP_SIZE_MM)
        + theme_void()
        + _STRIP
    )


def _compose(panels: list[list], ranges: tuple[tuple[float, float], ...]):
    """按行/列用 `align_scales` 绑死范围，再 `wrap_plots` 拼成网格。"""
    n = len(panels)
    for col in range(n):
        aligned = align_scales(
            [panels[row][col] for row in range(n)],
            axis="x",
            limits="explicit",
            x=ranges[col],
            expand="first",
        )
        for row, plot in enumerate(aligned):
            panels[row][col] = plot
    for row in range(n):
        aligned = align_scales(
            panels[row],
            axis="y",
            limits="explicit",
            y=ranges[row],
            expand="first",
        )
        panels[row] = list(aligned)

    ncol = n + 1
    plots = [plot_spacer(), *(_strip_panel(SHORT[name], angle=0.0) for name in FEATURES)]
    for row in range(n):
        plots.append(_strip_panel(LABELS[FEATURES[row]], angle=90.0))
        plots.extend(panels[row])
    widths = (0.32, *(1.0 for _ in range(n)))
    heights = (0.32, *(1.0 for _ in range(n)))
    return wrap_plots(*plots, ncol=ncol, byrow=True) + plot_layout(widths=widths, heights=heights)


def build(metrics=None):
    data = _pairs_data()
    ranges = pairs_ranges(data, FEATURES)
    layout = pairs_layout(FEATURES)
    cells = layout.table
    n = len(FEATURES)
    diagonal_label = {
        int(row): str(label)
        for row, col, label in zip(
            cells.column("row").values,
            cells.column("col").values,
            cells.column("label").values,
            strict=True,
        )
        if row == col
    }
    panels: list[list] = [[None] * n for _ in range(n)]
    for row in range(n):
        for col in range(n):
            xlim, ylim = pairs_limits(ranges, row, col)
            if row == col:
                panels[row][col] = _diagonal_panel(diagonal_label[row], xlim, ylim)
            else:
                panels[row][col] = _scatter_panel(
                    data[FEATURES[col]], data[FEATURES[row]], xlim, ylim
                )
    figure = _compose(panels, ranges)
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }