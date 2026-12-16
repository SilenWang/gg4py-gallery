"""图形示例：ggplot2 可用主题一览（ggthemes 8 主题，R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/192-ggplot-themes.html
原页「Available theme for ggplot2」把 ggplot2 内置主题与各扩展包的主题逐个小图
并排展示（几十张）。gallery 只复刻其中 **ggthemes 的 8 个主题**——钉住的内核
gg4py v0.1.2（SIL-1233 收口模块）注册表里可用的全部：economist / excel /
fivethirtyeight / hc / solarized / stata / tufte / wsj。

版式沿用原页「同一张图 × 换主题」的教学点：8 张相同数据（确定性内联值）的
折线 + 散点小图，各加一个 ggthemes 主题，`wrap_plots(ncol=4)` 排成 4×2；
组合走 `{"gtable": …}` 契约（`wrap_plots` 的 Patchwork 没有 layers，出图前
折成 gtable，与 gallery-network-layouts / 内核 sil1209 组合 case 同一路径）。

字体口径：主题的字族只是透传（仓库不打包任意 serif / mono 字面），统一钉到
内核字体规则里登记的 DejaVu Sans / DejaVu Serif；T2 像素对拍（对 R ggthemes
7.0.0 参考图）由内核 `examples/sil1209/theme_ggthemes.py` 负责，本图不做
像素对拍承诺（T3，SIL-1248 seq 54）。原页其余主题（ggplot2 内置主题之外的
扩展包主题等）内核注册表仍缺，不在本图范围。
"""

from ggcore.composition import wrap_plots
from ggcore.plot import aes, geom_line, geom_point, ggplot, labs
from ggcore.theme import (
    theme_economist,
    theme_excel,
    theme_fivethirtyeight,
    theme_hc,
    theme_solarized,
    theme_stata,
    theme_tufte,
    theme_wsj,
)
from ggio.frame import to_column_table

#: 8 个主题共用的确定性数据（与内核证据脚本 theme_ggthemes.py 的 DATA 同值）。
DATA = {
    "x": list(range(1, 11)),
    "y": [2, 4, 3, 6, 5, 8, 7, 9, 8, 11],
}

#: 不映射 colour：图例盒的尺寸/方向由 guide 布局决定，与主题无关；
#: 两侧同一条固定色（与内核证据脚本同口径）。
LINE_COLOUR = "#F8766D"

#: 8 个主题 → 构造函数。字族钉到内核登记的 DejaVu 族（tufte 用 serif，
#: 其余 sans；wsj 的 title 默认 mono 不在登记族里，走渲染器回退栈）。
THEMES = {
    "tufte": lambda: theme_tufte(base_size=9, base_family="DejaVu Serif"),
    "economist": lambda: theme_economist(base_size=9, base_family="DejaVu Sans"),
    "fivethirtyeight": lambda: theme_fivethirtyeight(base_size=9, base_family="DejaVu Sans"),
    "wsj": lambda: theme_wsj(base_size=9, base_family="DejaVu Sans"),
    "solarized": lambda: theme_solarized(base_size=9, base_family="DejaVu Sans"),
    "excel": lambda: theme_excel(base_size=9, base_family="DejaVu Sans"),
    "stata": lambda: theme_stata(base_size=9, base_family="DejaVu Sans"),
    "hc": lambda: theme_hc(base_size=9, base_family="DejaVu Sans"),
}

#: 展示顺序沿用内核证据脚本 theme_ggthemes.py 的 NAMES。
NAMES = (
    "tufte",
    "economist",
    "fivethirtyeight",
    "wsj",
    "solarized",
    "excel",
    "stata",
    "hc",
)

SIZE = [8.0, 4.2]


def _panel(name: str):
    table = to_column_table(DATA)
    return (
        ggplot(table, aes(x="x", y="y"))
        + geom_line(linewidth=1, colour=LINE_COLOUR)
        + geom_point(size=3, colour=LINE_COLOUR)
        + labs(title=f"theme_{name}()", x=None, y=None)
        + THEMES[name]()
    )


def build(metrics=None):
    figure = wrap_plots(*[_panel(name) for name in NAMES], ncol=4)
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }