"""SBIM Graph Gallery「Dose finding · DLT Plot」复刻示例。

复刻自 SBIM Graph Gallery「Dose finding · DLT Plot」
（https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/4_dose_finding/DLT_plot/dlt_plot.html）：
24 名患者按入组日期（x 轴日期）与分配剂量等级（y 轴离散 2/3/4/5）画点，
颜色区分是否发生 DLT（#1d4f91 / #D14124），`theme_light()`。原页 R 代码：

    ggplot(data, aes(x = Therapy_Start_Date, y = factor(Dose_Level),
                     colour = factor(DLT))) +
      geom_point(size = 2) +
      scale_x_date(name = "Treatment date", date_breaks = "2 months",
                   date_labels = "%b \\n %Y") +
      labs(color = "", shape = "", y = "Assigned dose level") +
      scale_color_manual(values = c("0" = "#1d4f91", "1" = "#D14124"),
                         labels = c("Non-DLT", "DLT")) +
      theme_light() + theme(...)

口径说明：

- y 轴照原页 `factor(Dose_Level)` 取字符串 "2"–"5"，离散刻度按字典序
  排成 2/3/4/5，与数值序一致。
- 日期轴沿用 `docs/cases/gallery-time-series/plot.py` 的写法：数据侧转
  `datetime.date`，`scale_x_date()` 传 `date_breaks = "2 months"`（日历
  对齐的 2 月刻度）与 `date_labels = "%b \\n %Y"`（月份缩写 + 换行 + 年份，
  同 R 的 `date_labels`）。`scale_x_date()` 不接受 Date 对象 limits，可视
  范围由数据本身决定（2014-11 至 2017-09），无需过滤。
- 原页 R 代码里 x 轴标题走 `scale_x_date(name = ...)`，内核 scale 不消费
  `name` 参数，改用 `labs(x = "Treatment date")`，效果等价。
- 页面文字说点会「自动抖动避免重叠」，但原页 R 代码并未调用 jitter；本例
  同剂量的相邻入组间隔均 ≥ 20 天，size = 2（mm，与 R 同单位）的点互不
  重叠，故不加 `position_jitter`，保持与原页代码一致。
- 数据为复刻示意数据（非原页数据）：24 行按页面形态内联合成（剂量递增与
  DLT 分布沿用原页模式，日期为示意值），未使用 gg4py 内置数据集。
"""

import datetime

from ggcore.plot import (
    aes,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_date,
    theme_light,
)
from ggcore.theme import element_blank, element_text, theme
from ggio.frame import to_column_table

# 复刻示意数据：入组日期 / 分配剂量等级 / 是否 DLT，24 名患者。
ENROLLMENT_DATES = [
    "2014-11-12",
    "2014-12-09",
    "2015-01-14",
    "2015-02-18",
    "2015-03-25",
    "2015-04-29",
    "2015-06-03",
    "2015-08-11",
    "2015-09-16",
    "2016-01-13",
    "2016-02-17",
    "2016-03-23",
    "2016-04-27",
    "2016-06-08",
    "2016-07-20",
    "2016-09-07",
    "2016-10-19",
    "2017-01-25",
    "2017-03-15",
    "2017-05-03",
    "2017-06-21",
    "2017-07-26",
    "2017-08-30",
    "2017-09-27",
]
DOSE_LEVELS = [
    "2", "2", "3", "4", "4", "4", "5", "4",
    "4", "4", "4", "3", "4", "4", "3", "3",
    "3", "3", "3", "3", "3", "3", "3", "3",
]
DLT = [
    "0", "0", "0", "0", "0", "0", "1", "0",
    "0", "0", "1", "1", "0", "0", "0", "1",
    "0", "0", "1", "1", "0", "1", "0", "0",
]

SIZE = [7, 5]


def build():
    table = to_column_table(
        {
            "date": [datetime.date.fromisoformat(value) for value in ENROLLMENT_DATES],
            "dose": DOSE_LEVELS,
            "dlt": DLT,
        }
    )
    p = (
        ggplot(table, aes(x="date", y="dose", colour="dlt"))
        + geom_point(size=2)
        + scale_x_date(date_breaks="2 months", date_labels="%b \n %Y")
        + labs(x="Treatment date", y="Assigned dose level", colour="")
        + scale_colour_manual(
            values={"0": "#1d4f91", "1": "#D14124"},
            labels=["Non-DLT", "DLT"],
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
                "legend.title": element_blank(),
                "legend.text": element_text(size=9),
            }
        )
    )
    return {"plot": p, "size": SIZE}