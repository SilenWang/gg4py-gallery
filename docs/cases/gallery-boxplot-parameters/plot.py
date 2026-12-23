"""图形示例：箱线图参数（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/263-ggplot2-boxplot-parameters.html
原图：`geom_boxplot(color = "blue", fill = "blue", alpha = 0.2, notch = TRUE,
notchwidth = 0.8, outlier.colour = "red", outlier.fill = "red", outlier.size = 3)`。

口径：gg4py 的 `geom_boxplot(notch = TRUE)` 没有 IR 表达（缺口多边形），这里去掉
notch，其余参数（描边 / 填充 / 透明度 / 离群点样式）保留；mpg 的 class / hwy
两列由 `ggio.datasets.load_dataset("mpg")` 提供。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_boxplot, ggplot, labs

SIZE = [8, 5]


def data():
    return load_dataset("mpg")


def build():
    p = (
        ggplot(data(), aes(x="class", y="hwy"))
        + geom_boxplot(
            colour="blue",
            fill="blue",
            alpha=0.2,
            outlier_colour="red",
            outlier_fill="red",
            outlier_size=3,
        )
        + labs(x="")
    )
    return {"plot": p, "size": SIZE}
