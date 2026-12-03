"""图形示例：散点文字标签与单个标注（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/275-add-text-labels-with-ggplot2.html
原图：`mtcars` 前 30 行，`geom_point()` + `geom_text(label = rownames(data),
nudge_x = 0.25, nudge_y = 0.25, check_overlap = TRUE)`，另加一个
`geom_label()` 标注框。

口径：车名 / `wt` / `mpg` 三列逐值内联，完整数据见 `data/mtcars.csv`。
"""

from ggcore.plot import aes, annotate, geom_point, geom_text, ggplot, labs
from ggio.frame import to_column_table

SIZE = [7.6, 5.2]

#: `datasets::mtcars` 的前 30 行：`name,wt,mpg`（R 的行序与行名）。
MTCARS_ROWS = """\
Mazda RX4,2.62,21
Mazda RX4 Wag,2.875,21
Datsun 710,2.32,22.8
Hornet 4 Drive,3.215,21.4
Hornet Sportabout,3.44,18.7
Valiant,3.46,18.1
Duster 360,3.57,14.3
Merc 240D,3.19,24.4
Merc 230,3.15,22.8
Merc 280,3.44,19.2
Merc 280C,3.44,17.8
Merc 450SE,4.07,16.4
Merc 450SL,3.73,17.3
Merc 450SLC,3.78,15.2
Cadillac Fleetwood,5.25,10.4
Lincoln Continental,5.424,10.4
Chrysler Imperial,5.345,14.7
Fiat 128,2.2,32.4
Honda Civic,1.615,30.4
Toyota Corolla,1.835,33.9
Toyota Corona,2.465,21.5
Dodge Challenger,3.52,15.5
AMC Javelin,3.435,15.2
Camaro Z28,3.84,13.3
Pontiac Firebird,3.845,19.2
Fiat X1-9,1.935,27.3
Porsche 914-2,2.14,26
Lotus Europa,1.513,30.4
Ford Pantera L,3.17,15.8
Ferrari Dino,2.77,19.7
"""


def data():
    """`mtcars` 前 30 行的车名、重量与油耗（32 行里取 30 行，同参考图）。"""
    car: list[str] = []
    wt: list[float] = []
    mpg: list[float] = []
    for line in MTCARS_ROWS.splitlines():
        name, weight, mileage = line.rsplit(",", 2)
        car.append(name)
        wt.append(float(weight))
        mpg.append(float(mileage))
    return to_column_table({"car": car, "wt": wt, "mpg": mpg})


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="wt", y="mpg"))
        + geom_point()
        + geom_text(
            aes(label="car"),
            nudge_x=0.25,
            nudge_y=0.25,
            check_overlap=True,
            size=3.0,
        )
        + annotate(
            "label",
            x=4.1,
            y=20,
            label="Look at this!",
            fill="#69b3a2",
            colour="black",
            size=4,
        )
        + labs(x="Weight (1000 lbs)", y="Miles per gallon")
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
