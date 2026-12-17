"""SRplot 114：高级小提琴图（violin + 内嵌箱线 + 显著性括号）。

源：https://www.bioinformatics.com.cn/plot_advanced_vertical_horizontal_violin_plot_114_en
页面是 SRplot 的「advanced violin」工具：x = dose（0.5ml / 1ml / 2ml），
y = value，group = male / female；可选项里有 pvalue sig（两组 unpaired
t-test；3+ 组 ANOVA）、sig star / p value、Inner mark（box / quartile /
point / stick）、violin 粗细与 cut 等。页面 demo 数据是 R ToothGrowth
数据集的换名形态（60 行：3 个 dose × 2 个 group × 10 个观测），逐值内联。

口径：

- 统计层全部数据侧预计算（SIL-1248 seq 180 判「缺统计节点但数据侧可
  预计算」）：三对 dose 比较各做一次 Welch 两样本 t 检验（页面 3+ 组的
  ANOVA 口径只给一个总 p 值，这里按 ggpubr compare_means 的惯例画逐对
  括号，信息量更大），p 值映射成 sig star：** p < 0.001、** p < 0.01、
  * p < 0.05、否则 ns；三对比较都达到 p < 0.001，全部标 ***。
- 括号走内核 `ggcore.geom.signif.annotate_signif()`（3 段现有 segment +
  1 个 text，不新增 IR 图元）。
- 两组 violin 手动错开 ±0.21（不用 position dodge），内嵌箱线落在各自
  中轴上（页面 Inner mark = box），`outliers = False` 不画离群点；
  ggviolin 口径 `trim = False`，密度按 3×bw 延伸到数据范围外。
- y 轴不设硬 limits（显式 limits 会把 trim = False 延伸出数据范围的密度
  网格裁掉并报 BuildWarning），用 scale_y_continuous(expand = (0.05, 0.22))
  顶部留白，括号放在数据 y = 42.6 / 45.2（violin 顶端之上）；配色取页面
  color 1–2 默认值（NPG #E64B35 / #4DBBD5）；主题 theme_test，图幅
  8 × 6 in（页面输出图 4:3）。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    annotate_signif,
    geom_boxplot,
    geom_violin,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import theme_test

SIZE = [8.0, 6.0]

#: x 轴三组（页面的 dose 列值）。
DOSES = ["0.5ml", "1ml", "2ml"]

#: 颜色组（页面的 group 列值；demo 里 male = VC、female = OJ 的换名）。
GROUPS = ["male", "female"]

#: 页面 color 1–2 的默认值（NPG 色板）。
COLOURS = {"male": "#E64B35", "female": "#4DBBD5"}

#: 两组 violin 的手动错开量（总宽 0.9 内各占一半）。
OFFSET = {"male": -0.21, "female": 0.21}

#: 页面 demo 数据（ToothGrowth 换名）：(dose, group) → 10 个观测。
VALUES = {
    ("0.5ml", "male"): [4.2, 11.5, 7.3, 5.8, 6.4, 10.0, 11.2, 11.2, 5.2, 7.0],
    ("1ml", "male"): [16.5, 16.5, 15.2, 17.3, 22.5, 17.3, 13.6, 14.5, 18.8, 15.5],
    ("2ml", "male"): [23.6, 18.5, 33.9, 25.5, 26.4, 32.5, 26.7, 21.5, 23.3, 29.5],
    ("0.5ml", "female"): [15.2, 21.5, 17.6, 9.7, 14.5, 10.0, 8.2, 9.4, 16.5, 9.7],
    ("1ml", "female"): [19.7, 23.3, 23.6, 26.4, 20.0, 25.2, 25.8, 21.2, 14.5, 27.3],
    ("2ml", "female"): [25.5, 26.4, 22.4, 24.5, 24.8, 30.9, 26.4, 27.3, 29.4, 23.0],
}

#: 三对显著性括号：(x1, x2, y, height, p)。p 为数据侧预算的 Welch t 检验
#: 双侧 p（按合并两组样本、每剂量 n = 20）：0.5–1ml 1.268e-07、1–2ml
#: 1.906e-05、0.5–2ml 4.398e-14，全部 < 0.001 → 文案 ***（内核只校验、
#: 只记录 p，不生成文案）。
BRACKETS = (
    (1.0, 2.0, 42.6, 0.8, 1.268e-07),
    (2.0, 3.0, 42.6, 0.8, 1.906e-05),
    (1.0, 3.0, 45.2, 0.8, 4.398e-14),
)


def _codes(values):
    index = {level: number for number, level in enumerate(GROUPS)}
    return [index[value] for value in values]


def build():
    doses: list[str] = []
    groups: list[str] = []
    values: list[float] = []
    for dose in DOSES:
        for group in GROUPS:
            for value in VALUES[(dose, group)]:
                doses.append(dose)
                groups.append(group)
                values.append(value)
    positions = {dose: number + 1 for number, dose in enumerate(DOSES)}
    xs = [positions[dose] + OFFSET[group] for dose, group in zip(doses, groups)]
    data = ColumnTable(
        [
            ("x", Column("float", xs)),
            ("value", Column("float", values)),
            ("group", Column("categorical", _codes(groups), levels=tuple(GROUPS))),
        ]
    )
    plot = (
        ggplot(data, aes(x="x", y="value", group="x", fill="group"))
        # ggviolin 口径 trim = FALSE：密度按 3×bw 延伸到数据范围外。
        + geom_violin(width=0.4, trim=False, colour="#686868", linewidth=0.4, alpha=0.7)
        # 页面 Inner mark = box：小提琴中轴的窄箱线，不画离群点。
        + geom_boxplot(
            aes(x="x", y="value", group="x"),
            width=0.09,
            fill="white",
            colour="#686868",
            linewidth=0.5,
            outliers=False,
            inherit_aes=False,
        )
        + scale_fill_manual(values=COLOURS)
        + scale_x_continuous(
            breaks=[1.0, 2.0, 3.0], labels=DOSES, limits=(0.42, 3.58), expand=(0, 0)
        )
        # 不设硬 limits（显式 limits 会把 trim = False 延伸出数据范围的密度网格
        # 裁掉并报 BuildWarning）；用顶部 expand 留白放括号，violin 不被裁。
        + scale_y_continuous(expand=(0.05, 0.22))
        + labs(x="dose", y="value", fill="group")
        + theme_test()
    )
    for x1, x2, y, height, p in BRACKETS:
        label = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
        plot = plot + annotate_signif(x1, x2, y, p, label, height=height)
    return {"plot": plot, "size": SIZE}