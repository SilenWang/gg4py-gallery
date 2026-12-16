"""图形示例：基础凹凸图（R Graph Gallery #408 复刻）。

源：https://r-graph-gallery.com/408-basic-bump-plot.html
原图：ggbump 的 `geom_bump()`，3 个门店 2019–2021 的销量名次变化。

口径：geom 用内核 v0.1.2 新增的 `geom_bump`（SIL-1221，logistic 平滑的
名次连线，对拍 ggbump ≤ 0.15 pt）+ `geom_point` 画名次节点。原页数据是
3 个门店的销量（y 轴不反转也能读），这里按内核证据脚本的口径做名次版：
6 支队伍 2019–2023 五个赛季的名次（1 = 第一），y 轴反转（`scale_y_reverse`），
名次越高线越靠上；x 轴只在这五个年份出刻度。数据逐值内联（见 data/ranks.csv）。
SIL-1248 seq 107，内核证据 examples/sil1209/geom_1221.py 的 plot_107()。
"""

from ggcore.plot import (
    aes,
    geom_bump,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_reverse,
    theme_minimal,
)
from ggio.frame import to_column_table

SIZE = [4, 3]
PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2", "#FF9DA6"]
YEARS = [2019, 2020, 2021, 2022, 2023]
TEAMS = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta"]
#: 名次（1 = 第一）；每行一个年份、每列一支队伍；与 data/ranks.csv 同一份。
RANKS = [
    [1, 2, 3, 4, 5, 6],
    [1, 3, 2, 5, 4, 6],
    [2, 1, 3, 6, 4, 5],
    [2, 3, 1, 5, 6, 4],
    [3, 2, 4, 1, 5, 6],
]


def build():
    rows = {"year": [], "team": [], "rank": []}
    for row, ranks in enumerate(RANKS):
        for team, rank in zip(TEAMS, ranks):
            rows["year"].append(float(YEARS[row]))
            rows["team"].append(team)
            rows["rank"].append(float(rank))

    p = (
        ggplot(to_column_table(rows), aes(x="year", y="rank", colour="team"))
        + geom_bump(linewidth=1.1)
        + geom_point(size=2.6)
        + scale_x_continuous(breaks=YEARS, limits=(2018.7, 2023.3), expand=(0, 0))
        + scale_y_reverse(breaks=[1, 2, 3, 4, 5, 6])
        + scale_colour_manual(values=dict(zip(TEAMS, PALETTE[: len(TEAMS)])))
        + labs(title="Basic bump plot", x=None, y="rank", colour=None)
        + theme_minimal()
    )
    return {"plot": p, "size": SIZE}