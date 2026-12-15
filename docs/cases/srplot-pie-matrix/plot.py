"""饼图矩阵：SRplot「pie matrix」复刻（plot_basic_pie_matrix_plot_033_en）。

源：https://www.bioinformatics.com.cn/plot_basic_pie_matrix_plot_033_en

原页是 scatterpie 风格的「饼图矩阵」教学页：多张饼按网格排布，每张饼的
扇区占比表达一组构成数据。本例按内核已验证示例 `examples/sil1209/geom_1221.py`
的 `plot_128` 复刻（SIL-1221 B2-GEOM；SIL-1248 seq 128 证据：geom_1221.py 实跑
render+check 通过）：2 行 × 3 列共 6 张饼，每张饼 4 个扇区
（North / South / East / West），`geom_pie(radius = 0.42)` 画饼、白色细描边
分隔扇区；`coord_fixed()` 保证饼是正圆不被拉扁；6 张饼共享一份 4 键图例
（`scale_fill_manual(name = None)`）。数据逐值内联，浏览器不跑 RNG、不读磁盘。

T3 降级（SIL-1221 / SIL-1248 report §4.1）：scatterpie 不在 refs-ext 参考
清单里，不与 R 包逐点数值对拍；以内核几何夹具（6 饼 × 4 扇区 = 24 个
polygon、图例合并为 4 个键）+ 双渲染器门槛 + 人工视觉签收为准。
"""

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_pie,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸（与内核复刻同幅）；IR Scene.size = 288 × 216 pt。
SIZE = [4.0, 3.0]

#: 每张饼的 4 个扇区（图例键序）。
PIE_CATEGORIES = ["North", "South", "East", "West"]

#: 扇区配色（内核 geom_1221.py PALETTE 的前 4 色，同源）。
PIE_COLOURS = {
    "North": "#4C78A8",
    "South": "#F58518",
    "East": "#54A24B",
    "West": "#E45756",
}

#: 6 张饼的中心坐标（2 行 × 3 列）。
PIE_GRID = [
    (1.0, 1.0),
    (2.0, 1.0),
    (3.0, 1.0),
    (1.0, 2.0),
    (2.0, 2.0),
    (3.0, 2.0),
]

#: 每张饼的 4 个扇区权重（行序 = PIE_CATEGORIES）；逐值内联。
PIE_WEIGHTS = [
    [4.0, 3.0, 2.0, 1.0],
    [2.0, 4.0, 3.0, 1.0],
    [3.0, 2.0, 4.0, 1.0],
    [1.0, 3.0, 2.0, 4.0],
    [2.0, 1.0, 4.0, 3.0],
    [4.0, 2.0, 1.0, 3.0],
]


def _pie_matrix_rows() -> dict[str, list]:
    rows: dict[str, list] = {"x": [], "y": [], "value": [], "category": []}
    for (x, y), weights in zip(PIE_GRID, PIE_WEIGHTS, strict=True):
        for category, weight in zip(PIE_CATEGORIES, weights, strict=True):
            rows["x"].append(x)
            rows["y"].append(y)
            rows["value"].append(weight)
            rows["category"].append(category)
    return rows


def build():
    data = to_column_table(_pie_matrix_rows())
    p = (
        ggplot(data, aes(x="x", y="y", value="value", fill="category"))
        + geom_pie(radius=0.42, colour="white", linewidth=0.3)
        + coord_fixed()
        + scale_x_continuous(limits=(0.4, 3.6), expand=(0, 0))
        + scale_y_continuous(limits=(0.4, 2.6), expand=(0, 0))
        + scale_fill_manual(values=PIE_COLOURS, name=None)
        + labs(title="Pie matrix", x=None, y=None)
        + theme_void()
    )
    return {"plot": p, "size": SIZE}