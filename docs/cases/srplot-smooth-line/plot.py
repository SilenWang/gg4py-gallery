"""平滑曲线（SRplot 001）：一周每日步数，点之间用 loess 平滑。

SRplot 用两点间插值把折线抹圆；这里用 `geom_smooth(method = "loess", se = FALSE)`
近似同一条曲线，原始观测仍以带白描边的圆点标出。
"""

from ggcore.plot import (
    aes,
    geom_point,
    geom_smooth,
    ggplot,
    labs,
    scale_x_continuous,
)
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

DATA = {
    "day": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0],
    "steps": [820.0, 932.0, 901.0, 934.0, 1290.0, 1330.0, 1320.0],
}


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="day", y="steps"))
        + geom_smooth(
            method="loess",
            se=False,
            colour="#C23531",
            linewidth=2.0 / 2.845276,
        )
        + geom_point(size=4, shape=21, fill="#C23531", colour="white", stroke=0.6)
        + scale_x_continuous(breaks=[1, 2, 3, 4, 5, 6, 7], labels=DAYS)
        + labs(x="Days", y="Steps")
        + theme_minimal()
    )
    return {"plot": p, "size": [6.0, 5.0]}
