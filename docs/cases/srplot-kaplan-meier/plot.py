"""图形示例：Kaplan-Meier 生存曲线（按性别分组，SRplot 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_kaplan_meier_survival_curve_plot_040_en
页面 demo 数据（`040_sample_data_en.xlsx`）82 行 × 3 列：Months（生存时间）、
Status（页面口径：1 = 存活删失、2 = 死亡事件）、Sex（male / female）。

口径（SIL-1248 seq 167，「数据侧预计算即可」，T3 降级）：

- KM 曲线为数据侧预计算并硬编码：按页面口径 status==2 记事件，标准乘积限
  估计（每个事件时间 S *= 1 - d_t/n_t，并列事件合并计），曲线自 (0, 1) 起
  阶跃；male 64 人 21 事件、female 18 人 10 事件。删失标记（「+」）取该时间
  点右连续的曲线值。内核无统计节点（SIL-1196 判定），不需新能力。
- log-rank（Mantel-Cox）p 值同样数据侧预计算并硬编码：chi2 = 3.31，
  p = 0.069（df = 1）。
- T3 降级：SRplot 页面可选的 risk table / 中位线 / 置信区间阴影不复刻；
  只保留「KM 阶跃曲线 + 删失标记 + log-rank p 值标注」主形态。NPG 配色
  （male #E64B35 / female #4DBBD5），theme_bw。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    annotate,
    geom_point,
    geom_step,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)

CURVES = {
    'female': [
        (0.0, 1.0000),
        (2.0, 0.9444),
        (6.0, 0.8889),
        (9.0, 0.7778),
        (15.0, 0.7222),
        (24.0, 0.6667),
        (27.0, 0.6111),
        (33.0, 0.5500),
        (42.0, 0.4889),
        (70.0, 0.4190),
    ],
    'male': [
        (0.0, 1.0000),
        (1.0, 0.9844),
        (3.0, 0.9688),
        (4.0, 0.9375),
        (6.0, 0.9219),
        (8.0, 0.8906),
        (9.0, 0.8750),
        (10.0, 0.8594),
        (11.0, 0.8438),
        (13.0, 0.8281),
        (15.0, 0.8125),
        (18.0, 0.7969),
        (25.0, 0.7812),
        (26.0, 0.7656),
        (29.0, 0.7500),
        (40.0, 0.7188),
        (47.0, 0.7031),
        (54.0, 0.6875),
        (70.0, 0.6715),
    ],
}
LOGRANK_P = 0.06901

CENSOR = {
    'female': [
        (28.0, 0.6111),
        (69.0, 0.4889),
        (79.0, 0.4190),
        (80.0, 0.4190),
        (92.0, 0.4190),
        (107.0, 0.4190),
        (113.0, 0.4190),
        (139.0, 0.4190),
    ],
    'male': [
        (69.0, 0.6875),
        (70.0, 0.6715),
        (73.0, 0.6715),
        (74.0, 0.6715),
        (74.0, 0.6715),
        (75.0, 0.6715),
        (76.0, 0.6715),
        (77.0, 0.6715),
        (77.0, 0.6715),
        (78.0, 0.6715),
        (80.0, 0.6715),
        (82.0, 0.6715),
        (88.0, 0.6715),
        (89.0, 0.6715),
        (90.0, 0.6715),
        (90.0, 0.6715),
        (91.0, 0.6715),
        (91.0, 0.6715),
        (91.0, 0.6715),
        (92.0, 0.6715),
        (93.0, 0.6715),
        (95.0, 0.6715),
        (96.0, 0.6715),
        (99.0, 0.6715),
        (102.0, 0.6715),
        (106.0, 0.6715),
        (106.0, 0.6715),
        (107.0, 0.6715),
        (109.0, 0.6715),
        (109.0, 0.6715),
        (113.0, 0.6715),
        (119.0, 0.6715),
        (119.0, 0.6715),
        (121.0, 0.6715),
        (121.0, 0.6715),
        (122.0, 0.6715),
        (122.0, 0.6715),
        (125.0, 0.6715),
        (128.0, 0.6715),
        (132.0, 0.6715),
        (132.0, 0.6715),
        (132.0, 0.6715),
        (140.0, 0.6715),
    ],
}


SEXES = ("male", "female")
SEX_INDEX = {sex: number for number, sex in enumerate(SEXES)}
COLOURS = {"male": "#E64B35", "female": "#4DBBD5"}


def _curve_table():
    times, survs, sexes = [], [], []
    for sex in SEXES:
        for time, surv in CURVES[sex]:
            times.append(time)
            survs.append(surv)
            sexes.append(SEX_INDEX[sex])
    return ColumnTable(
        [
            ("time", Column("float", times)),
            ("surv", Column("float", survs)),
            ("sex", Column("categorical", sexes, levels=SEXES)),
        ]
    )


def _censor_table():
    times, survs, sexes = [], [], []
    for sex in SEXES:
        for time, surv in CENSOR[sex]:
            times.append(time)
            survs.append(surv)
            sexes.append(SEX_INDEX[sex])
    return ColumnTable(
        [
            ("time", Column("float", times)),
            ("surv", Column("float", survs)),
            ("sex", Column("categorical", sexes, levels=SEXES)),
        ]
    )


DATA = _curve_table()
CENSOR_DATA = _censor_table()

SIZE = [7.0, 5.0]


def build():
    plot = (
        ggplot(DATA, aes(x="time", y="surv", colour="sex", group="sex"))
        + geom_step(linewidth=0.9)
        + geom_point(data=CENSOR_DATA, mapping=aes(x="time", y="surv", colour="sex"), shape=3, size=2.4)
        + scale_colour_manual(values=COLOURS)
        + scale_x_continuous(limits=(0, 140), expand=(0, 0))
        + scale_y_continuous(limits=(0, 1), expand=(0, 0))
        + annotate(
            "text",
            x=105,
            y=0.12,
            label=f"Log-rank p = {LOGRANK_P}",
            size=4.5,
        )
        + labs(x="Months", y="Survival probability", colour="sex")
        + theme_bw()
    )
    return {"plot": plot, "size": SIZE}
