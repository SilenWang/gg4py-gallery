"""图形示例：ggExtra 式边际分布——散点 + 顶部密度 + 右侧直方图。

源：https://r-graph-gallery.com/277-marginal-histogram-for-ggplot2.html
（R Graph Gallery #277「Marginal distribution with ggplot2 and ggExtra」）

原页 R（ggExtra::ggMarginal()，type="density"）：

    library(ggExtra)
    p <- ggplot(mtcars, aes(x = wt, y = mpg, colour = factor(cyl))) +
      geom_point() + theme(legend.position = "none")
    ggMarginal(p, type = "density")   # 上/右两边际密度

复刻口径（改编内核 `docs/cases/sil1209-anno-marginal-density`，B1-EQ-ANNO 等价
标注 SIL-1212 行 8；SIL-1248 判定「现已可绘制」，证据 eq_anno.py plot_8() 实跑
通过、内核 17 个 sil1209-* case 全部经安装的 0.1.2 渲染通过）：

- ggExtra 的 `ggMarginal()` 没有内核等价物，用 patchwork 组合等价实现：主图
  （散点，theme_minimal）+ 顶部 `geom_density` + 右侧 `geom_histogram`
  （`coord_flip` 横排；`geom_density` 的 `coord_flip` 在本仓会缺对侧位置列，
  直方图侧没有这个问题）；
- 原页用 mtcars（wt × mpg、按 cyl 分色），无跨语言等价，改用内核证据脚本的
  40 个取模公式点（`x = 20 + (i*7) % 60`、`y = 18 + (i*13) % 52`，R 与 Python
  逐元素相同），不读外部文件；
- 组合槽位宽度比 5:1、高度比 1:4（对应 ggMarginal 的 `size = 5` 口径），
  全部面板 `plot.margin` 归零，边际与主图严丝合缝。

T3 口径：原页散点按 `cyl` 分色 + `size` 随 cyl，本例数据无分组列，用单色散点
（等价标注的既定降级，人工签收口径见 SIL-1248 report §4.1）；ggMarginal 的
像素级拼接换成 wrap_plots 等槽位组合。
"""

from ggcore.composition import plot_layout, plot_spacer, wrap_plots
from ggcore.plot import (
    aes,
    coord_flip,
    geom_density,
    geom_histogram,
    geom_point,
    ggplot,
    theme_minimal,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

SIZE = [4.0, 3.0]
ZERO = theme(**{"plot.margin": margin(0, 0, 0, 0)})


def _points() -> tuple[list[float], list[float]]:
    """40 个点：`x = 20 + (i*7) % 60`、`y = 18 + (i*13) % 52`（R 同式）。"""
    x = [float(20 + (index * 7) % 60) for index in range(40)]
    y = [float(18 + (index * 13) % 52) for index in range(40)]
    return x, y


def build(metrics=None):
    x, y = _points()
    points = to_column_table({"x": x, "y": y})
    main = (
        ggplot(points, aes(x="x", y="y"))
        + geom_point(size=1.6, colour="#3B6FB6")
        + theme_minimal()
        + ZERO
    )
    top = (
        ggplot(points, aes(x="x"))
        + geom_density(fill="#DCE6F2", colour="#3B6FB6", linewidth=0.6)
        + theme_void()
        + ZERO
    )
    right = (
        ggplot(points, aes(x="y"))
        + geom_histogram(bins=12, fill="#DCE6F2", colour="#3B6FB6", linewidth=0.5)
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