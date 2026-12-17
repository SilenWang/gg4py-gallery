"""SRplot 113：ggpubr 口径的小提琴图（ggviolin + 抖动散点）。

源：https://www.bioinformatics.com.cn/plot_basic_ggviolin_plot_113_en
页面是 ggpubr::ggviolin() 的复刻工具：x = condition（low/middle/high），
y = value，颜色 = group（groupA/groupB），"Add additional plot" 选 jitter。
页面 demo 数据是 R ToothGrowth 数据集的换名形态（60 行：3 个 condition ×
2 个 group × 10 个观测），逐值内联在下方 VALUES。

口径：

- ggviolin 默认 `trim = FALSE`（密度延伸到数据范围外），这里同样用
  `trim=False`；violin 按组手动错开（±0.21），不用 position dodge，
  好让抖动散点落在各自 violin 的中轴附近；
- 页面允许再加 boxplot / dotplot，但限制只能选一种；demo 输出图对应
  jitter，本例只加抖动散点，显著性标注是 SRplot 114「高级小提琴图」
  的口径（本批另一例 srplot-violin-advanced），不在这里复刻；
- 抖动用固定偏移 `((index % 5) - 2) × 0.055` 代替随机数，同一条数据
  两次构建的 IR 逐字节相同；
- x 轴按连续标度 1/2/3 排 low/middle/high（breaks 给组名），y 轴留给
  内核自适应；主题 theme_test（白底、无网格线，贴近页面输出）。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_point,
    geom_violin,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
)
from ggcore.theme import theme_test

SIZE = [7.0, 7.0]

#: x 轴三组（页面的 condition 列值，按 low → middle → high 排）。
CONDITIONS = ["low", "middle", "high"]

#: 颜色组（页面的 group 列值；demo 里 groupA = VC、groupB = OJ 的换名）。
GROUPS = ["groupA", "groupB"]

#: 页面 color 1–2 的默认值（NPG 色板）。
COLOURS = {"groupA": "#E64B35", "groupB": "#4DBBD5"}

#: 两组 violin 的手动错开量（总宽 0.9 内各占一半）。
OFFSET = {"groupA": -0.21, "groupB": 0.21}

#: 页面 demo 数据（ToothGrowth 换名）：(condition, group) → 10 个观测。
VALUES = {
    ("low", "groupA"): [4.2, 11.5, 7.3, 5.8, 6.4, 10.0, 11.2, 11.2, 5.2, 7.0],
    ("middle", "groupA"): [16.5, 16.5, 15.2, 17.3, 22.5, 17.3, 13.6, 14.5, 18.8, 15.5],
    ("high", "groupA"): [23.6, 18.5, 33.9, 25.5, 26.4, 32.5, 26.7, 21.5, 23.3, 29.5],
    ("low", "groupB"): [15.2, 21.5, 17.6, 9.7, 14.5, 10.0, 8.2, 9.4, 16.5, 9.7],
    ("middle", "groupB"): [19.7, 23.3, 23.6, 26.4, 20.0, 25.2, 25.8, 21.2, 14.5, 27.3],
    ("high", "groupB"): [25.5, 26.4, 22.4, 24.5, 24.8, 30.9, 26.4, 27.3, 29.4, 23.0],
}


def _codes(values):
    index = {level: number for number, level in enumerate(GROUPS)}
    return [index[value] for value in values]


def build():
    conditions: list[str] = []
    groups: list[str] = []
    values: list[float] = []
    for condition in CONDITIONS:
        for group in GROUPS:
            for value in VALUES[(condition, group)]:
                conditions.append(condition)
                groups.append(group)
                values.append(value)
    positions = {condition: number + 1 for number, condition in enumerate(CONDITIONS)}
    xs = [positions[condition] + OFFSET[group] for condition, group in zip(conditions, groups)]
    # 固定偏移代替随机抖动：同一条数据两次构建的 IR 必须逐字节相同。
    xj = [x + ((index % 5) - 2) * 0.055 for index, x in enumerate(xs)]
    data = ColumnTable(
        [
            ("x", Column("float", xs)),
            ("value", Column("float", values)),
            ("group", Column("categorical", _codes(groups), levels=tuple(GROUPS))),
            ("xj", Column("float", xj)),
        ]
    )
    plot = (
        ggplot(data, aes(x="x", y="value", group="x", fill="group"))
        # ggviolin 默认 trim = FALSE：密度按 3×bw 延伸到数据范围外。
        + geom_violin(width=0.4, trim=False, colour="#686868", linewidth=0.4, alpha=0.75)
        # 页面 "Add additional plot" = jitter 的对应层。
        + geom_point(
            aes(x="xj", fill="group"),
            shape=21,
            size=1.6,
            colour="white",
            stroke=0.3,
            alpha=0.9,
        )
        + scale_fill_manual(values=COLOURS)
        + scale_x_continuous(
            breaks=[1.0, 2.0, 3.0], labels=CONDITIONS, limits=(0.42, 3.58), expand=(0, 0)
        )
        + labs(x="condition", y="value", fill="supp")
        + theme_test()
    )
    return {"plot": plot, "size": SIZE}