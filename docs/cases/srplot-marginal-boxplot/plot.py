import numpy as np

from ggcore.composition import plot_layout, plot_spacer, wrap_plots
from ggcore.plot import (
    aes,
    coord_flip,
    geom_histogram,
    geom_point,
    geom_rect,
    geom_segment,
    ggplot,
    scale_y_continuous,
    theme_minimal,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

SIZE = [4.0, 3.0]
ZERO = theme(**{"plot.margin": margin(0, 0, 0, 0)})
GREEN = "#55A868"
LIGHT = "#E3F0E6"


def _points() -> tuple[list[float], list[float]]:
    """40 个点：`x = 20 + (i*7) % 60`、`y = 18 + (i*13) % 52`（R 同式）。"""
    x = [float(20 + (index * 7) % 60) for index in range(40)]
    y = [float(18 + (index * 13) % 52) for index in range(40)]
    return x, y


def _quartiles(values: list[float]) -> tuple[float, float, float, float, float]:
    """min / Q1 / median / Q3 / max（1.5×IQR 须线，`quantile(type = 7)` 同口径）。"""
    q1, median, q3 = np.percentile(np.asarray(values, dtype=float), [25.0, 50.0, 75.0])
    iqr = float(q3 - q1)
    low = min(value for value in values if value >= q1 - 1.5 * iqr)
    high = max(value for value in values if value <= q3 + 1.5 * iqr)
    return float(low), float(q1), float(median), float(q3), float(high)


def build(metrics=None):
    x, y = _points()
    points = to_column_table({"x": x, "y": y})
    low, q1, median, q3, high = _quartiles(x)
    main = (
        ggplot(points, aes(x="x", y="y"))
        + geom_point(size=1.6, colour=GREEN)
        + theme_minimal()
        + ZERO
    )
    box = to_column_table(
        {
            "xmin": [q1],
            "xmax": [q3],
            "ymin": [0.28],
            "ymax": [0.72],
            "median": [median],
            "low": [low],
            "high": [high],
        }
    )
    top = (
        ggplot(box, aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"))
        + geom_rect(fill=LIGHT, colour=GREEN, linewidth=0.5)
        + geom_segment(
            mapping=aes(x="low", xend="xmin", y=0.5, yend=0.5),
            colour=GREEN,
            linewidth=0.5,
        )
        + geom_segment(
            mapping=aes(x="xmax", xend="high", y=0.5, yend=0.5),
            colour=GREEN,
            linewidth=0.5,
        )
        + geom_segment(
            mapping=aes(x="median", xend="median", y="ymin", yend="ymax"),
            colour=GREEN,
            linewidth=0.9,
        )
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + theme_void()
        + ZERO
    )
    right = (
        ggplot(points, aes(x="y"))
        + geom_histogram(bins=12, fill=LIGHT, colour=GREEN, linewidth=0.5)
        + coord_flip()
        + theme_void()
        + ZERO
    )
    figure = (
        wrap_plots(top, plot_spacer(), main, right, ncol=2)
        + plot_layout(widths=[5.0, 1.0], heights=[1.0, 4.0])
        + ZERO
    )
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }