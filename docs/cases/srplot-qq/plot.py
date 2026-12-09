"""SRplot 复刻：QQ 图（quantile-quantile plot 042）。

源：https://www.bioinformatics.com.cn/plot_basic_quantile_quantile_qqplot_042_en
页面不公开源码，按 demo 数据与表单默认值还原。

数据是页面「demo」按钮内嵌的 100 个表达量（`Expression` 一列）。浏览器编辑器
不读磁盘，数值直接内联在下面（行号就是页面表格的行号，离群点标签据此编写）。

口径（全部照页面表单默认值）：

- 图幅 6 × 6 in；点 size 2.0、线宽 1.0；
- 点色 #CC5B58、线色 #FF0000；
- `pch = 1`（空心圆）；grid = show；fontfamily = Arial；
- confidence interval = 0（不画置信带）。

参数还原成 base R `car::qqPlot()` 的口径（页面示例图的形状就是它的输出）：

- x 轴是 `qnorm(ppoints(100))`（`a = 1/2`，即 (i - 0.5) / n），与示例图上
  ±2.576 的两端点和 ±2.78 的面板范围逐像素对得上；
- y 轴是升序后的样本值，两轴都按 base R 默认留 4% 外扩；
- 参考线是 `qqline()`：过第一、第三分位数（type 7）的直线，不是最小二乘拟合；
- 右上角两个离群点按行号标注（"1" = 32.91、`29` = 34.17），标签写在点的左侧。

参考图是站点渲染器对同一份 IR 出的自产基线（`ci = false`）：页面只给 PNG，
没有 R/svglite 原件。示例 PNG 的实测口径写进 `meta.toml` 的 notes。
"""

from statistics import NormalDist

import numpy as np

from ggcore.plot import (
    aes,
    geom_abline,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import (
    element_blank,
    element_line,
    element_rect,
    element_text,
    margin,
    theme,
    theme_bw,
)
from ggcore.units import unit
from ggio.frame import to_column_table

SIZE = [6.0, 6.0]

#: 页面 demo 数据：100 个表达量，行序即页面表格的行号。
VALUES = [
    32.91, 21.78, 23.84, 7.98, 18.33, 14.35, 24.95, 22.94, 20.91, 19.22,
    20.84, 19.22, 22.57, 13.86, 12.34, 10.73, 23.94, 19.15, 26.21, 22.45,
    18.33, 18.05, 23.87, 17.27, 19.24, 16.74, 23.04, 17.77, 34.17, 16.41,
    21.23, 21.06, 27.56, 16.15, 25.02, 27.52, 18.87, 21.32, 14.87, 16.78,
    29.89, 15.54, 10.50, 16.52, 15.57, 16.29, 19.68, 23.65, 22.41, 17.49,
    23.37, 14.34, 32.18, 24.98, 13.22, 16.63, 18.43, 29.72, 24.61, 17.29,
    18.54, 17.18, 17.52, 17.42, 20.58, 22.03, 21.10, 16.51, 16.80, 21.15,
    23.48, 8.50, 22.57, 16.06, 18.83, 23.90, 27.74, 19.99, 26.99, 24.30,
    20.42, 22.25, 25.20, 15.16, 19.61, 15.28, 16.20, 14.35, 15.48, 18.13,
    17.38, 27.77, 12.15, 25.59, 15.25, 24.08, 25.49, 19.35, 21.75, 16.47,
]

#: 页面默认的点色 / 线色。
POINT_COLOUR = "#CC5B58"
LINE_COLOUR = "#FF0000"
#: 示例图实测：圆点直径 49 px @300 dpi = 4.15 mm，描边约 0.25 mm（`stroke`
#: 折成字体号 `size * .pt + stroke * .stroke / 2`，再按 pch 半径 0.375 画）。
POINT_SIZE = 5.26
POINT_STROKE = 0.5
#: 示例图实测：红线 6 px @300 dpi = 0.5 mm；网格 #D3D3D3；面板框 ink 4 px。
#: 边框按 `element_rect(linewidth=)` 折算后有一半被面板 clip 裁掉，0.7 mm 才落 4 px。
LINE_WIDTH = 0.5
GRID_COLOUR = "#D3D3D3"
FRAME_WIDTH = 0.7
#: base R 默认 12 pt 的刻度文字；标题是 `cex.main = 1.2`（14.4 pt，加粗）。
TEXT_SIZE = 12.0
TITLE_SIZE = 14.4


def _normal_qq(values: list[float]):
    """`qqnorm()`：升序样本值 vs `qnorm(ppoints(n, a = 1/2))`。"""
    normal = NormalDist()
    count = len(values)
    theoretical = [normal.inv_cdf((index + 0.5) / count) for index in range(count)]
    return theoretical, sorted(values)


def _qqline(ordered: list[float]) -> tuple[float, float]:
    """`qqline()`：过第一、第三分位数（type 7）的直线。"""
    normal = NormalDist()
    q1, q3 = np.quantile(np.asarray(ordered), [0.25, 0.75])
    slope = float(q3 - q1) / (normal.inv_cdf(0.75) - normal.inv_cdf(0.25))
    intercept = float(q1) - slope * normal.inv_cdf(0.25)
    return slope, intercept


def build():
    theoretical, ordered = _normal_qq(VALUES)
    slope, intercept = _qqline(ordered)
    table = to_column_table({"theoretical": theoretical, "sample": ordered})

    # 页面示例图只标最靠上的两个点（按原表行号）：34.17 → 29、32.91 → 1。
    count = len(VALUES)
    ranked = sorted(range(count), key=lambda index: VALUES[index], reverse=True)[:2]
    labels = to_column_table(
        {
            "theoretical": [theoretical[count - 1 - rank] for rank in range(2)],
            "sample": [ordered[count - 1 - rank] for rank in range(2)],
            "label": [str(index + 1) for index in ranked],
        }
    )

    p = (
        ggplot(table, aes(x="theoretical", y="sample"))
        # `qqline()` 是整条直线：geom_abline 在面板范围内裁切。
        + geom_abline(slope=slope, intercept=intercept, colour=LINE_COLOUR, linewidth=LINE_WIDTH)
        + geom_point(shape=1, size=POINT_SIZE, stroke=POINT_STROKE, colour=POINT_COLOUR)
        + geom_text(
            data=labels,
            mapping=aes(x="theoretical", y="sample", label="label"),
            hjust=1,
            vjust=0.5,
            nudge_x=-0.11,
            size=TEXT_SIZE / 2.845276,
            colour="black",
        )
        # base R 默认 4% 外扩：x 端点 ±2.576 → 面板 ±2.78。
        + scale_x_continuous(
            breaks=[-2, -1, 0, 1, 2], expand=(0.04, 0.0, 0.04, 0.0)
        )
        + scale_y_continuous(
            breaks=[10, 15, 20, 25, 30, 35], expand=(0.04, 0.0, 0.04, 0.0)
        )
        + labs(x="norm quantiles", y="Expression", title="QQ plot")
        + theme_bw(base_size=11)
        + theme(
            **{
                "panel.background": element_rect(fill="white", colour=None),
                # base R 的浅灰网格 + 完整黑框，没有次网格。
                "panel.grid.major": element_line(colour=GRID_COLOUR, linewidth=0.3),
                "panel.grid.minor": element_blank(),
                "panel.border": element_rect(colour="black", linewidth=FRAME_WIDTH),
                "axis.ticks": element_line(colour="black", linewidth=0.5),
                "axis.ticks.length": unit(6, "pt"),
                # base R `las = 0`：y 轴刻度文字与轴平行（旋转 90°）。
                "axis.text": element_text(colour="black", size=TEXT_SIZE),
                "axis.text.x": element_text(
                    colour="black", size=TEXT_SIZE, margin=margin(t=6)
                ),
                "axis.text.y": element_text(
                    colour="black",
                    size=TEXT_SIZE,
                    angle=90,
                    hjust=0.5,
                    vjust=0.5,
                    margin=margin(r=4.5),
                ),
                "axis.title": element_text(colour="black", size=TEXT_SIZE),
                "axis.title.x": element_text(
                    colour="black", size=TEXT_SIZE, margin=margin(t=23)
                ),
                "plot.title": element_text(
                    colour="black",
                    size=TITLE_SIZE,
                    face="bold",
                    hjust=0,
                    margin=margin(b=22),
                ),
                "plot.title.position": "panel",
                "plot.margin": margin(23.9, 30, 17.4, 24),
            }
        )
    )
    return {"plot": p, "size": SIZE}
