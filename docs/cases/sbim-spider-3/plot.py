"""SBIM Graph Gallery Spider Plot · 3_spider（显示患者 ID）复刻：基础蜘蛛图上对每位患者取最大 week 的记录加 ID 标签。

数据直接照抄参考页 3_spider 的 45 行内联长表（ID、sum、RECIST、lesion、week），
changebsl = 100*(sum - first(sum))/first(sum) 按 ID 分组在数据侧预算（NaN 置 0）。
标签表在数据侧过滤出每位患者 week == max(week) 的记录，geom_text(hjust = -1) 放在终点右侧（默认 size = 3.88）；
基础图形口径同 1_spider：labs(x="Time", y="Change from Baseline (%)", colour=" ")；
scale_colour_manual(PD/PR/SD = #1d4f91 / #FF9800 / #228848)；theme_bw + 去次/主网格与面板底色；
标题、轴文字、图例文字 16pt；标题 "Spider Plot" 居中于面板上方（内核 plot.title hjust=0.5 锚点缺陷，按仓库先例改用 annotate 绘制，见 notes）；图幅 7 × 5 in。"""

import csv
from io import StringIO

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    annotate,
    coord_cartesian,
    geom_line,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_text, margin, theme, theme_bw

SIZE = [7, 5]

RECIST_LEVELS = ("PD", "PR", "SD")
RECIST_COLOURS = {"PD": "#1d4f91", "PR": "#FF9800", "SD": "#228848"}

DATA_CSV = """id,sum,recist,lesion,week
1,45,PD,0,0
1,56,PD,0,9
2,28,PD,1,0
2,28,PD,1,9
3,79,PD,1,0
3,72,PD,1,9
3,67,PD,1,18
3,75,PD,1,27
3,77,PD,1,36
3,77,PD,1,45
3,75,PD,1,54
3,71,PD,1,63
3,74,PD,1,72
3,74,PD,1,81
3,71,PD,1,90
3,72,PD,1,99
5,69,PD,1,0
5,79,PD,1,9
6,27,SD,0,0
6,28,SD,0,9
7,15,PD,1,0
7,21,PD,1,9
15,43,PD,1,0
15,43,PD,1,9
17,27,SD,0,0
17,32,SD,0,9
19,32.6,SD,0,0
19,38,SD,0,9
20,131,PD,1,0
20,142,PD,1,9
21,27,SD,0,0
21,26,SD,0,9
21,31,SD,0,18
22,90,PD,0,0
22,109,PD,0,9
24,83,PD,1,0
24,71,PD,1,9
25,166,PR,0,0
25,45,PR,0,9
25,46,PR,0,18
25,46,PR,0,27
25,44,PR,0,36
25,46,PR,0,45
25,48,PR,0,54
25,47,PR,0,63
"""


def _factor(values, levels):
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


def _rows():
    rows = []
    for row in csv.DictReader(StringIO(DATA_CSV)):
        rows.append(
            {
                "id": row["id"],
                "sum": float(row["sum"]),
                "recist": row["recist"],
                "lesion": int(row["lesion"]),
                "week": float(row["week"]),
            }
        )
    return rows


def _baselines(rows):
    """R 的 group_by(ID) %>% arrange(ID, week) %>% first(sum)：每个 ID 最小 week 的 sum。"""
    base = {}
    for row in sorted(rows, key=lambda item: (item["id"], item["week"])):
        base.setdefault(row["id"], row["sum"])
    return base


def _pct(row, base):
    """changebsl = 100*(sum - first(sum))/first(sum)；分母为 0 时按参考页把 NaN 置 0。"""
    first = base[row["id"]]
    if first == 0:
        return 0.0
    return 100.0 * (row["sum"] - first) / first


def _table():
    rows = _rows()
    base = _baselines(rows)
    ids = [row["id"] for row in rows]
    return ColumnTable(
        [
            ("id", _factor(ids, sorted(set(ids), key=float))),
            ("week", Column("float", [row["week"] for row in rows])),
            ("pct", Column("float", [_pct(row, base) for row in rows])),
            ("recist", _factor([row["recist"] for row in rows], RECIST_LEVELS)),
            ("lesion", _factor([str(row["lesion"]) for row in rows], ("0", "1"))),
        ]
    )


def _label_table():
    """每位患者 week == max(week) 的记录（R 的 group_by(ID) %>% filter(week == max(week))）。"""
    rows = _rows()
    base = _baselines(rows)
    best = {}
    for row in rows:
        pid = row["id"]
        if pid not in best or row["week"] > best[pid][0]:
            best[pid] = (row["week"], _pct(row, base))
    ids = sorted(best, key=float)
    return ColumnTable(
        [
            ("id", Column("str", ids)),
            ("week", Column("float", [best[pid][0] for pid in ids])),
            ("pct", Column("float", [best[pid][1] for pid in ids])),
        ]
    )


def build():
    p = (
        ggplot(_table(), aes(x="week", y="pct", group="id", colour="recist"))
        + geom_point()
        + geom_line()
        + geom_text(
            data=_label_table(),
            mapping=aes(x="week", y="pct", label="id"),
            hjust=-1.0,
            inherit_aes=False,
        )
        + scale_colour_manual(values=RECIST_COLOURS)
        + labs(
            x="Time",
            y="Change from Baseline (%)",
            colour=" ",
        )
        + annotate(
            "text", x=49.5, y=51.0, label="Spider Plot", size=5.625, colour="black"
        )
        + scale_x_continuous(expand=(0, 0))
        + scale_y_continuous(expand=(0, 0), breaks=[-75, -50, -25, 0, 25])
        + coord_cartesian(xlim=(-4.95, 103.95), ylim=(-80.75, 45.75), clip="off")
        + theme_bw()
        + theme(
            **{
                "panel.grid.minor": element_blank(),
                "panel.grid.major": element_blank(),
                "panel.background": element_blank(),
                "plot.margin": margin(25.3, 5.5, 5.5, 5.5),
                "axis.text": element_text(size=16),
                "axis.title": element_text(size=16),
                "legend.text": element_text(size=16),
            }
        )
    )
    return {"plot": p, "size": SIZE}
