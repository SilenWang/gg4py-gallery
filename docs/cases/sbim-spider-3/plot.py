"""SBIM Graph Gallery Spider Plot · 3_spider（显示患者 ID）复刻：基础蜘蛛图上对每位患者取最大 week 的记录加 ID 标签。

geom_text(hjust = -1) 把标签放在终点右侧，x 轴 limits 右侧留白防裁切。
页面数据侧 changebsl = 100*(sum - first(sum))/first(sum) 按 ID 分组在数据侧预算。
本例复刻示意数据：25 名患者 × 周 0/4/8 共 75 行，CSV 内联在本文件（编辑器在浏览器里运行，无磁盘可读）。"""

import csv
from io import StringIO

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_line,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
)
from ggcore.theme import element_blank, element_text, theme, theme_bw

SIZE = [6, 5]

RECIST_LEVELS = ("CR", "PR", "SD", "PD", "NE")
RECIST_COLOURS = {
    "CR": "#009E73",
    "PR": "#56B4E9",
    "SD": "#E69F00",
    "PD": "#D55E00",
    "NE": "#7F7F7F",
}

DATA_CSV = """id,week,sum,baseline,recist,lesion
P01,0,92.0,92,CR,0
P01,4,52.3,92,CR,0
P01,8,3.7,92,CR,0
P02,0,94.0,94,PR,0
P02,4,66.0,94,PR,0
P02,8,26.3,94,PR,0
P03,0,96.0,96,SD,0
P03,4,89.6,96,SD,0
P03,8,84.5,96,SD,0
P04,0,98.0,98,SD,0
P04,4,96.6,98,SD,0
P04,8,92.1,98,SD,0
P05,0,100.0,100,PR,0
P05,4,67.7,100,PR,0
P05,8,34.0,100,PR,0
P06,0,102.0,102,PD,0
P06,4,113.0,102,PD,1
P06,8,126.5,102,PD,1
P07,0,104.0,104,SD,0
P07,4,106.7,104,SD,0
P07,8,104.0,104,SD,0
P08,0,106.0,106,PD,0
P08,4,118.9,106,PD,1
P08,8,137.8,106,PD,1
P09,0,108.0,108,CR,0
P09,4,65.7,108,CR,0
P09,8,10.8,108,CR,0
P10,0,110.0,110,SD,0
P10,4,110.1,110,SD,0
P10,8,116.6,110,SD,0
P11,0,112.0,112,PR,0
P11,4,81.8,112,PR,0
P11,8,44.8,112,PR,0
P12,0,114.0,114,PD,0
P12,4,135.4,114,PD,1
P12,8,155.0,114,PD,1
P13,0,116.0,116,SD,0
P13,4,120.8,116,SD,0
P13,8,129.9,116,SD,0
P14,0,118.0,118,PR,0
P14,4,90.9,118,PR,0
P14,8,54.3,118,PR,0
P15,0,120.0,120,PD,0
P15,4,139.6,120,PD,1
P15,8,170.4,120,PD,1
P16,0,122.0,122,SD,0
P16,4,131.9,122,SD,0
P16,8,144.0,122,SD,0
P17,0,124.0,124,CR,0
P17,4,80.4,124,CR,0
P17,8,19.8,124,CR,0
P18,0,126.0,126,NE,0
P18,4,107.4,126,NE,1
P18,8,88.2,126,NE,1
P19,0,128.0,128,PR,0
P19,4,102.0,128,PR,0
P19,8,66.6,128,PR,0
P20,0,130.0,130,NE,0
P20,4,112.6,130,NE,1
P20,8,98.8,130,NE,1
P21,0,132.0,132,PD,0
P21,4,160.5,132,PD,1
P21,8,195.4,132,PD,1
P22,0,134.0,134,CR,0
P22,4,90.5,134,CR,0
P22,8,29.5,134,CR,0
P23,0,136.0,136,PR,0
P23,4,108.5,136,PR,0
P23,8,78.9,136,PR,0
P24,0,138.0,138,NE,0
P24,4,128.6,138,NE,1
P24,8,113.2,138,NE,1
P25,0,140.0,140,PR,0
P25,4,113.7,140,PR,0
P25,8,89.6,140,PR,0
"""


def _factor(values, levels, na=None):
    """R 的 factor(values, levels = levels)；na 给出时 True 的行置 NA（对应图层剔除）。"""
    index = {level: number for number, level in enumerate(levels)}
    return Column(
        "categorical",
        [index[value] for value in values],
        levels=tuple(levels),
        na_mask=[False] * len(values) if na is None else list(na),
    )


def _rows():
    """内联 CSV → dict 行列表（week/sum/baseline/lesion 数值化）。"""
    rows = []
    for row in csv.DictReader(StringIO(DATA_CSV)):
        rows.append(
            {
                "id": row["id"],
                "week": float(row["week"]),
                "sum": float(row["sum"]),
                "baseline": float(row["baseline"]),
                "recist": row["recist"],
                "lesion": int(row["lesion"]),
            }
        )
    return rows


def _table():
    """主表：id（分组）/ week（x）/ pct（y）/ recist（颜色）/ lesion（形状，变体 4 用）。"""
    rows = _rows()
    ids = [row["id"] for row in rows]
    # 数据侧的基线变化百分比：100*(sum - baseline)/baseline；week 0 恒为 0。
    pct = [100.0 * (row["sum"] - row["baseline"]) / row["baseline"] for row in rows]
    return ColumnTable(
        [
            ("id", _factor(ids, sorted(set(ids)))),
            ("week", Column("float", [row["week"] for row in rows])),
            ("pct", Column("float", pct)),
            ("recist", _factor([row["recist"] for row in rows], RECIST_LEVELS)),
            (
                "lesion",
                _factor(
                    [str(row["lesion"]) for row in rows],
                    ("0", "1"),
                    na=[row["lesion"] == 0 for row in rows],
                ),
            ),
        ]
    )


def _label_table():
    """标签表：每位患者取最大 week 的记录（对应 R 的 group_by(ID) %>% slice_max(week, n = 1)）。

    id 列用字符串列承载水平名（categorical 列在 label 位置会渲染成编码而非水平名）。
    """
    best: dict[str, tuple[float, float]] = {}
    for row in _rows():
        pid = row["id"]
        if pid not in best or row["week"] > best[pid][0]:
            best[pid] = (
                row["week"],
                100.0 * (row["sum"] - row["baseline"]) / row["baseline"],
            )
    ids = sorted(best)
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
        + geom_line(linewidth=0.7)
        + geom_point(size=2.0)
        + geom_text(
            data=_label_table(),
            mapping=aes(x="week", y="pct", label="id"),
            hjust=-1.0,
            size=3.5,
            inherit_aes=False,
        )
        + scale_colour_manual(values=RECIST_COLOURS)
        + scale_x_continuous(limits=(-0.5, 10.5))
        + labs(x="Week", y="Change from baseline (%)", colour="RECIST")
        + theme_bw()
        + theme(
            **{
                "panel.grid": element_blank(),
                "axis.text": element_text(size=12),
                "legend.text": element_text(size=12),
                "legend.title": element_text(size=12),
            }
        )
    )
    return {"plot": p, "size": SIZE}
