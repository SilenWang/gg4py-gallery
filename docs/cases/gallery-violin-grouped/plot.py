"""图形示例：分组小提琴图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/violin_grouped_ggplot2.html
原图：`geom_violin(position = "dodge", alpha = 0.5)`，按性别分色、按星期分组。

口径：数据来自原页引用的 tips CSV（`data/tips.csv`，244 行，tip% 保留一位小数），
内联进本文件以便浏览器编辑器直接运行；`theme_ipsum()` 用 `theme_minimal()` 近似。
"""

import csv
from io import StringIO

from ggcore.plot import (
    aes,
    geom_violin,
    ggplot,
    labs,
    scale_fill_viridis_d,
    scale_x_discrete,
    scale_y_continuous,
)
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

DATA_CSV = """day,sex,tip_pct
Sun,Female,5.9
Sun,Male,16.1
Sun,Male,16.7
Sun,Male,14.0
Sun,Female,14.7
Sun,Male,18.6
Sun,Male,22.8
Sun,Male,11.6
Sun,Male,13.0
Sun,Male,21.9
Sun,Male,16.7
Sun,Female,14.2
Sun,Male,10.2
Sun,Male,16.3
Sun,Female,20.4
Sun,Male,18.2
Sun,Female,16.2
Sun,Male,22.8
Sun,Female,20.6
Sat,Male,16.2
Sat,Male,22.8
Sat,Female,13.6
Sat,Female,14.1
Sat,Male,19.2
Sat,Male,16.0
Sat,Male,13.1
Sat,Male,15.0
Sat,Male,15.8
Sat,Male,19.8
Sat,Female,15.3
Sat,Male,15.2
Sat,Male,13.6
Sat,Female,19.9
Sat,Female,11.8
Sat,Male,18.4
Sat,Male,15.0
Sat,Male,12.3
Sat,Female,18.1
Sat,Male,12.4
Sat,Male,16.0
Sat,Male,14.0
Sun,Male,14.5
Sun,Male,22.0
Sun,Male,13.6
Sun,Male,18.4
Sun,Male,16.4
Sun,Male,22.5
Sun,Male,18.5
Sun,Male,7.2
Sun,Male,16.6
Sun,Male,19.9
Sun,Female,25.3
Sun,Female,14.9
Sun,Male,15.7
Sun,Male,17.0
Sun,Male,18.0
Sat,Male,7.9
Sat,Female,5.7
Sat,Male,15.7
Sat,Male,13.9
Sat,Male,15.8
Sat,Male,14.5
Sat,Male,18.0
Sat,Male,20.6
Sat,Male,15.0
Sat,Male,15.7
Sat,Female,15.0
Sat,Female,32.6
Sat,Male,9.9
Sat,Male,13.9
Sat,Male,16.4
Sat,Female,17.6
Sat,Female,11.7
Sat,Female,19.8
Sat,Female,14.9
Sat,Male,11.9
Sat,Male,17.2
Thur,Male,14.7
Thur,Male,13.2
Thur,Male,15.7
Thur,Male,15.4
Thur,Male,20.4
Thur,Female,18.2
Thur,Male,15.3
Thur,Male,12.7
Thur,Female,14.8
Thur,Male,15.3
Thur,Male,21.9
Thur,Male,23.7
Thur,Male,14.2
Fri,Male,10.4
Fri,Male,15.6
Fri,Female,17.4
Fri,Female,26.3
Fri,Female,14.3
Fri,Male,11.8
Fri,Male,14.7
Fri,Male,12.5
Fri,Male,14.3
Fri,Male,12.0
Fri,Female,22.0
Fri,Female,19.5
Sat,Female,5.6
Sat,Female,15.5
Sat,Female,19.5
Sat,Male,10.7
Sat,Male,19.8
Sat,Male,17.0
Sat,Male,20.6
Sat,Female,28.0
Sat,Male,21.4
Sat,Female,13.8
Sun,Male,10.5
Sun,Male,10.6
Sun,Female,15.6
Sun,Female,20.2
Sun,Male,16.9
Thur,Female,14.1
Thur,Female,14.5
Thur,Female,12.1
Thur,Male,19.8
Thur,Female,12.5
Thur,Male,17.5
Thur,Male,12.5
Thur,Female,20.2
Thur,Female,14.1
Thur,Male,17.4
Thur,Female,13.8
Thur,Female,17.6
Thur,Male,9.6
Thur,Male,7.9
Thur,Female,14.0
Thur,Female,13.4
Thur,Female,16.3
Thur,Female,17.8
Thur,Female,14.7
Thur,Female,19.4
Thur,Female,14.1
Thur,Male,12.5
Thur,Female,20.9
Thur,Female,20.0
Thur,Male,19.5
Thur,Male,12.1
Thur,Female,18.5
Thur,Female,14.0
Thur,Female,18.0
Thur,Female,7.3
Thur,Female,13.7
Thur,Male,17.7
Thur,Male,26.6
Sun,Male,17.8
Sun,Male,15.2
Sun,Male,15.9
Sun,Male,8.1
Sun,Male,10.1
Sun,Female,17.2
Sun,Male,10.4
Sun,Female,15.0
Sun,Female,19.5
Sun,Male,12.1
Sun,Male,16.3
Sun,Male,19.7
Sun,Female,12.3
Sun,Male,14.5
Sun,Female,17.1
Sun,Male,14.2
Sun,Male,10.8
Sun,Male,14.2
Sat,Female,15.2
Sat,Female,18.8
Sat,Male,19.7
Sat,Male,20.0
Sun,Male,71.0
Sun,Male,10.0
Sun,Male,23.8
Sun,Male,9.5
Sun,Male,11.2
Sun,Male,13.8
Sun,Female,41.7
Sun,Male,10.3
Sun,Male,10.6
Sun,Male,24.2
Sun,Male,7.7
Sun,Male,28.1
Sun,Male,7.4
Sun,Male,24.2
Sun,Female,16.7
Sun,Male,6.6
Sun,Female,19.3
Sun,Male,17.3
Sun,Male,9.6
Thur,Female,21.2
Thur,Male,9.0
Thur,Male,13.0
Thur,Male,24.1
Thur,Male,19.0
Thur,Male,19.3
Thur,Female,11.6
Thur,Female,15.4
Thur,Male,14.8
Thur,Male,21.4
Thur,Female,15.8
Thur,Female,15.4
Thur,Female,15.2
Thur,Male,19.5
Thur,Female,19.6
Sat,Male,12.8
Sat,Male,7.7
Sat,Male,8.4
Sat,Female,17.5
Sat,Male,6.7
Sat,Male,19.9
Sat,Male,18.6
Sat,Female,18.8
Sat,Female,23.1
Sat,Female,8.5
Sat,Male,10.7
Sat,Male,12.9
Sat,Male,18.6
Sat,Female,10.3
Fri,Male,18.1
Fri,Female,25.9
Fri,Male,22.4
Fri,Female,18.8
Fri,Male,11.8
Fri,Female,15.4
Fri,Female,19.8
Sat,Male,14.7
Sat,Male,20.5
Sat,Female,13.0
Sat,Male,8.3
Sat,Male,19.1
Sat,Male,29.2
Sat,Male,13.6
Sat,Male,19.3
Sat,Male,12.4
Sat,Male,7.9
Sat,Male,3.6
Sat,Female,13.0
Sat,Male,20.4
Sat,Female,7.4
Sat,Male,8.8
Sat,Male,9.8
Thur,Female,16.0"""

#: 原图把 `day` 重排成这四个水平（`fct_reorder` 之后又显式钉住顺序）。
DAYS = ("Thur", "Fri", "Sat", "Sun")
SIZE = [7, 5]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "day": [row["day"] for row in rows],
            "sex": [row["sex"] for row in rows],
            "tip": [float(row["tip_pct"]) for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="day", y="tip", fill="sex"))
        + geom_violin(position="dodge", alpha=0.5)
        + scale_fill_viridis_d(name="")
        + scale_x_discrete(limits=DAYS)
        + scale_y_continuous(limits=(0, 40))
        + theme_minimal()
        + labs(x="", y="Tip (%)")
    )
    return {"plot": p, "size": SIZE}
