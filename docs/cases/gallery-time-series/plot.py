"""图形示例：带日期轴的时间序列（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/279-plotting-time-series-with-ggplot2.html
原图（第三个变体）：`day = as.Date("2017-06-14") - 0:364`、
`value = runif(365) + seq(-140, 224)^2 / 10000`，
`geom_line(color = "steelblue") + geom_point()` + `theme_ipsum()` +
`scale_x_date(limit = c(as.Date("2017-01-01"), as.Date("2017-02-11")))` +
`ylim(0, 1.5)`，x 轴标签旋转 60°。

口径：`runif()` 固定种子；`theme_ipsum()` 用 `theme_minimal()` 近似；
`ylim(0, 1.5)` 写成 `scale_y_continuous(limits = c(0, 1.5))`；gg4py 的
`scale_x_date()` 暂不接受 Date 对象的 `limits`，可视区间用数据过滤到
2017-01-01–2017-02-11 等价实现（`data/time-series.csv` 只存这 42 天）。
"""

import csv
import datetime
from io import StringIO

from ggcore.plot import (
    aes,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_x_date,
    scale_y_continuous,
)
from ggcore.theme import element_text, theme, theme_minimal
from ggio.frame import to_column_table

DATA_CSV = """day,value
2017-01-01,0.958014
2017-01-02,0.6699
2017-01-03,0.209022
2017-01-04,0.552493
2017-01-05,0.606636
2017-01-06,0.54084
2017-01-07,0.064213
2017-01-08,0.585049
2017-01-09,0.651808
2017-01-10,0.084516
2017-01-11,0.460199
2017-01-12,0.161097
2017-01-13,0.645412
2017-01-14,0.52989
2017-01-15,0.296945
2017-01-16,0.060484
2017-01-17,0.993576
2017-01-18,0.535208
2017-01-19,0.310766
2017-01-20,0.660427
2017-01-21,0.173639
2017-01-22,0.941044
2017-01-23,0.163021
2017-01-24,0.653703
2017-01-25,0.312548
2017-01-26,0.467753
2017-01-27,0.801615
2017-01-28,0.30893
2017-01-29,0.721954
2017-01-30,0.523136
2017-01-31,0.473796
2017-02-01,0.352886
2017-02-02,0.357217
2017-02-03,0.047929
2017-02-04,0.110173
2017-02-05,1.003056
2017-02-06,0.432867
2017-02-07,0.634349
2017-02-08,0.038639
2017-02-09,0.778991
2017-02-10,0.111843
2017-02-11,0.47708
"""

SIZE = [7, 5]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "day": [datetime.date.fromisoformat(row["day"]) for row in rows],
            "value": [float(row["value"]) for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="day", y="value"))
        + geom_line(colour="steelblue")
        + geom_point()
        + scale_x_date()
        + scale_y_continuous(limits=(0, 1.5))
        + theme_minimal()
        + theme(**{"axis.text.x": element_text(angle=60, hjust=1)})
        + labs(x="")
    )
    return {"plot": p, "size": SIZE}
