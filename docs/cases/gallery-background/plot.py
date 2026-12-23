"""图形示例：图表背景与面板背景的配色（plot.background / panel.background）。

源：https://r-graph-gallery.com/240-custom-layout-background-ggplot2.html
原图（页面「Background color: plot.background and panel.background」一节，
thecode2-1）：

    basic <- ggplot( mtcars , aes(x=mpg, y=wt)) + geom_point()

    basic + theme(
        plot.background  = element_rect(fill = "green"),
        panel.background = element_rect(fill = "red", colour="blue")
    )

口径：`plot.background` 是整张图（连坐标轴标签与图例在内的画布）的底色，
`panel.background` 是坐标轴之间绘图区的底色；两者都是矩形，特征由
`element_rect()` 给。参数逐项照原文——整页绿底；面板红底、蓝边（原文没给
`linewidth`，边框线宽沿用父元素 `rect` 的取值）。`datasets::mtcars` 的 mpg / wt
两列由 `ggio.datasets.load_dataset("mtcars")` 提供（32 行，R 行序）。

页面另外两节（`panel.grid.major` / `panel.grid.minor` 的线型与移除）不在本图，
本案例只复刻「背景色」这一节。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_point, ggplot
from ggcore.theme import element_rect, theme

#: 与原页同画幅：R 默认 7 × 7 inch（1 pt = 1 px，全站口径）。
SIZE = [7, 7]


def data():
    """`mtcars` 的重量与每加仑英里数（32 行）。"""
    return load_dataset("mtcars")


def build() -> dict:
    p = (
        ggplot(data(), aes(x="mpg", y="wt"))
        + geom_point()
        # theme() 的元素名带点，必须走关键字展开。
        + theme(
            **{
                # 整页背景：纯绿填充，不画描边（原文只给 fill）。
                "plot.background": element_rect(fill="green"),
                # 绘图区背景：红色填充 + 蓝色边框（原文 fill = "red", colour = "blue"）。
                "panel.background": element_rect(fill="red", colour="blue"),
            }
        )
    )
    return {"plot": p, "size": SIZE}
