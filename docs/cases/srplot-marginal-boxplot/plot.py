"""图形示例：带边际箱线图与直方图的散点图（SRplot 三边际版式复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_scatter_with_marginal_histograms_plot_104_en
（SRplot「Scatter plot with marginal boxplot, density, histogram」，ggscatterhist
的三边际版式：顶部箱线 + 主散点 + 右侧直方图）

页面不公开源码，按版式语义复刻。实现以内核 case 版
`docs/cases/sil1209-anno-marginal-boxplot`（SIL-1212 行 148）为准——不走
`align_scales()`：示例版 eq_anno.py 的 plot_148() 用 `align_scales()` + 纯 rect
子图会触发 0.1.2 内核缺陷 `ScaleError: 'xmin_continuous'`（SIL-1248 report
§5-1 缺陷 1），case 版经安装的 0.1.2 `ggskia.cli.render` 出图通过。

复刻口径：

- 顶部箱线是四分位手搭（`geom_rect` + `geom_segment`）：`coord_flip()` 对
  `geom_boxplot` 在本仓不可用（要求对侧位置列），手搭与 R 侧是同一组图元，
  属等价写法；分位数按 `quantile(type = 7)` / numpy 默认口径，须线 1.5×IQR；
- 右侧直方图 `geom_histogram` + `coord_flip` 横排（`geom_density` 的
  `coord_flip` 会缺对侧位置列，直方图侧没有这个问题）；
- 组合走 `{"gtable": …}` 契约（Patchwork 没有 layers），槽位宽度比 5:1、
  高度比 1:4，全部面板 `plot.margin` 归零；
- 数据是 40 个取模公式点（`x = 20 + (i*7) % 60`、`y = 18 + (i*13) % 52`，
  R 与 Python 逐元素相同），不读外部文件。

T3 口径：SRplot 页面的示例数据与配色无公开口径，颜色（#55A868 / #E3F0E6）与
点数取内核证据脚本口径；箱线只画 x 方向一条（与原页「边际箱线」同义）。
"""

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