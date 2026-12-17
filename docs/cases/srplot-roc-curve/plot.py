"""SRplot 复刻：ROC 曲线（one or multi ROC curve plot 106）。

源：https://www.bioinformatics.com.cn/plot_basic_one_or_multi_ROC_curve_plot_106_en
页面不公开源码，按 demo 数据与表单默认值还原。

数据是页面「demo」按钮内嵌的 80 个样本（55 normal + 25 tumor），单列 `gene1`
表达值。ROC 曲线在数据侧预计算：以 tumor 为阳性类、`direction = "<"`（gene1 越低
越倾向 tumor），即 pROC::roc(response, gene1, direction = "<") 的口径。

口径（全部照页面表单默认值）：

- 图幅 7 × 7 in（正方形，两轴均 0–1）；
- ROC 曲线 `linewidth = 1.0`、颜色 #E64B35（页面默认的 NPG 第一色）；
- 对角参考线（随机分类器）灰色 #A9A9A9、`linewidth = 0.8`；
- x 轴标签 "1-Specificity"、y 轴标签 "True Positive Rate"；
- 两轴均 0.0–1.0、步长 0.2（6 个刻度）；
- 图例显示 "gene1 (AUC = 0.80)"；
- `Smooth = NO`（阶梯状 ROC，不平滑）、`Percentage = NO`（坐标为比例而非百分数）、
  `fontfamily = Arial`。

AUC 用梯形法则从 ROC 点计算：AUC = 0.8036（≈ 0.80）。

参考图是站点渲染器对同一份 IR 出的自产基线（`ci = false`）：本图没有可对着写
代码的 R/svglite 原件，口径与 `docs/cases` 下其余 SRplot 复刻一致。
"""

import numpy as np
from ggcore.plot import (
    aes,
    geom_abline,
    geom_line,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_rect, element_text, margin, theme, theme_bw
from ggio.frame import to_column_table

SIZE = [7.0, 7.0]

#: 页面 demo 数据：80 个样本的 gene1 表达值与类别标签。
#: 前 55 个为 normal（对照），后 25 个为 tumor（阳性）。
SAMPLE_CLASSES = (
    ["normal"] * 55 + ["tumor"] * 25
)
SAMPLE_VALUES = [
    8.08546, 36.4996, 23.1931, 8.88542, 134.674, 8.3918, 67.2381, 46.0105,
    4.03943, 28.1131, 3.78167, 2.72315, 23.0618, 16.7906, 32.4794, 7.98531,
    14.5888, 3.40681, 16.0963, 2.96413, 16.7417, 15.6128, 12.0141, 32.795,
    2.43862, 25.4252, 2.54633, 19.5769, 29.7448, 8.8284, 2.97729, 2.54129,
    10.9918, 4.77927, 8.98646, 19.7784, 30.0788, 3.05413, 2.22838, 1.96133,
    11.8116, 3.96491, 5.38013, 3.71521, 192.642, 14.93, 1126.96, 5.66777,
    7.49325, 10.5888, 13.0938, 11.2543, 14.6766, 12.3063, 0.21342, 0.582591,
    19.8023, 5.5614, 0.671916, 6.57772, 3.07555, 1.73524, 0.555075, 8.23385,
    5.4884, 1.29554, 55.9071, 0.27717, 0.194104, 1.48274, 2.51242, 0.852066,
    8.36551, 10.4175, 0.720927, 5.14154, 0.33078, 5.48064, 0.633559, 1.666,
]

#: ROC 曲线颜色（NPG 第一色）。
ROC_COLOUR = "#E64B35"
#: 对角参考线颜色。
DIAGONAL_COLOUR = "#A9A9A9"
#: x/y 轴刻度（0.0–1.0，步长 0.2）。
AXIS_BREAKS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]


def _compute_roc(values: list[float], classes: list[str]) -> tuple[list[float], list[float], float]:
    """从原始数据计算 ROC 曲线的 FPR/TPR 点与 AUC。

    口径：tumor 为阳性类，`direction = "<"`（gene1 越低越倾向 tumor）。
    等价于对 `-gene1` 用标准 `direction = ">"` 的 pROC::roc()。
    """
    scores = np.asarray(values, dtype=np.float64)
    labels = np.asarray(classes)
    n_tumor = int((labels == "tumor").sum())
    n_normal = int((labels == "normal").sum())

    # 按 gene1 升序排列：越低越先被当作 tumor（direction = "<"）。
    order = np.argsort(scores, kind="stable")
    sorted_labels = labels[order]

    tp = np.cumsum(sorted_labels == "tumor")
    fp = np.cumsum(sorted_labels == "normal")
    tpr = np.concatenate([[0.0], tp / n_tumor])
    fpr = np.concatenate([[0.0], fp / n_normal])

    # 梯形法则计算 AUC。
    auc = float(np.trapezoid(tpr, fpr))
    return fpr.tolist(), tpr.tolist(), auc


def build():
    fpr, tpr, auc = _compute_roc(SAMPLE_VALUES, SAMPLE_CLASSES)
    # 图例标签：gene1 (AUC = 0.80)。数据列用短键 "gene1"，scale 的 labels 参数
    # 负责显示完整标签。
    legend_label = f"gene1 (AUC = {auc:.2f})"

    roc_table = to_column_table({"fpr": fpr, "tpr": tpr, "curve": ["gene1"] * len(fpr)})
    p = (
        ggplot(roc_table, aes(x="fpr", y="tpr"))
        # 对角参考线：随机分类器，从 (0,0) 到 (1,1)。
        + geom_abline(
            intercept=0.0,
            slope=1.0,
            colour=DIAGONAL_COLOUR,
            linewidth=0.8,
        )
        # ROC 曲线：按 curve 变量着色以生成图例。
        + geom_line(
            aes(colour="curve"),
            linewidth=1.0,
        )
        + scale_colour_manual(
            values={"gene1": ROC_COLOUR},
            labels={"gene1": legend_label},
        )
        + scale_x_continuous(
            breaks=AXIS_BREAKS,
            limits=(0.0, 1.0),
            labels=[f"{v:.1f}" for v in AXIS_BREAKS],
        )
        + scale_y_continuous(
            breaks=AXIS_BREAKS,
            limits=(0.0, 1.0),
            labels=[f"{v:.1f}" for v in AXIS_BREAKS],
        )
        + labs(x="1-Specificity", y="True Positive Rate", colour="")
        + theme_bw(base_size=11)
        + theme(
            **{
                "panel.grid": element_blank(),
                "panel.grid.major": element_blank(),
                "panel.grid.minor": element_blank(),
                "panel.border": element_rect(colour="black", linewidth=0.5),
                "axis.text": element_text(colour="black", size=14),
                "axis.title": element_text(colour="black", size=16),
                "legend.position": "bottom",
                "legend.text": element_text(colour="black", size=14),
                "plot.margin": margin(12, 7.5, 16.5, 7.5),
            }
        )
    )
    return {"plot": p, "size": SIZE}