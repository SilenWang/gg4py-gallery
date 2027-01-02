import numpy as np
from ggcore.plot import aes, geom_bin2d, ggplot, labs, scale_fill_viridis_c
from ggcore.theme import theme_bw
from ggio.frame import to_column_table

SIZE = [7.0, 5.0]


def data():
    """三簇双变量正态样本（各 20000 行，固定种子 2202）。"""
    rng = np.random.default_rng(2202)
    clusters = (
        (10.0, 1.9, 10.0, 1.2),
        (14.5, 1.9, 14.5, 1.9),
        (9.5, 1.9, 15.5, 1.9),
    )
    xs = []
    ys = []
    for mean_x, sd_x, mean_y, sd_y in clusters:
        xs.append(rng.normal(mean_x, sd_x, 20000))
        ys.append(rng.normal(mean_y, sd_y, 20000))
    return to_column_table({"x": np.concatenate(xs), "y": np.concatenate(ys)})


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="x", y="y"))
        + geom_bin2d(bins=70)
        + scale_fill_viridis_c()
        + labs(fill="count")
        + theme_bw()
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
