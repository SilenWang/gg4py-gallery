"""图形示例：连续变量分箱后的箱线图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/268-ggplot2-boxplot-from-continuous-variable.html
原图：把 diamonds 的 `carat` 按 0.5 分箱（`cut_width(carat, width = 0.5, boundary = 0)`），
再把分箱当 x 轴画箱线图，`geom_boxplot(fill = "#69b3a2")` + `theme_ipsum()`。

口径：

- diamonds 数据由 `ggio.datasets.load_dataset("diamonds")` 提供（53,940 行），按
  `cut_width(carat, width = 0.5, boundary = 0)` 的右闭左开规则（R 的
  `cut(right = TRUE, include.lowest = TRUE)`，首箱标签 `[0,0.5]`）全量分箱；
  每箱 `n ≤ 120` 取全量、`n > 120` 按原始行序等距抽 120 行（确定性，无随机数），
  各箱行数按 x 轴顺序为 120 / 120 / 120 / 120 / 120 / 94 / 23 / 4 / 4 / 1；
- `(4.5,5]` 在全量数据里是 0 行（抽样里同样为 0），因此不出现；`(5,5.5]` 只有
  carat = 5.01 这一行，gg4py 的 `stat_boxplot` 在多行组里混入单行组时会报
  “stat 拼接时列类型不一致”（内核缺陷），所以把它拆成单独一层画——单独一层的
  单行组能正常出图，结果是一条零高度的扁平线，与原图一致；
- `cut_width()` 与 `hrbrthemes::theme_ipsum()` 都不是 gg4py 依赖：分箱在
  `cut_width()` 里按 R 的同一规则算好，主题用 `theme_minimal()` 近似版式；
  x 轴用 1..10 的数值位置 + `scale_x_continuous(breaks=, labels=)` 写回 R 的
  区间标签（gg4py 的离散标度对显式 `limits` 顺序不生效，`[0,0.5]` 会被排到
  最后），箱宽与档距保持一致。
"""

import math

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_boxplot, ggplot, labs, scale_x_continuous
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

SIZE = [8, 5]
BIN_WIDTH = 0.5
SAMPLE_LIMIT = 120


def cut_width(value, width=BIN_WIDTH, boundary=0.0):
    """R `cut_width()` 的标签口径：右闭左开（`cut(right = TRUE)`），首箱含最小值。"""
    high = math.ceil((value - boundary) / width) * width + boundary
    low = high - width
    return f"[{low:g},{high:g}]" if low == boundary else f"({low:g},{high:g}]"


def _sample(rows: list[float], limit: int = SAMPLE_LIMIT) -> list[float]:
    """按原始行序等距抽样（确定性；不用 RNG，CPython / Pyodide 取到同一批行）。"""
    if len(rows) <= limit:
        return rows
    step = len(rows) / limit
    return [rows[int(index * step)] for index in range(limit)]


def build():
    diamonds = load_dataset("diamonds")
    carat = [float(value) for value in diamonds.column("carat").values]
    price = [float(value) for value in diamonds.column("price").values]
    groups: dict[str, list[float]] = {}
    for c_value, p_value in zip(carat, price, strict=True):
        groups.setdefault(cut_width(c_value), []).append(p_value)
    order = list(groups)
    position = {label: index + 1 for index, label in enumerate(order)}
    sampled = {label: _sample(values) for label, values in groups.items()}
    counts = {label: len(values) for label, values in sampled.items()}
    pairs = [(position[label], value) for label in order for value in sampled[label]]
    multi = [(slot, price) for slot, price in pairs if counts[order[slot - 1]] > 1]
    single = [(slot, price) for slot, price in pairs if counts[order[slot - 1]] == 1]
    table = to_column_table(
        {
            "bin": [slot for slot, _ in multi],
            "price": [price for _, price in multi],
        }
    )
    p = (
        ggplot(table, aes(x="bin", y="price", group="bin"))
        + geom_boxplot(fill="#69b3a2")
        + scale_x_continuous(breaks=list(range(1, len(order) + 1)), labels=order)
        + theme_minimal()
        + labs(x="Carat")
    )
    if single:
        # 单行组单独成层：内核 stat_boxplot 只在多行组混排时报类型错；
        # 单独一层的单行组会画成零高度的扁平线（与原图 `(5,5.5]` 一致）。
        lone = to_column_table(
            {
                "bin": [slot for slot, _ in single],
                "price": [price for _, price in single],
            }
        )
        p = p + geom_boxplot(
            data=lone, mapping=aes(x="bin", y="price", group="bin"), fill="#69b3a2"
        )
    return {"plot": p, "size": SIZE}
