"""图形示例：带连接线的箱线图（配对 cancer / normal 表达量，SRplot 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_boxplot_with_connection_lines_047_en
页面 demo 数据（`047_paired_connection_box_sample_data_en.xlsx`）10 对样本：
sample / cancer / normal 三列（同一病人肿瘤与癌旁组织的 log2 表达量配对值）。

口径（SIL-1248 seq 168，「数据侧预计算即可」，T3 降级）：

- 数据为页面 demo 逐值内联（10 对，全量即页面所给样本）；箱线图的统计量
  （q1 / median / q3 / whisker）由内核 `geom_boxplot()` 计算，无需数据侧预算。
- 连接线把同一配对样本的两个值连起来：长表里每个样本两行（cancer x=1 /
  normal x=2），`geom_line(group="sample")` 逐对连线——与内核无关的纯绘图
  形态，无统计预算。
- T3 降级：页面的 Wilcoxon / t 检验与 p 值标注是可选项，不复刻；box width /
  连接线颜色取静态缺省（宽 0.5、灰线）。NPG 配色（cancer #E64B35 /
  normal #4DBBD5），theme_bw，y 轴标签用页面缺省 "Expression"。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_boxplot,
    geom_line,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    theme_bw,
)

# 页面 demo 数据：(样本名, cancer 值, normal 值)，逐值内联。
PAIRS = [
    ('s1', 7.6518, 8.6217),
    ('s2', 7.5842, 8.6228),
    ('s3', 7.5977, 8.4350),
    ('s4', 7.7415, 8.6221),
    ('s5', 7.9212, 8.7649),
    ('s6', 7.6286, 8.7445),
    ('s7', 7.4363, 8.7245),
    ('s8', 7.5430, 8.5883),
    ('s9', 7.6879, 8.6195),
    ('s10', 7.6051, 8.4643),
]


GROUPS = ("cancer", "normal")
GROUP_INDEX = {group: number for number, group in enumerate(GROUPS)}
SAMPLE_INDEX = {name: number for number, (name, _, _) in enumerate(PAIRS)}
FILL = {"cancer": "#E64B35", "normal": "#4DBBD5"}


def _table():
    samples, groups, xs, values = [], [], [], []
    for name, cancer, normal in PAIRS:
        for group, x, value in (("cancer", 1.0, cancer), ("normal", 2.0, normal)):
            samples.append(SAMPLE_INDEX[name])
            groups.append(GROUP_INDEX[group])
            xs.append(x)
            values.append(value)
    return ColumnTable(
        [
            ("sample", Column("categorical", samples, levels=tuple(SAMPLE_INDEX))),
            ("group", Column("categorical", groups, levels=GROUPS)),
            ("x", Column("float", xs)),
            ("value", Column("float", values)),
        ]
    )


DATA = _table()

SIZE = [7.0, 5.0]


def build():
    plot = (
        ggplot(DATA, aes(x="x", y="value"))
        + geom_line(aes(group="sample"), colour="grey55", linewidth=0.6)
        + geom_boxplot(aes(fill="group"), width=0.5)
        + scale_fill_manual(values=FILL)
        + scale_x_continuous(
            breaks=(1.0, 2.0), labels=("cancer", "normal"), limits=(0.5, 2.5), expand=(0, 0)
        )
        + labs(x=None, y="Expression", fill="group")
        + theme_bw()
    )
    return {"plot": plot, "size": SIZE}
