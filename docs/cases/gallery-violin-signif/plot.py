"""小提琴图 + 显著性括号：三组比较（R Graph Gallery「Violin plot with ggstatsplot」复刻）。

源：https://r-graph-gallery.com/web-violinplot-with-ggstatsplot.html

原页用 ggstatsplot 的 ``ggbetweenstats()`` 画 palmerpenguins 三个企鹅物种的
``bill_length_mm``，并自动标注 p 值 / 检验名 / 样本量等统计信息。本例复刻图的
形态——小提琴 + 箱线 + 抖动散点 + 显著性括号；统计推断层不复刻：不做检验、不做
多重比较，p 值不参与文案，括号文案（``***`` / ``*`` / ``ns``）由调用方给定。

口径（SIL-1248 seq 10，B3-SIGNIF，T1/T3）：

- 括号走内核 ``ggcore.geom.signif.annotate_signif()``：一对比较 = 3 段现有
  ``segment``（左竖 / 横 / 右竖）+ 1 个 ``text``，不新增 IR 图元、不改渲染器；
  输出与核心 ``geom_segment`` + ``annotate`` 手写的等价图逐字节相同
  （内核 tests/test_geom_signif.py 比 SVG / IR）；
- 参考不是 R 的 ggstatsplot，而是同一张图用核心图元手写（T1 口径，内核
  examples/sil1209/signif.py 的 ``plot_10()``，render+check 通过）；
- 数据：不复刻原页的 palmerpenguins，改用三组 × 16 观测的确定性数据
  （Placebo / Low dose / High dose，全文见 data/values.csv，与内核证据逐值一致）；
  抖动用固定偏移 ``((index % 5) - 2) * 0.06`` 代替随机数，同一条数据两次构建的
  IR 逐字节相同；
- ggstatsplot 自己的字体 / 主题（Roboto / Lobster Two、统计副标题）不复刻，
  主题用 ``theme_minimal()``。
"""

from ggcore.plot import (
    aes,
    annotate_signif,
    geom_boxplot,
    geom_point,
    geom_violin,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme_minimal,
)
from ggio.frame import to_column_table

#: 6.0 × 4.0 英寸，与内核复刻同幅。
SIZE = [6.0, 4.0]

#: x 轴三组的显示标签（x 位置是连续标度上的 1 / 2 / 3）。
GROUP_LABELS = ["Placebo", "Low dose", "High dose"]

#: 三组数据（确定性、无随机数；每组 16 个观测），与内核
#: examples/sil1209/signif.py 的 ROW10_VALUES 逐值一致（全文见 data/values.csv）。
GROUP_VALUES = {
    1: [3.9, 4.0, 4.2, 4.4, 4.5, 4.7, 4.8, 5.0, 5.1, 5.2, 5.3, 5.5, 5.6, 5.8, 6.0, 6.4],
    2: [4.8, 5.0, 5.2, 5.5, 5.7, 5.9, 6.0, 6.2, 6.3, 6.5, 6.7, 6.8, 7.0, 7.2, 7.5, 8.2],
    3: [5.6, 5.9, 6.1, 6.4, 6.6, 6.8, 7.0, 7.2, 7.4, 7.6, 7.8, 8.0, 8.3, 8.6, 9.1, 9.8],
}

#: 三对显著性括号：(x1, x2, y, height, label, p)。p 只记录、不参与文案
#: （内核不按 p 改文案；符号映射是调用方的策略）。
BRACKETS = (
    (1.0, 2.0, 9.9, 0.55, "***", 0.0004),
    (2.0, 3.0, 9.9, 0.55, "*", 0.012),
    (1.0, 3.0, 10.8, 0.3, "ns", 0.21),
)

XI = "#1F4E79"
FILL = "#9ECAE1"


def build():
    rows = [(group, value) for group, values in GROUP_VALUES.items() for value in values]
    data = to_column_table(
        {
            "x": [group for group, _ in rows],
            "value": [value for _, value in rows],
            # 固定偏移代替随机抖动：同一条数据两次构建的 IR 必须逐字节相同。
            "xj": [group + ((index % 5) - 2) * 0.06 for index, (group, _) in enumerate(rows)],
        }
    )
    plot = (
        ggplot(data, aes(x="x", y="value", group="x"))
        + geom_violin(fill=FILL, colour=XI, alpha=0.85, width=0.75)
        + geom_boxplot(width=0.12, fill="white", colour=XI)
        + geom_point(aes(x="xj"), shape=21, size=2.2, fill=XI, colour="white", stroke=0.4)
        + scale_x_continuous(
            breaks=[1, 2, 3], labels=GROUP_LABELS, limits=(0.35, 3.65), expand=(0, 0)
        )
        + scale_y_continuous(limits=(0, 11.6), expand=(0, 0))
        + labs(x=None, y="Response (a.u.)")
        + theme_minimal()
    )
    for x1, x2, y, height, label, p in BRACKETS:
        plot = plot + annotate_signif(x1, x2, y, p, label, height=height)
    return {"plot": plot, "size": SIZE}