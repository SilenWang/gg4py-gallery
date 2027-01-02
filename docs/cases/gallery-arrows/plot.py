from ggcore.plot import aes, arrow, geom_curve, geom_point, ggplot
from ggcore.theme import theme_minimal
from ggcore.units import unit
from ggio.frame import to_column_table

#: 与 R 默认画幅一致：7 × 5 inch（1 pt = 1 px，全站口径）。
SIZE = [7, 5]

#: R `set.seed(123); 5 + 2 * rnorm(10)` 的 10 个 y 值，按 x = 1:10 的行序。
DATA = {
    "x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
    "y": [3.8790, 4.5396, 8.1174, 5.1410, 5.2586, 8.4301, 5.9218, 2.4699, 3.6263, 4.1087],
}


def data():
    """`df`：x = 1:10，y 为 R 种子 123 的 10 个正态样本（逐值内联）。"""
    return to_column_table(DATA)


def build() -> dict:
    p = (
        ggplot(data(), aes(x="x", y="y"))
        + geom_point()
        # 对角箭头：(2, 2) → (8, 8)，curvature = 0 即直线。
        + geom_curve(
            aes(x=2.0, y=2.0, xend=8.0, yend=8.0),
            curvature=0,
            colour="red",
            # ggplot2 4.0 的 `size = 1.5`（pt）→ linewidth（mm）。
            linewidth=1.5 / 2.845276,
            linetype="dashed",
            arrow=arrow(length=unit(0.5, "cm"), type="closed"),
        )
        + theme_minimal()
    )
    return {"plot": p, "size": SIZE}
