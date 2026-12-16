"""小提琴图 + 统计细节：三组比较的显著性括号（R Graph Gallery「Add statistical details to charts with ggstatsplot」复刻）。

源：https://r-graph-gallery.com/package/ggstatsplot.html

原页是 ggstatsplot 包的总览页：把统计检验的结果直接画进图里。页主示例
``ggbetweenstats()`` 画的是「小提琴 + 箱线 + 抖动散点 + 显著性括号」的组间
比较图。本例复刻这一形态；统计推断层不复刻——不做检验、不做多重比较，p 值
不参与文案，括号文案（``***`` / ``**`` / ``p = 0.041``）由调用方给定。

口径（SIL-1248 seq 84，B3-SIGNIF，T1/T3）：

- 括号走内核 ``ggcore.geom.signif.annotate_signif()``：一对比较 = 3 段现有
  ``segment``（左竖 / 横 / 右竖）+ 1 个 ``text``，不新增 IR 图元、不改渲染器；
  输出与核心 ``geom_segment`` + ``annotate`` 手写的等价图逐字节相同
  （内核 tests/test_geom_signif.py 比 SVG / IR）；括号位置 / 文案与内核证据
  examples/sil1209/signif.py 的 ``ROW84_BRACKETS`` 一致（含 ``p = 0.041``
  这种显式 p 值文案，对应证据里的行 84 柱状版）；
- 参考不是 R 的 ggstatsplot，而是同一张图用核心图元手写的等价图（T1 口径）；
  seq 10 的小提琴显著性版（``plot_10()`` 形态）已由
  docs/cases/gallery-violin-signif 覆盖，本例按预分配的 case-id / family
  （gallery-violin-stats / geom-violin）做组间比较的小提琴 + 统计细节版；
- 数据：不复刻原页的 mtcars，改用按证据行 84 的三组均值（Control 3.2 /
  Drug A 5.8 / Drug B 7.4，即 ROW84_MEANS）构造的确定性观测——每组 16 个
  观测 = 均值 + 一组和为 0 的固定对称偏移，组均值与证据逐值一致；抖动用固定
  偏移 ``((index % 5) - 2) * 0.06`` 代替随机数，同一条数据两次构建的 IR 逐
  字节相同；
- ggstatsplot 自己的字体 / 主题（统计副标题、检验名标注）不复刻，主题用
  ``theme_minimal()``。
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

#: x 轴三组的显示标签（与内核证据 signif.py 的 BAR_LABELS 一致）。
GROUP_LABELS = ["Control", "Drug A", "Drug B"]

#: 三组观测（确定性、无随机数；每组 16 个）= 证据行 84 的组均值
#: （ROW84_MEANS = 3.2 / 5.8 / 7.4）+ 一组和为 0 的固定对称偏移，
#: 组均值与证据逐值一致。
GROUP_VALUES = {
    1: [2.3, 2.5, 2.7, 2.8, 2.9, 3.0, 3.1, 3.15, 3.25, 3.3, 3.4, 3.5, 3.6, 3.7, 3.9, 4.1],
    2: [4.9, 5.1, 5.3, 5.4, 5.5, 5.6, 5.7, 5.75, 5.85, 5.9, 6.0, 6.1, 6.2, 6.3, 6.5, 6.7],
    3: [6.5, 6.7, 6.9, 7.0, 7.1, 7.2, 7.3, 7.35, 7.45, 7.5, 7.6, 7.7, 7.8, 7.9, 8.1, 8.3],
}

#: 三对显著性括号：(x1, x2, y, height, label, p)，位置与文案同内核证据
#: signif.py 的 ROW84_BRACKETS（含显式 p 值文案）。p 只记录、不参与文案
#: （内核不按 p 改文案；符号映射是调用方的策略）。
BRACKETS = (
    (1.0, 2.0, 8.4, 0.5, "***", 0.0001),
    (2.0, 3.0, 8.4, 0.5, "**", 0.002),
    (1.0, 3.0, 9.2, 0.35, "p = 0.041", 0.041),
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
        + scale_y_continuous(limits=(0, 10.4), expand=(0, 0))
        + labs(x=None, y="Score (a.u.)")
        + theme_minimal()
    )
    for x1, x2, y, height, label, p in BRACKETS:
        plot = plot + annotate_signif(x1, x2, y, p, label, height=height)
    return {"plot": plot, "size": SIZE}