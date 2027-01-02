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
