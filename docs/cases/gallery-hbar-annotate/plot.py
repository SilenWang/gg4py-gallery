"""图形示例：横向条形图 + 八向 halo 描边文字标签（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-horizontal-barplot-with-labels-the-economist.html
原页「Horizontal barplot with R and ggplot2」用 grid / shadowtext 库画带描边
（阴影）文字标签的横向条形图。

口径（SIL-1248 seq 113，内核证据 `examples/sil1209/eq_anno.py` 的 `plot_113()`，
经安装的 gg4py v0.1.2 渲染通过；T3 档）：原页的描边文字（shadowtext）降级为
**八向 halo** 近似——8 个白色偏移 `geom_text` 垫底 + 实心深色字（`text` 节点
本身没有 `stroke` 参数，不新增 IR 参数，SIL-1248 report §4.1 的降级口径，
行 113 已人工签收）。条形走 `geom_col()` + `coord_flip()`；8 个国家的数值为
确定性内联值（与内核证据 plot_113 同一条）。数据全部内联，浏览器可运行。
"""

from ggcore.plot import aes, coord_flip, geom_col, geom_text, ggplot, labs
from ggcore.theme import margin, theme, theme_minimal
from ggio.frame import to_column_table

#: 8 个国家的数值（确定性内联值，与内核证据 examples/sil1209/eq_anno.py 的
#: plot_113 同一条）。
DATA = {
    "country": ["Brazil", "China", "France", "India", "Japan", "Nigeria", "Norway", "USA"],
    "value": [32.0, 74.0, 51.0, 28.0, 63.0, 19.0, 88.0, 66.0],
}

#: 实心字颜色（内核证据脚本的 INK）。
INK = "#222222"

SIZE = [7.0, 4.6]

#: 八向 halo 偏移（与内核证据 plot_113 同口径）：1pt 在这个 7.0x4.6in 的图上
#: 约 = 0.02 个离散水平 / 0.28 个数据单位；八向各偏移 1pt 就是一圈 2pt 宽的
#: halo（真 stroke 要改 IR，见 SIL-1248 report §4.1）。
HALO = (
    (-0.02, 0.0),
    (0.02, 0.0),
    (0.0, -0.28),
    (0.0, 0.28),
    (-0.014, -0.20),
    (-0.014, 0.20),
    (0.014, -0.20),
    (0.014, 0.20),
)


def build():
    data = to_column_table(DATA)
    base = (
        ggplot(data, aes(x="country", y="value"))
        + geom_col(fill="#E8EDF4", colour="#C9D4E3", linewidth=0.4, width=0.72)
        + labs(title="Horizontal barplot with outlined labels", x=None, y=None)
        + theme_minimal(base_size=10)
        + theme(**{"plot.margin": margin(0, 0, 0, 0)})
    )
    # 8 个白色偏移字垫底做 halo，最后叠实心字（与内核证据 plot_113 同序）。
    for dx, dy in HALO:
        base = base + geom_text(
            data=data,
            mapping=aes(x="country", y="value", label="value"),
            colour="white",
            size=3.2,
            fontface="bold",
            nudge_x=dx,
            nudge_y=dy,
        )
    figure = base + geom_text(
        data=data,
        mapping=aes(x="country", y="value", label="value"),
        colour=INK,
        size=3.2,
        fontface="bold",
    )
    return {"plot": figure + coord_flip(), "size": SIZE}