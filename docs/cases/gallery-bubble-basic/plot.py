"""图形示例：气泡图 / bubble plot（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/320-the-basis-of-bubble-plot.html
原图（「Make it pretty」一节的代码块）：

    data %>%
      arrange(desc(pop)) %>%
      mutate(country = factor(country, country)) %>%
      ggplot(aes(x = gdpPercap, y = lifeExp, size = pop, fill = continent)) +
      geom_point(alpha = 0.5, shape = 21, color = "black") +
      scale_size(range = c(.1, 24), name = "Population (M)") +
      scale_fill_viridis(discrete = TRUE, guide = FALSE, option = "A") +
      theme_ipsum() +
      theme(legend.position = "bottom") +
      ylab("Life Expectancy") + xlab("Gdp per Capita") +
      theme(legend.position = "none")

口径：`gapminder` 取 `year == 2007` 的 142 个国家（country / continent /
gdpPercap / lifeExp / pop 五列逐行内联，浏览器编辑器不读磁盘），按 `desc(pop)`
排序后绘制，大圆先画、小圆压在上层。`hrbrthemes::theme_ipsum()` 不在核心里，
用 `theme_minimal()` 近似；`scale_fill_viridis(discrete = TRUE, guide = FALSE,
option = "A")` 对应 `scale_fill_viridis_d(option = "A")`，图例由上游最后一条
`theme(legend.position = "none")` 关闭，这里一并保留。
"""

from ggcore.plot import aes, geom_point, ggplot, labs, scale_fill_viridis_d, scale_size
from ggcore.theme import theme, theme_minimal
from ggio.frame import to_column_table

SIZE = [7.0, 5.0]

#: `gapminder` 的 2007 年 142 行：country|continent|gdpPercap|lifeExp|pop。
GAPMINDER_2007 = """\
Afghanistan|Asia|974.5803384|43.828|31889923
Albania|Europe|5937.029526|76.423|3600523
Algeria|Africa|6223.367465|72.301|33333216
Angola|Africa|4797.231267|42.731|12420476
Argentina|Americas|12779.37964|75.32|40301927
Australia|Oceania|34435.36744|81.235|20434176
Austria|Europe|36126.4927|79.829|8199783
Bahrain|Asia|29796.04834|75.635|708573
Bangladesh|Asia|1391.253792|64.062|150448339
Belgium|Europe|33692.60508|79.441|10392226
Benin|Africa|1441.284873|56.728|8078314
Bolivia|Americas|3822.137084|65.554|9119152
Bosnia and Herzegovina|Europe|7446.298803|74.852|4552198
Botswana|Africa|12569.85177|50.728|1639131
Brazil|Americas|9065.800825|72.39|190010647
Bulgaria|Europe|10680.79282|73.005|7322858
Burkina Faso|Africa|1217.032994|52.295|14326203
Burundi|Africa|430.0706916|49.58|8390505
Cambodia|Asia|1713.778686|59.723|14131858
Cameroon|Africa|2042.09524|50.43|17696293
Canada|Americas|36319.23501|80.653|33390141
Central African Republic|Africa|706.016537|44.741|4369038
Chad|Africa|1704.063724|50.651|10238807
Chile|Americas|13171.63885|78.553|16284741
China|Asia|4959.114854|72.961|1318683096
Colombia|Americas|7006.580419|72.889|44227550
Comoros|Africa|986.1478792|65.152|710960
Congo, Dem. Rep.|Africa|277.5518587|46.462|64606759
Congo, Rep.|Africa|3632.557798|55.322|3800610
Costa Rica|Americas|9645.06142|78.782|4133884
Cote d'Ivoire|Africa|1544.750112|48.328|18013409
Croatia|Europe|14619.22272|75.748|4493312
Cuba|Americas|8948.102923|78.273|11416987
Czech Republic|Europe|22833.30851|76.486|10228744
Denmark|Europe|35278.41874|78.332|5468120
Djibouti|Africa|2082.481567|54.791|496374
Dominican Republic|Americas|6025.374752|72.235|9319622
Ecuador|Americas|6873.262326|74.994|13755680
Egypt|Africa|5581.180998|71.338|80264543
El Salvador|Americas|5728.353514|71.878|6939688
Equatorial Guinea|Africa|12154.08975|51.579|551201
Eritrea|Africa|641.3695236|58.04|4906585
Ethiopia|Africa|690.8055759|52.947|76511887
Finland|Europe|33207.0844|79.313|5238460
France|Europe|30470.0167|80.657|61083916
Gabon|Africa|13206.48452|56.735|1454867
Gambia|Africa|752.7497265|59.448|1688359
Germany|Europe|32170.37442|79.406|82400996
Ghana|Africa|1327.60891|60.022|22873338
Greece|Europe|27538.41188|79.483|10706290
Guatemala|Americas|5186.050003|70.259|12572928
Guinea|Africa|942.6542111|56.007|9947814
Guinea-Bissau|Africa|579.231743|46.388|1472041
Haiti|Americas|1201.637154|60.916|8502814
Honduras|Americas|3548.330846|70.198|7483763
Hong Kong, China|Asia|39724.97867|82.208|6980412
Hungary|Europe|18008.94444|73.338|9956108
Iceland|Europe|36180.78919|81.757|301931
India|Asia|2452.210407|64.698|1110396331
Indonesia|Asia|3540.651564|70.65|223547000
Iran|Asia|11605.71449|70.964|69453570
Iraq|Asia|4471.061906|59.545|27499638
Ireland|Europe|40675.99635|78.885|4109086
Israel|Asia|25523.2771|80.745|6426679
Italy|Europe|28569.7197|80.546|58147733
Jamaica|Americas|7320.880262|72.567|2780132
Japan|Asia|31656.06806|82.603|127467972
Jordan|Asia|4519.461171|72.535|6053193
Kenya|Africa|1463.249282|54.11|35610177
Korea, Dem. Rep.|Asia|1593.06548|67.297|23301725
Korea, Rep.|Asia|23348.13973|78.623|49044790
Kuwait|Asia|47306.98978|77.588|2505559
Lebanon|Asia|10461.05868|71.993|3921278
Lesotho|Africa|1569.331442|42.592|2012649
Liberia|Africa|414.5073415|45.678|3193942
Libya|Africa|12057.49928|73.952|6036914
Madagascar|Africa|1044.770126|59.443|19167654
Malawi|Africa|759.3499101|48.303|13327079
Malaysia|Asia|12451.6558|74.241|24821286
Mali|Africa|1042.581557|54.467|12031795
Mauritania|Africa|1803.151496|64.164|3270065
Mauritius|Africa|10956.99112|72.801|1250882
Mexico|Americas|11977.57496|76.195|108700891
Mongolia|Asia|3095.772271|66.803|2874127
Montenegro|Europe|9253.896111|74.543|684736
Morocco|Africa|3820.17523|71.164|33757175
Mozambique|Africa|823.6856205|42.082|19951656
Myanmar|Asia|944|62.069|47761980
Namibia|Africa|4811.060429|52.906|2055080
Nepal|Asia|1091.359778|63.785|28901790
Netherlands|Europe|36797.93332|79.762|16570613
New Zealand|Oceania|25185.00911|80.204|4115771
Nicaragua|Americas|2749.320965|72.899|5675356
Niger|Africa|619.6768924|56.867|12894865
Nigeria|Africa|2013.977305|46.859|135031164
Norway|Europe|49357.19017|80.196|4627926
Oman|Asia|22316.19287|75.64|3204897
Pakistan|Asia|2605.94758|65.483|169270617
Panama|Americas|9809.185636|75.537|3242173
Paraguay|Americas|4172.838464|71.752|6667147
Peru|Americas|7408.905561|71.421|28674757
Philippines|Asia|3190.481016|71.688|91077287
Poland|Europe|15389.92468|75.563|38518241
Portugal|Europe|20509.64777|78.098|10642836
Puerto Rico|Americas|19328.70901|78.746|3942491
Reunion|Africa|7670.122558|76.442|798094
Romania|Europe|10808.47561|72.476|22276056
Rwanda|Africa|863.0884639|46.242|8860588
Sao Tome and Principe|Africa|1598.435089|65.528|199579
Saudi Arabia|Asia|21654.83194|72.777|27601038
Senegal|Africa|1712.472136|63.062|12267493
Serbia|Europe|9786.534714|74.002|10150265
Sierra Leone|Africa|862.5407561|42.568|6144562
Singapore|Asia|47143.17964|79.972|4553009
Slovak Republic|Europe|18678.31435|74.663|5447502
Slovenia|Europe|25768.25759|77.926|2009245
Somalia|Africa|926.1410683|48.159|9118773
South Africa|Africa|9269.657808|49.339|43997828
Spain|Europe|28821.0637|80.941|40448191
Sri Lanka|Asia|3970.095407|72.396|20378239
Sudan|Africa|2602.394995|58.556|42292929
Swaziland|Africa|4513.480643|39.613|1133066
Sweden|Europe|33859.74835|80.884|9031088
Switzerland|Europe|37506.41907|81.701|7554661
Syria|Asia|4184.548089|74.143|19314747
Taiwan|Asia|28718.27684|78.4|23174294
Tanzania|Africa|1107.482182|52.517|38139640
Thailand|Asia|7458.396327|70.616|65068149
Togo|Africa|882.9699438|58.42|5701579
Trinidad and Tobago|Americas|18008.50924|69.819|1056608
Tunisia|Africa|7092.923025|73.923|10276158
Turkey|Europe|8458.276384|71.777|71158647
Uganda|Africa|1056.380121|51.542|29170398
United Kingdom|Europe|33203.26128|79.425|60776238
United States|Americas|42951.65309|78.242|301139947
Uruguay|Americas|10611.46299|76.384|3447496
Venezuela|Americas|11415.80569|73.747|26084662
Vietnam|Asia|2441.576404|74.249|85262356
West Bank and Gaza|Asia|3025.349798|73.422|4018332
Yemen, Rep.|Asia|2280.769906|62.698|22211743
Zambia|Africa|1271.211593|42.384|11746035
Zimbabwe|Africa|469.7092981|43.487|12311143
"""


def data():
    """2007 年各国数据，按人口降序（上游 `arrange(desc(pop))`）。"""
    rows = [line.split("|") for line in GAPMINDER_2007.strip().splitlines()]
    rows.sort(key=lambda row: int(row[4]), reverse=True)
    return to_column_table(
        {
            "country": [row[0] for row in rows],
            "continent": [row[1] for row in rows],
            "gdpPercap": [float(row[2]) for row in rows],
            "lifeExp": [float(row[3]) for row in rows],
            "pop": [float(row[4]) for row in rows],
        }
    )


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="gdpPercap", y="lifeExp", size="pop", fill="continent"))
        + geom_point(alpha=0.5, shape=21, colour="black")
        + scale_size(range=(0.1, 24.0), name="Population (M)")
        + scale_fill_viridis_d(option="A")
        + labs(x="Gdp per Capita", y="Life Expectancy")
        + theme_minimal()
        + theme(**{"legend.position": "none"})
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
