"""图形示例：ggplot2 标题定制（plot.title 的字族、字重、颜色与字号）。

源：https://r-graph-gallery.com/289-control-ggplot2-title.html
原图（「Title appearance and position」一节的第一张，thecode3a-1.png）：

    # Custom title appearance
    ggplot( data=data, aes(x=x)) +
      geom_histogram(fill="skyblue", alpha=0.5) +
      ggtitle("A blue Histogram") +
      theme_minimal() +
      theme( plot.title=element_text(family='', face='bold', colour='purple', size=26) )

口径：这一张是页面「Title appearance and position」一节里参数最全的一张——
`plot.title` 同时改字族（family = ''，即默认无衬线）、字重（face = 'bold'）、
颜色（colour = 'purple'）与字号（size = 26），配上 `theme_minimal()` 的浅底。
`ggtitle()` 用等价的内核 API `labs(title = ...)`；`family = ''` 是「不指定字族」，
内核默认字体栈已经是同一条无衬线回退链，所以省略不写。原页另外四张（默认标题、
多行标题、右对齐标题 hjust = 1、expression() 局部斜体）不在本例重复；最后一张
依赖 R 的 plotmath 表达式，不在当前 IR 的文本模型内。

数据：原文 `data <- data.frame(x = rnorm(100))` 没有固定种子，示例用固定种子 289
现场生成 100 个标准正态样本——浏览器编辑器里同样跑得通，不读磁盘。
"""

import numpy as np
from ggcore.plot import aes, geom_histogram, ggplot, labs
from ggcore.theme import element_text, theme, theme_minimal
from ggio.frame import to_column_table

#: 与原页 thecode3a-1.png 同画幅：R 默认 7 × 5 inch（1 pt = 1 px，全站口径）。
SIZE = [7, 5]


def data():
    """`data.frame(x = rnorm(100))`：固定种子 289 的 100 个标准正态样本。"""
    rng = np.random.default_rng(289)
    return to_column_table({"x": rng.normal(0.0, 1.0, 100)})


def build() -> dict:
    p = (
        ggplot(data(), aes(x="x"))
        # fill = "skyblue"、alpha = 0.5 照原文。
        + geom_histogram(fill="skyblue", alpha=0.5)
        + labs(title="A blue Histogram")
        + theme_minimal()
        # theme() 的元素名带点，必须走关键字展开。
        + theme(**{"plot.title": element_text(face="bold", colour="purple", size=26)})
    )
    return {"plot": p, "size": SIZE}
