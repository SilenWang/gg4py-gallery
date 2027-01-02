from gg4py.datasets import load_dataset
from ggcore.data import ColumnTable
from ggcore.plot import aes, annotate, geom_point, ggplot

SIZE = [7.6, 5.2]


def data():
    """`mtcars` 的重量与油耗两列（32 行，R 行序）。"""
    table = load_dataset("mtcars")
    return ColumnTable(
        [
            ("wt", table.column("wt")),
            ("mpg", table.column("mpg")),
        ]
    )


def build() -> dict:
    p = (
        ggplot(data(), aes(x="wt", y="mpg"))
        + geom_point()
        # 等价于原文的 geom_text(data = annotation, aes(x, y, label))：
        # 位置与文案逐行给出，其余是设值参数（不映射、不进图例）。
        + annotate(
            "text",
            x=[2, 4.5],
            y=[20, 25],
            label=["label 1", "label 2"],
            colour="orange",
            size=7,
            angle=45,
            fontface="bold",
        )
    )
    return {"plot": p, "size": SIZE}
