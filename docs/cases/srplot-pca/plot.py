"""图形示例：主成分分析（PCA）散点图 + 68% 置信椭圆（SRplot ggbiplot 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_ggbiplot_PCA_plot_112_en
页面 demo 数据（`112_ggbiplot_PCA_data_en.xlsx`）即 UCI wine 数据集：13 个理化
指标（Alcohol..Proline）× 178 个样本，三个品种 barolo / grignolino / barbera。
SRplot 页面口径：样本为点、按品种着色，椭圆为组内 68% 置信区间（ggbiplot
`stat_ellipse` 形态）。

口径（SIL-1248 seq 166，「数据侧预计算即可」，T3 降级）：

- PCA 为数据侧预计算并硬编码：13 个指标先逐指标标准化（均值 0、标准差 1，
  ddof=1），再对 178 个样本做 SVD 分解取前两个主成分得分（PC1 解释 36.2%、
  PC2 解释 19.2%）；每个 PC 的符号按「载荷绝对值最大的分量为正」固定，
  两次构建逐字节一致。内核无 PCA 节点（SIL-1196 判定），不需新能力。
- 椭圆为内核 `stat_ellipse(type="t", level=0.68)` 现场计算（与 ggplot2
  `stat_ellipse` 同一 t 型口径），非预计算。
- T3 降级：ggbiplot 的变量箭头（载荷向量）与椭圆内标签不复刻——内核无对应
  节点；只保留「样本散点 + 分组着色 + 68% 椭圆」这一静态主形态。NPG 配色
  （barolo #E64B35 / grignolino #4DBBD5 / barbera #00A087），theme_bw。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
    stat_ellipse,
    theme_bw,
)

# 数据侧预计算的 PCA 得分（样本名, 品种, PC1, PC2；标准化后 SVD，见模块 docstring）。
SAMPLES = [
    ('sample1', 'barolo', 3.3074, 1.4394),
    ('sample2', 'barolo', 2.2032, -0.3325),
    ('sample3', 'barolo', 2.5097, 1.0283),
    ('sample4', 'barolo', 3.7465, 2.7486),
    ('sample5', 'barolo', 1.0061, 0.8674),
    ('sample6', 'barolo', 3.0417, 2.1164),
    ('sample7', 'barolo', 2.4422, 1.1715),
    ('sample8', 'barolo', 2.0536, 1.6044),
    ('sample9', 'barolo', 2.5038, 0.9155),
    ('sample10', 'barolo', 2.7459, 0.7872),
    ('sample11', 'barolo', 3.4699, 1.2987),
    ('sample12', 'barolo', 1.7498, 0.6103),
    ('sample13', 'barolo', 2.1075, 0.6738),
    ('sample14', 'barolo', 3.4484, 1.1274),
    ('sample15', 'barolo', 4.3007, 2.0901),
    ('sample16', 'barolo', 2.2987, 1.6579),
    ('sample17', 'barolo', 2.1658, 2.3208),
    ('sample18', 'barolo', 1.8936, 1.6268),
    ('sample19', 'barolo', 3.5320, 2.5113),
    ('sample20', 'barolo', 2.0787, 1.0582),
    ('sample21', 'barolo', 3.1156, 0.7847),
    ('sample22', 'barolo', 1.0835, 0.2411),
    ('sample23', 'barolo', 2.5281, -0.0916),
    ('sample24', 'barolo', 1.6404, -0.5148),
    ('sample25', 'barolo', 1.7566, -0.3163),
    ('sample26', 'barolo', 0.9873, 0.9380),
    ('sample27', 'barolo', 1.7703, 0.6842),
    ('sample28', 'barolo', 1.2319, -0.0896),
    ('sample29', 'barolo', 2.1823, 0.6876),
    ('sample30', 'barolo', 2.2498, 0.1909),
    ('sample31', 'barolo', 2.4932, 1.2373),
    ('sample32', 'barolo', 2.6699, 1.4677),
    ('sample33', 'barolo', 1.6240, 0.0526),
    ('sample34', 'barolo', 1.8973, 1.6285),
    ('sample35', 'barolo', 1.4064, 0.6960),
    ('sample36', 'barolo', 1.8985, 0.1762),
    ('sample37', 'barolo', 1.3810, 0.6568),
    ('sample38', 'barolo', 1.1191, 0.1138),
    ('sample39', 'barolo', 1.4980, -0.7673),
    ('sample40', 'barolo', 2.5227, 1.7979),
    ('sample41', 'barolo', 2.5808, 0.7774),
    ('sample42', 'barolo', 0.6666, 0.1695),
    ('sample43', 'barolo', 3.0622, 1.1527),
    ('sample44', 'barolo', 0.4609, 0.3298),
    ('sample45', 'barolo', 2.0954, -0.0708),
    ('sample46', 'barolo', 1.1330, 1.7721),
    ('sample47', 'barolo', 2.7189, 1.1880),
    ('sample48', 'barolo', 2.8134, 0.6444),
    ('sample49', 'barolo', 2.0042, 1.2435),
    ('sample50', 'barolo', 2.6999, 1.7470),
    ('sample51', 'barolo', 3.2059, 0.1665),
    ('sample52', 'barolo', 2.8509, 0.7432),
    ('sample53', 'barolo', 3.4957, 1.6082),
    ('sample54', 'barolo', 2.2185, 1.8699),
    ('sample55', 'barolo', 2.1409, 1.0139),
    ('sample56', 'barolo', 2.4624, 1.3253),
    ('sample57', 'barolo', 2.7338, 1.4325),
    ('sample58', 'barolo', 2.1676, 1.2088),
    ('sample59', 'barolo', 3.1305, 1.7267),
    ('sample60', 'grignolino', -0.9260, -3.0648),
    ('sample61', 'grignolino', -1.5381, -1.3776),
    ('sample62', 'grignolino', -1.8311, -0.8276),
    ('sample63', 'grignolino', 0.0305, -1.2592),
    ('sample64', 'grignolino', 2.0445, -1.9196),
    ('sample65', 'grignolino', -0.6080, -1.9027),
    ('sample66', 'grignolino', 0.8977, -0.7618),
    ('sample67', 'grignolino', 2.2422, -1.8793),
    ('sample68', 'grignolino', 0.1829, -2.4203),
    ('sample69', 'grignolino', -0.8105, -0.2199),
    ('sample70', 'grignolino', 1.9701, -1.3993),
    ('sample71', 'grignolino', -1.5678, -0.8825),
    ('sample72', 'grignolino', 1.6530, -0.9540),
    ('sample73', 'grignolino', -0.7233, -1.0607),
    ('sample74', 'grignolino', 2.5550, 0.2595),
    ('sample75', 'grignolino', 1.8274, -1.2843),
    ('sample76', 'grignolino', -0.8656, -2.4372),
    ('sample77', 'grignolino', 0.3690, -2.1478),
    ('sample78', 'grignolino', -1.4533, -1.3795),
    ('sample79', 'grignolino', 1.2594, -0.7687),
    ('sample80', 'grignolino', 0.3751, -1.0242),
    ('sample81', 'grignolino', 0.7599, -3.3656),
    ('sample82', 'grignolino', 1.0317, -1.4466),
    ('sample83', 'grignolino', -0.4935, -2.3745),
    ('sample84', 'grignolino', -2.5318, -0.0872),
    ('sample85', 'grignolino', 0.8330, -1.4695),
    ('sample86', 'grignolino', 0.7857, -2.0209),
    ('sample87', 'grignolino', -0.8046, -2.2275),
    ('sample88', 'grignolino', -0.5565, -2.3663),
    ('sample89', 'grignolino', -1.1120, -1.7972),
    ('sample90', 'grignolino', -0.5542, -2.6501),
    ('sample91', 'grignolino', -1.3455, -2.1120),
    ('sample92', 'grignolino', -1.5601, -1.8470),
    ('sample93', 'grignolino', -1.9271, -1.5551),
    ('sample94', 'grignolino', 0.7446, -2.3064),
    ('sample95', 'grignolino', 0.9548, -2.2173),
    ('sample96', 'grignolino', 2.5367, 0.1688),
    ('sample97', 'grignolino', -0.5424, -0.3679),
    ('sample98', 'grignolino', 1.0281, -2.5584),
    ('sample99', 'grignolino', 2.2456, -1.4287),
    ('sample100', 'grignolino', 1.4062, -2.1601),
    ('sample101', 'grignolino', 0.7955, -2.3703),
    ('sample102', 'grignolino', -0.5480, -2.2867),
    ('sample103', 'grignolino', -0.1607, -1.1612),
    ('sample104', 'grignolino', -0.6579, -2.6724),
    ('sample105', 'grignolino', 0.3913, -2.0928),
    ('sample106', 'grignolino', -1.7675, -1.7125),
    ('sample107', 'grignolino', -0.3652, -2.1633),
    ('sample108', 'grignolino', -1.6161, -1.3518),
    ('sample109', 'grignolino', 0.0823, -2.2997),
    ('sample110', 'grignolino', 1.5738, -1.4579),
    ('sample111', 'grignolino', 1.4166, -1.4142),
    ('sample112', 'grignolino', -0.2779, -1.9251),
    ('sample113', 'grignolino', -1.2995, -0.7610),
    ('sample114', 'grignolino', -0.4558, -2.2630),
    ('sample115', 'grignolino', -0.4928, -1.9336),
    ('sample116', 'grignolino', 0.4807, -3.8609),
    ('sample117', 'grignolino', -0.2522, -2.8136),
    ('sample118', 'grignolino', -0.1069, -1.9235),
    ('sample119', 'grignolino', -2.4262, -1.2536),
    ('sample120', 'grignolino', -0.5495, -2.2159),
    ('sample121', 'grignolino', 0.7375, -1.4050),
    ('sample122', 'grignolino', 1.3326, 0.2526),
    ('sample123', 'grignolino', -1.1738, -0.6621),
    ('sample124', 'grignolino', -0.4610, -0.6165),
    ('sample125', 'grignolino', 0.9757, -1.4415),
    ('sample126', 'grignolino', -0.0965, -2.1041),
    ('sample127', 'grignolino', 0.0384, -1.2632),
    ('sample128', 'grignolino', -1.5927, -1.2047),
    ('sample129', 'grignolino', -0.4782, -1.9334),
    ('sample130', 'grignolino', -1.7878, -1.1471),
    ('sample131', 'barbera', -1.3234, 0.1699),
    ('sample132', 'barbera', -2.3778, 0.3735),
    ('sample133', 'barbera', -2.9287, 0.2631),
    ('sample134', 'barbera', -2.1408, 0.3672),
    ('sample135', 'barbera', -2.3632, -0.4583),
    ('sample136', 'barbera', -3.0552, 0.3524),
    ('sample137', 'barbera', -3.9047, 0.1541),
    ('sample138', 'barbera', -3.9254, 0.6578),
    ('sample139', 'barbera', -3.0856, 0.3479),
    ('sample140', 'barbera', -2.3678, 0.2912),
    ('sample141', 'barbera', -2.7710, 0.2860),
    ('sample142', 'barbera', -2.2801, 0.3715),
    ('sample143', 'barbera', -2.9772, 0.4878),
    ('sample144', 'barbera', -2.3685, 0.4810),
    ('sample145', 'barbera', -2.2036, 1.1568),
    ('sample146', 'barbera', -2.6182, 0.5616),
    ('sample147', 'barbera', -4.2686, 0.6478),
    ('sample148', 'barbera', -3.5726, 1.2691),
    ('sample149', 'barbera', -2.7992, 1.5661),
    ('sample150', 'barbera', -2.8915, 2.0353),
    ('sample151', 'barbera', -2.3142, 2.3497),
    ('sample152', 'barbera', -2.5427, 2.0395),
    ('sample153', 'barbera', -1.8074, 1.5233),
    ('sample154', 'barbera', -2.7524, 2.1329),
    ('sample155', 'barbera', -2.7295, 0.4087),
    ('sample156', 'barbera', -3.5947, 1.7973),
    ('sample157', 'barbera', -2.8817, 1.9198),
    ('sample158', 'barbera', -3.3826, 1.3082),
    ('sample159', 'barbera', -1.0452, 3.5052),
    ('sample160', 'barbera', -1.6054, 2.3999),
    ('sample161', 'barbera', -3.1343, 0.7361),
    ('sample162', 'barbera', -2.2339, 1.1722),
    ('sample163', 'barbera', -2.8397, 0.5545),
    ('sample164', 'barbera', -2.5902, 0.6960),
    ('sample165', 'barbera', -2.9410, 1.5509),
    ('sample166', 'barbera', -3.5201, 0.8800),
    ('sample167', 'barbera', -2.3993, 2.5851),
    ('sample168', 'barbera', -2.9208, 1.2709),
    ('sample169', 'barbera', -2.1753, 2.0717),
    ('sample170', 'barbera', -2.3742, 2.5814),
    ('sample171', 'barbera', -3.2026, -0.2505),
    ('sample172', 'barbera', -3.6676, 0.8454),
    ('sample173', 'barbera', -2.4586, 2.1876),
    ('sample174', 'barbera', -3.3610, 2.2101),
    ('sample175', 'barbera', -2.5946, 1.7523),
    ('sample176', 'barbera', -2.6703, 2.7531),
    ('sample177', 'barbera', -2.3803, 2.2909),
    ('sample178', 'barbera', -3.1997, 2.7611),
]
VAR_PC1 = 36.2
VAR_PC2 = 19.2


GROUPS = ("barolo", "grignolino", "barbera")
GROUP_INDEX = {group: number for number, group in enumerate(GROUPS)}
COLOURS = {"barolo": "#E64B35", "grignolino": "#4DBBD5", "barbera": "#00A087"}

DATA = ColumnTable(
    [
        ("pc1", Column("float", [row[2] for row in SAMPLES])),
        ("pc2", Column("float", [row[3] for row in SAMPLES])),
        (
            "group",
            Column("categorical", [GROUP_INDEX[row[1]] for row in SAMPLES], levels=GROUPS),
        ),
    ]
)

SIZE = [7.0, 5.0]


def build():
    plot = (
        ggplot(DATA, aes(x="pc1", y="pc2", colour="group"))
        + geom_point(size=2.6)
        + stat_ellipse(level=0.68)
        + scale_colour_manual(values=COLOURS)
        + scale_x_continuous(expand=(0.05, 0.05))
        + scale_y_continuous(expand=(0.05, 0.05))
        + labs(x=f"PC1 ({VAR_PC1}%)", y=f"PC2 ({VAR_PC2}%)", colour="group")
        + theme_bw()
    )
    return {"plot": plot, "size": SIZE}
