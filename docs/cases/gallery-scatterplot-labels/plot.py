"""图形示例：散点文字标签与单个标注（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/275-add-text-labels-with-ggplot2.html
原图：`mtcars` 前 30 行，`geom_point()` + `geom_text(label = rownames(data),
nudge_x = 0.25, nudge_y = 0.25, check_overlap = TRUE)`，另加一个
`geom_label()` 标注框。

口径：车名 / `wt` / `mpg` 三列来自 `ggio.datasets.load_dataset("mtcars")` 前 30 行。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, annotate, geom_point, geom_text, ggplot, labs
from ggio.frame import to_column_table

SIZE = [7.6, 5.2]


def data():
    """`mtcars` 前 30 行的车名、重量与油耗（32 行里取 30 行，同参考图）。"""
    table = load_dataset("mtcars")
    return to_column_table(
        {
            "car": list(table.column("model").values[:30]),
            "wt": table.column("wt").values[:30],
            "mpg": table.column("mpg").values[:30],
        }
    )


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="wt", y="mpg"))
        + geom_point()
        + geom_text(
            aes(label="car"),
            nudge_x=0.25,
            nudge_y=0.25,
            check_overlap=True,
            size=3.0,
        )
        + annotate(
            "label",
            x=4.1,
            y=20,
            label="Look at this!",
            fill="#69b3a2",
            colour="black",
            size=4,
        )
        + labs(x="Weight (1000 lbs)", y="Miles per gallon")
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
