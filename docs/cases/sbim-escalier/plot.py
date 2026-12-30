"""SBIM Graph Gallery「Dose finding · Escalier Plot」复刻示例。

复刻自 SBIM Graph Gallery「Dose finding · Escalier Plot」
（https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/4_dose_finding/escalier_plot/escalier_plot.html）：
24 名患者每人一行（y 轴 Patient ID 1–24，连续刻度每整数一个 break），
入组日期（start）到最后评估日期（end）之间画水平 geom_segment；colour 区分
剂量等级，linetype 区分是否可评估（1 实线 / 3 点线），入组点处画小圆点，
DLT 患者最后评估处画叉（shape 4），线段上方 `d<剂量>` 文本，`theme_light()`。
原页 R 代码：

    escalier_plot <- ggplot(data) +
      geom_point(aes(x = Therapy_Start_Date, y = ID, colour = Dose_Level),
                 size = 1, pch = ".") +
      geom_point(aes(x = Last_Assessment_Date, y = ID, shape = DLT,
                     colour = Dose_Level), size = 1) +
      geom_segment(aes(x = Therapy_Start_Date, y = ID,
                       xend = Last_Assessment_Date, yend = ID,
                       linetype = factor(Evaluable), colour = Dose_Level),
                   size = 1) +
      geom_text(aes(x = Therapy_Start_Date, y = ID,
                    label = paste('d', Dose_Level)), nudge_y = 0.5, size = 2) +
      scale_shape_manual(values = c("1" = 4, "0" = NA),
                         labels = c("1" = "DLT", "0" = "")) +
      scale_linetype_manual(values = c("1" = 1, "0" = 3),
                            labels = c("1" = "Evaluable", "0" = "Non Evaluable")) +
      scale_y_continuous(breaks = seq(min(data$ID), max(data$ID), by = 1)) +
      scale_colour_manual(values = c("#1d4f91", "#FF9800", "#228848",
                                     "#AE2573", "#D14124")) +
      scale_x_date(date_breaks = "3 months", date_labels = "%b \\n %Y") +
      labs(shape = "", linetype = "", color = "Dose Level",
           x = "Date of the Enrollment", y = "Patient ID") +
      theme_light() + theme(...) +
      guides(linetype = guide_legend(order = 3), shape = guide_legend(order = 2),
             colours = guide_legend(order = 1))

口径说明：

- y 轴按 issue 要求走连续刻度：`scale_y_continuous(breaks = 1..24)` 每个
  整数一个 break（绝不用离散轴），与原页 R 代码一致；不加 limits，可视
  范围由数据决定。
- 原页用 `scale_shape_manual(values = c("1" = 4, "0" = NA))` 把非 DLT 患者
  的叉映射成 NA 隐藏；本内核 manual shape 刻度无同义 NA 映射语义，按 issue
  给出的替代做法在数据侧只筛 `dlt == "1"` 的行喂给 DLT 层（DLT_TABLE），
  图例因此只剩一条 DLT 条目，与 NA 方案出图等价。
- `geom_text` 的 `nudge_y` 是内核已知坑（见 docs/guides/geom-segment.toml
  「nudge 类参数」），偏移预计算进数据列 `label_y = ID + 0.5`，文本层映射
  `y = "label_y"`，效果同 R 的 `nudge_y = 0.5`。
- 入组小点 R 用 `pch = "."`，本内核无对应符号，用默认实心圆（pch 19）
  size = 1（mm，与 R 同单位）近似。
- 原页 `scale_colour_manual` 给了 5 个颜色而数据只有 4 个剂量水平
  （2/3/4/5），按 R 无名 values 的顺序取前 4 个（#1d4f91/#FF9800/#228848/
  #AE2573），第 5 个 #D14124 用不上，故 colour 字典只列 4 项。
- 原页 `guides(colours = ...)` 是拼写错误（ggplot2 会忽略），按页面意图
  用 `colour`，order 保持 colour=1、shape=2、linetype=3。
- 原页 `scale_linetype_manual` 的 values 给数字 lty 编号（1/3），但内核
  manual linetype 的数字值经映射落 float 列，`gpar.lty` 校验只认整数/
  样式名/段长序列、拒 float（ViewportError）；改用等价的 R 线型样式名
  `"solid"`/`"dotted"`（即 lty 1/3），出图线型与原页一致。又因内核
  segmentsGrob 的 gpar.lty 每节点一份、取首行值（不按逐行 linetype 拆
  节点），实线/点线拆成两个 geom_segment 层，两层共用同一条 linetype
  刻度，图例仍是 Evaluable / Non Evaluable 两条。
- 图层顺序与 R 调用序不同（R 的 segment 画在点之后）：本例先 segment 后
  点与文本，保证端点圆点与 DLT 叉压在线上方，出图更干净、语义一致。
- 日期轴沿用 `docs/cases/sbim-dlt/plot.py` 的口径：数据侧转
  `datetime.date`，`scale_x_date()` 传 `date_breaks = "3 months"` 与
  `date_labels = "%b \n %Y"`（月份缩写 + 换行 + 年份，同 R 的
  `date_labels`；源码里写一个反斜杠，Python 解析为换行符）。
- 数据为复刻示意数据（非原页数据）：24 行按页面形态内联合成，剂量等级、
  DLT 分布与可评估模式沿用原页（DLT 在第 7/11/12/16/19/20/22/24 位，
  第 23 位不可评估），日期为示意值——每行 end 严格晚于 start，顺带避开
  原页第 21 位 start == end 的零长度线段；未使用 gg4py 内置数据集。
"""

import datetime

from ggcore.plot import (
    aes,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_colour_manual,
    scale_linetype_manual,
    scale_shape_manual,
    scale_x_date,
    scale_y_continuous,
    theme_light,
)
from ggcore.theme import element_blank, element_text, theme
from ggio.frame import to_column_table

# 复刻示意数据：入组日期 / 最后评估日期 / 剂量等级 / 是否可评估 / 是否 DLT，
# 24 名患者（顺序即 Patient ID 1–24，按入组时间先后排列）。
START_DATES = [
    "2014-11-06",
    "2014-12-20",
    "2015-02-05",
    "2015-03-19",
    "2015-05-03",
    "2015-06-15",
    "2015-08-02",
    "2015-09-16",
    "2015-11-01",
    "2015-12-15",
    "2016-01-31",
    "2016-03-16",
    "2016-05-03",
    "2016-06-18",
    "2016-08-04",
    "2016-09-18",
    "2016-11-05",
    "2016-12-21",
    "2017-02-06",
    "2017-03-23",
    "2017-05-10",
    "2017-06-25",
    "2017-08-11",
    "2017-09-29",
]
END_DATES = [
    "2015-01-01",
    "2015-02-07",
    "2015-04-07",
    "2015-05-03",
    "2015-06-25",
    "2015-08-01",
    "2015-10-04",
    "2015-10-28",
    "2015-12-26",
    "2016-02-01",
    "2016-04-06",
    "2016-04-29",
    "2016-06-30",
    "2016-08-03",
    "2016-09-25",
    "2016-11-17",
    "2016-12-18",
    "2017-02-16",
    "2017-03-27",
    "2017-05-24",
    "2017-06-24",
    "2017-08-18",
    "2017-09-27",
    "2017-11-26",
]
DOSE_LEVELS = [
    "2", "2", "3", "4", "4", "4", "5", "4",
    "4", "4", "4", "3", "4", "4", "3", "3",
    "3", "3", "3", "3", "3", "3", "3", "3",
]
EVALUABLE = [
    "1", "1", "1", "1", "1", "1", "1", "1",
    "1", "1", "1", "1", "1", "1", "1", "1",
    "1", "1", "1", "1", "1", "1", "0", "1",
]
DLT = [
    "0", "0", "0", "0", "0", "0", "1", "0",
    "0", "0", "1", "1", "0", "0", "0", "1",
    "0", "0", "1", "1", "0", "1", "0", "1",
]

SIZE = [8, 5]


def build():
    ids = list(range(1, len(START_DATES) + 1))
    starts = [datetime.date.fromisoformat(value) for value in START_DATES]
    ends = [datetime.date.fromisoformat(value) for value in END_DATES]

    def slice_table(rows):
        return to_column_table(
            {
                "id": [ids[index] for index in rows],
                "start": [starts[index] for index in rows],
                "end": [ends[index] for index in rows],
                "dose": [DOSE_LEVELS[index] for index in rows],
                "evaluable": [EVALUABLE[index] for index in rows],
                "dlt": [DLT[index] for index in rows],
                # R 的 paste('d', Dose_Level) 与 nudge_y = 0.5 都预计算成数据列：
                # 文本内容一列、文本 y 偏移一列（内核 nudge 不可靠，见模块 docstring）。
                "dose_label": ["d" + DOSE_LEVELS[index] for index in rows],
                "label_y": [ids[index] + 0.5 for index in rows],
            }
        )

    table = slice_table(range(len(ids)))
    # DLT 叉层：数据侧筛 dlt == "1" 的行（替代原页 "0" → NA 的隐藏技巧）。
    dlt_rows = [index for index, value in enumerate(DLT) if value == "1"]
    dlt_table = slice_table(dlt_rows)
    # 线段层按线型拆两层：内核 segmentsGrob 的 gpar.lty 每节点一份、取首行
    # 值，不按逐行 linetype 拆节点（geom/segment.py _line_gpar 注明「这里不
    # 拆」），实线与点线同层时点线行会被首行实线吞掉。两层仍各自映射
    # linetype="evaluable"，共用同一条 linetype 刻度，图例条目不变。
    solid_table = slice_table(
        [index for index, value in enumerate(EVALUABLE) if value == "1"]
    )
    dotted_table = slice_table(
        [index for index, value in enumerate(EVALUABLE) if value == "0"]
    )
    p = (
        ggplot()
        + geom_segment(
            aes(
                x="start",
                xend="end",
                y="id",
                yend="id",
                colour="dose",
                linetype="evaluable",
            ),
            data=solid_table,
            linewidth=1.0,
        )
        + geom_segment(
            aes(
                x="start",
                xend="end",
                y="id",
                yend="id",
                colour="dose",
                linetype="evaluable",
            ),
            data=dotted_table,
            linewidth=1.0,
        )
        + geom_point(aes(x="start", y="id", colour="dose"), data=table, size=1)
        + geom_point(
            aes(x="end", y="id", shape="dlt", colour="dose"),
            data=dlt_table,
            size=1,
        )
        + geom_text(
            aes(x="start", y="label_y", label="dose_label"),
            data=table,
            size=2,
        )
        + scale_colour_manual(
            values={"2": "#1d4f91", "3": "#FF9800", "4": "#228848", "5": "#AE2573"},
        )
        + scale_linetype_manual(
            # R 原页给数字 lty（1/3），但内核 manual linetype 数字值会落成
            # float 列、gpar.lty 校验拒 float（ViewportError），改用等价的
            # R 线型样式名（solid=lty 1、dotted=lty 3），出图线型一致。
            values={"1": "solid", "0": "dotted"},
            labels={"1": "Evaluable", "0": "Non Evaluable"},
        )
        + scale_shape_manual(values={"1": 4}, labels={"1": "DLT"})
        + scale_x_date(date_breaks="3 months", date_labels="%b \n %Y")
        + scale_y_continuous(breaks=list(range(1, 25)))
        + labs(
            x="Date of the Enrollment",
            y="Patient ID",
            colour="Dose Level",
            shape="",
            linetype="",
        )
        + theme_light()
        + theme(
            **{
                "panel.grid.major.y": element_blank(),
                "panel.grid.minor.y": element_blank(),
                "panel.grid.minor.x": element_blank(),
                "axis.title.x": element_text(size=9),
                "axis.title.y": element_text(size=9),
                "axis.text.y": element_text(size=9),
                "legend.text": element_text(size=9),
            }
        )
        + guides(
            colour=guide_legend(order=1),
            shape=guide_legend(order=2),
            linetype=guide_legend(order=3),
        )
    )
    return {"plot": p, "size": SIZE}