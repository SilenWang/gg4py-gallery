"""图形示例：高亮凹凸图（R Graph Gallery「Bump plot with highlights」复刻）。

源：https://r-graph-gallery.com/web-bump-plot-with-highlights.html
原页教学点是「凹凸图里如何高亮特定的线，避免面条图」。

口径：geom 用内核 v0.1.2 新增的 `geom_bump`（SIL-1221，logistic 平滑的
名次连线）+ `geom_point` + `geom_text`，与内核证据脚本 plot_109() 同一条。
这里按内核证据脚本的口径做名次版：6 支队伍 2019–2023 五个赛季的名次
（1 = 第一），6 条底线用浅灰（`#CFCFCF`，图例不显示），只把 Alpha /
Delta 高亮成粗线 + 名次节点 + 线末队伍名（hjust=0）；
`scale_colour_manual` 用 `limits` 把图例限制在两个高亮队伍。y 轴反转
（`scale_y_reverse`），名次越高线越靠上；x 轴只在这五个年份出刻度，右
边界扩到 2024.3 给线末标签留位。数据逐值内联（见 data/ranks.csv）。
SIL-1248 seq 109，内核证据 examples/sil1209/geom_1221.py 的 plot_109()。
"""

from ggcore.plot import (
    aes,
    geom_bump,
    geom_point,
    geom_text,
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
#: 高亮的队伍（原页教学点：突出特定的线）。
HIGHLIGHT = ["Alpha", "Delta"]


def build():
    rows = {"year": [], "team": [], "rank": []}
    for row, ranks in enumerate(RANKS):
        for team, rank in zip(TEAMS, ranks, strict=True):
            rows["year"].append(float(YEARS[row]))
            rows["team"].append(team)
            rows["rank"].append(float(rank))

    # 高亮子集：只保留 HIGHLIGHT 两队的行（与内核 plot_109 同一条筛选）。
    keep = [index for index, team in enumerate(rows["team"]) if team in HIGHLIGHT]
    highlighted = {name: [rows[name][index] for index in keep] for name in rows}

    # 线末标签：高亮队伍在最后一个赛季（2023.12，右边距留白内）的位置。
    label_rows = {"year": [], "rank": [], "team": []}
    for team in HIGHLIGHT:
        column = TEAMS.index(team)
        label_rows["year"].append(2023.12)
        label_rows["rank"].append(float(RANKS[-1][column]))
        label_rows["team"].append(team)

    plot = (
        ggplot(to_column_table(rows), aes(x="year", y="rank", colour="team"))
        + geom_bump(colour="#CFCFCF", linewidth=1.4, show_legend=False)
        + geom_bump(data=to_column_table(highlighted), linewidth=2.0)
        + geom_point(
            data=to_column_table(highlighted),
            mapping=aes(x="year", y="rank", colour="team"),
            size=2.8,
        )
        + geom_text(
            data=to_column_table(label_rows),
            mapping=aes(x="year", y="rank", label="team", colour="team"),
            hjust=0,
            size=3.0,
            show_legend=False,
        )
        + scale_x_continuous(breaks=YEARS, limits=(2018.7, 2024.3), expand=(0, 0))
        + scale_y_reverse(breaks=[1, 2, 3, 4, 5, 6])
        + scale_colour_manual(
            values={"Alpha": PALETTE[0], "Delta": PALETTE[3]}, limits=HIGHLIGHT
        )
        + labs(title="Bump plot with highlights", x=None, y="rank", colour=None)
        + theme_minimal()
    )
    return {"plot": plot, "size": SIZE}