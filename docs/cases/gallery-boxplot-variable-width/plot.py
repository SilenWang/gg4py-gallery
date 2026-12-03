"""图形示例：箱宽可变的箱线图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/266-ggplot2-boxplot-with-variable-width.html
原图：四组样本量 20 / 5 / 30 / 100，`geom_boxplot(varwidth = TRUE, alpha = 0.2)`，
x 轴标签写成「组名 + (N=样本量)」。

口径：原图用 `sample()` 生成，这里钉固定种子；x 轴标签直接写进数据列
（`scale_x_discrete(labels = )` 在 gg4py 侧尚未提供等价入口）。
"""

import random

from ggcore.plot import aes, geom_boxplot, ggplot
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [7, 4]
#: 组名 → (样本量, 取值区间)
GROUPS = {"A": (20, (2, 5)), "B": (5, (4, 10)), "C": (30, (1, 7)), "D": (100, (3, 8))}


def build():
    rng = random.Random(266)
    names: list[str] = []
    value: list[int] = []
    for letter, (count, (low, high)) in GROUPS.items():
        label = f"{letter}\n(N={count})"
        names.extend([label] * count)
        value.extend(rng.randint(low, high) for _ in range(count))
    table = to_column_table({"names": names, "value": value})
    p = (
        ggplot(table, aes(x="names", y="value", fill="names"))
        + geom_boxplot(varwidth=True, alpha=0.2)
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}
