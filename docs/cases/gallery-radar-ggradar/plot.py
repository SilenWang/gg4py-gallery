"""雷达图：ggradar 企鹅雷达（R Graph Gallery「Radar chart with ggradar」复刻）。

源：https://r-graph-gallery.com/web-radar-chart-with-R.html

原页是 ggradar 包的教学页：用 palmerpenguins 画 4 个数值轴 × 3 个物种的雷达
（ggradar 内部对每组做 min-max 归一后画在 0..1 网格上），并叠加自定义字体
（Lobster Two / Roboto）、注释与参考线；内核复刻只保留雷达本体，自定义字体与
注释装饰不复刻。

复刻口径（与内核 `examples/sil1209/geom_1234.py` 的 `plot_118` 同一条；该例即
SIL-1248 seq 118 / recommendations P0-10 的证据，geom_1234.py 实跑 render+check
通过）：

- 4 轴是 palmerpenguins 的 4 个数值变量：bill_length / bill_depth /
  flipper_length / body_mass；3 组是 Adelie / Chinstrap / Gentoo；
- 值是这 4 个变量按物种分组的均值（drop_na 后），逐值内联进本文件；再按物种
  做 min-max rescale 到 0..1（ggradar 的读数口径），浏览器不跑 RNG、不读磁盘；
- `geom_radar(point_size=2.4, grid_levels=(0.5, 1.0))` 画顶点 + 网格，
  `scale_x_discrete(limits=…)` 固定轴序，`theme_void()` 关掉轴文字与边框。

T3 降级（SIL-1234 / SIL-1248 report §4.1）：与 ggradar 包不逐点数值对拍；内核
几何断言保证雷达角度 ≤ 0.05°、顶点 ≤ 0.1 pt（geom_1234.py 实测角度误差
0.000000°），另加双渲染器门槛与人工视觉签收。
"""

from ggcore.plot import (
    aes,
    geom_radar,
    ggplot,
    labs,
    scale_x_discrete,
    theme_void,
)
from ggio.frame import to_column_table

#: 4.0 × 4.0 英寸（与内核复刻同幅）；IR Scene.size = 288 × 288 pt。
SIZE = [4.0, 4.0]

#: 4 个数值轴（palmerpenguins 变量名，内核复刻用同名）。
PENGUIN_AXES = ["bill_length", "bill_depth", "flipper_length", "body_mass"]

#: 3 个物种（palmerpenguins 的 species，按物种主序列出）。
PENGUIN_SPECIES = ["Adelie", "Chinstrap", "Gentoo"]

#: palmerpenguins 4 个数值变量的按物种均值（drop_na 后）；逐值内联
#: （浏览器编辑器没有 RNG，也没有 palmerpenguins 包）。
PENGUIN_MEANS = {
    "bill_length": [38.79, 48.83, 47.50],
    "bill_depth": [18.35, 18.42, 14.98],
    "flipper_length": [190.0, 195.8, 217.2],
    "body_mass": [3700.0, 3733.0, 5076.0],
}


def _rescale(values: list[float]) -> list[float]:
    """按物种 min-max 归一到 0..1（ggradar 的读数口径）。"""
    low, high = min(values), max(values)
    if high <= low:
        return [0.0 for _ in values]
    return [(value - low) / (high - low) for value in values]


def _rows() -> dict[str, list]:
    """均值表展开成（axis, value, species）长表（与内核 plot_118 同构）。"""
    rows: dict[str, list] = {"axis": [], "value": [], "species": []}
    for axis in PENGUIN_AXES:
        scaled = _rescale(PENGUIN_MEANS[axis])
        for index, species in enumerate(PENGUIN_SPECIES):
            rows["axis"].append(axis)
            rows["value"].append(scaled[index])
            rows["species"].append(species)
    return rows


def build():
    plot = (
        ggplot(
            to_column_table(_rows()),
            aes(x="axis", y="value", group="species", colour="species"),
        )
        + geom_radar(point_size=2.4, grid_levels=(0.5, 1.0))
        + scale_x_discrete(limits=PENGUIN_AXES)
        + labs(title="Radar plot of penguins species", x="", y="")
        + theme_void()
    )
    return {"plot": plot, "size": SIZE}