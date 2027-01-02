from ggcore.plot import (
    aes,
    coord_polar,
    geom_col,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

DATA = {
    "cls": ["A", "T", "C", "G"],
    "value": [30, 40, 50, 60],
    "x": [2, 2, 2, 2],
}

SIZE = [4, 4]


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="x", y="value", fill="cls"))
        + geom_col(width=1)
        + scale_fill_manual(
            values={
                "A": "#E64B35",
                "T": "#4DBBD5",
                "C": "#00A087",
                "G": "#3C5488",
            }
        )
        + scale_x_continuous(limits=(0.5, 2.5), expand=(0, 0))
        + coord_polar(theta="y", start=0, direction=-1)
        + theme_void()
        + theme(**{"legend.position": "right"})
    )
    return {"plot": p, "size": SIZE}
