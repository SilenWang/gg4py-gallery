"""Part of a whole / 堆叠条形图：四种作物 × 三种处理的小多图（facet_wrap）。

复刻自 R Graph Gallery「Grouped, stacked and percent stacked barplot in ggplot2」
（https://r-graph-gallery.com/48-grouped-barplot-with-ggplot2.html）的
「Small multiple」一节：每个物种一块面板，面板内按处理方式分组。

R 侧逻辑（原文最后一节）：

    specie    <- rep(c("sorgho", "poacee", "banana", "triticum"), each = 3)
    condition <- rep(c("normal", "stress", "Nitrogen"), 4)
    value     <- abs(rnorm(12, 0, 15))
    ggplot(data, aes(fill = condition, y = value, x = condition)) +
      geom_bar(position = "dodge", stat = "identity") +
      scale_fill_viridis(discrete = TRUE, option = "E") +
      ggtitle("Studying 4 species..") +
      facet_wrap(~specie) +
      theme_ipsum() +
      theme(legend.position = "none") +
      xlab("")

口径说明：`hrbrthemes::theme_ipsum()` 不是 ggplot2 主包，按批次 1 的做法用本体
`theme_minimal()` 近似；`scale_fill_viridis()` 用同族的 `scale_fill_viridis_d()`
（内核等价 API）。数据固定为种子 20261124 抽出的 12 个绝对值，保证重跑一致。
"""

from ggcore.plot import (
    aes,
    facet_wrap,
    geom_bar,
    ggplot,
    labs,
    scale_fill_viridis_d,
    theme_minimal,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

SPECIES = ["sorgho", "poacee", "banana", "triticum"]
CONDITIONS = ["normal", "stress", "Nitrogen"]

DATA = {
    "specie": [name for name in SPECIES for _ in CONDITIONS],
    "condition": CONDITIONS * len(SPECIES),
    # abs(rnorm(12, 0, 15))，种子 20261124。
    "value": [
        21.7, 21.6, 0.3,
        13.0, 22.6, 14.4,
        15.1, 6.2, 25.7,
        2.6, 8.3, 15.4,
    ],
}

SIZE = [8, 6]


def build():
    p = (
        ggplot(
            to_column_table(DATA),
            aes(x="condition", y="value", fill="condition"),
        )
        + geom_bar(position="dodge", stat="identity")
        + scale_fill_viridis_d(option="E")
        + facet_wrap("specie", ncol=2)
        + labs(title="Studying 4 species..", x="")
        + theme_minimal()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}
