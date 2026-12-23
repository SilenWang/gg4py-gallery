"""图形示例：坐标轴定制（axis.title / axis.text / axis.line）。

源：https://r-graph-gallery.com/238-custom-layout-axis-ggplot2.html
原图（页面最后一节「Customize axis ticks and axis line with axis.ticks and
axis.line」的第三张，chart 3: combination）：

    ggplot( mtcars , aes(x=mpg, y=wt)) + geom_point() +
      theme( axis.title = element_text( color="red", size=15, face=2),
             axis.line  = element_line( size = 3, colour = "green", linetype = 2),
             axis.text  = element_text( angle = 90, color="blue", size=15, face=2) )

口径：这一张同时改三类轴元素——轴标题（axis.title）、轴标签（axis.text）与
轴线（axis.line），是页面「axis manipulation」各节的收口图。参数逐项照原文：
face = 2 即粗体（gg4py 用 face="bold"）、size = 3 的轴线即 linewidth = 3 mm、
linetype = 2 即虚线。`datasets::mtcars` 的 mpg / wt 两列由 `ggio.datasets.load_dataset("mtcars")` 提供（32 行，R 行序）。

注：现有渲染器对 `axis.line` 只取颜色与线宽，`linetype` 还没进描边，所以图上
轴线是实线——参数照原文保留，等内核补齐后这张图自动变成虚线。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_point, ggplot
from ggcore.theme import element_line, element_text, theme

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
                # axis.title：红色、15 pt、粗体（原文 face = 2）。
                "axis.title": element_text(colour="red", size=15, face="bold"),
                # axis.line：绿色、3 mm、虚线（原文 size = 3, linetype = 2）。
                "axis.line": element_line(colour="green", linewidth=3, linetype=2),
                # axis.text：旋转 90°、蓝色、15 pt、粗体（原文 face = 2）。
                "axis.text": element_text(angle=90, colour="blue", size=15, face="bold"),
            }
        )
    )
    return {"plot": p, "size": SIZE}
