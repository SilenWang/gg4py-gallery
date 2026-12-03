"""图形示例：分组箱线图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/265-grouped-boxplot-with-ggplot2.html
原图：7 个品种 × 2 个处理，`aes(x = variety, y = note, fill = treatment)` +
`geom_boxplot()`。

口径：原图用 `sample()` 生成，这里钉固定种子（分布形状一致）。
"""

import random

from ggcore.plot import aes, geom_boxplot, ggplot
from ggio.frame import to_column_table

SIZE = [7, 4]
VARIETIES = tuple("ABCDEFG")
TREATMENTS = ("high", "low")


def build():
    rng = random.Random(265)
    variety: list[str] = []
    treatment: list[str] = []
    note: list[int] = []
    index = 0
    for letter in VARIETIES:
        for treatment_label in TREATMENTS:
            for _ in range(20):
                index += 1
                variety.append(letter)
                treatment.append(treatment_label)
                note.append(index + rng.randint(1, 150))
    table = to_column_table({"variety": variety, "treatment": treatment, "note": note})
    p = (
        ggplot(table, aes(x="variety", y="note", fill="treatment"))
        + geom_boxplot()
    )
    return {"plot": p, "size": SIZE}
