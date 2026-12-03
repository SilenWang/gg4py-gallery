"""瀑布图（SRplot 011）：total 起、逐日扣减、final 收尾。

geom_col 只能从 0 起画，瀑布图的每根条是「一段区间」，所以用
`geom_rect()` 显式给 xmin/xmax/ymin/ymax；`scale_fill_gradient2()` 把
累积余额映射成红 → 绿 → 蓝的三段渐变（SRplot 表单的 start / middle / end color）。
"""

from ggcore.plot import (
    aes,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import theme, theme_minimal
from ggio.frame import to_column_table

STEPS = ["total", "day1", "day2", "day3", "day4", "day5", "day6", "day7", "final"]
#: 页面 demo：total 100，day1–day7 各扣 10/8/12/5/7/9/8，final 41。
DELTAS = [100.0, -10.0, -8.0, -12.0, -5.0, -7.0, -9.0, -8.0, 41.0]
LEVELS = [100.0, 90.0, 82.0, 70.0, 65.0, 58.0, 49.0, 41.0, 41.0]


def rows():
    bottoms = [0.0, 90.0, 82.0, 70.0, 65.0, 58.0, 49.0, 41.0, 0.0]
    tops = [100.0, 100.0, 90.0, 82.0, 70.0, 65.0, 58.0, 49.0, 41.0]
    centres = list(range(1, len(STEPS) + 1))
    # 文字压在条形内：total 与 final 是中段高度，逐日条取区间中点。
    label_y = [50.0, 95.0, 86.0, 76.0, 67.5, 61.5, 53.5, 45.0, 20.0]
    data = {
        "xmin": [centre - 0.35 for centre in centres],
        "xmax": [centre + 0.35 for centre in centres],
        "ymin": bottoms,
        "ymax": tops,
        "level": LEVELS,
        "x": centres,
        "label_y": label_y,
        "label": [f"{delta:g}" for delta in DELTAS],
        "step": STEPS,
    }
    # total / final 的条是深色（蓝 / 红），标签用白色；中间七日条是浅色渐变，用深灰。
    white = [0, len(STEPS) - 1]
    dark = [index for index in range(len(STEPS)) if index not in white]
    return data, white, dark


def build():
    data, white, dark = rows()
    table = to_column_table(data)
    white_rows = to_column_table({key: [value[i] for i in white] for key, value in data.items()})
    dark_rows = to_column_table({key: [value[i] for i in dark] for key, value in data.items()})
    p = (
        ggplot(table)
        + geom_rect(
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="level"),
        )
        + scale_fill_gradient2(
            low="#FF0000",
            mid="#00FF00",
            high="#0000FF",
            midpoint=70.0,
            guide=None,
        )
        + geom_text(
            data=white_rows,
            mapping=aes(x="x", y="label_y", label="label"),
            colour="white",
            size=3.5,
        )
        + geom_text(
            data=dark_rows,
            mapping=aes(x="x", y="label_y", label="label"),
            colour="#333333",
            size=3.5,
        )
        + scale_x_continuous(
            breaks=list(range(1, len(STEPS) + 1)),
            labels=STEPS,
        )
        + scale_y_continuous(expand=(0, 0.04))
        + labs(x=None, y="money", title="Waterfall")
        + theme_minimal()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": [6.5, 5.0]}
