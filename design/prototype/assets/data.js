/* Sample gallery content: metadata, gg4py snippets and plot specs. */
(function () {
  'use strict';

  /* ---------- datasets ---------- */

  var A = [
    [39.1, 18.7, 181, 3750], [39.5, 17.4, 186, 3800], [40.3, 18.0, 195, 3250],
    [36.7, 19.3, 193, 3450], [39.3, 20.6, 190, 3650], [38.9, 17.8, 181, 3625],
    [39.2, 19.6, 195, 4675], [41.1, 17.6, 182, 3200], [38.6, 21.2, 191, 3800],
    [34.6, 21.1, 198, 4400], [36.6, 17.8, 185, 3700], [38.7, 19.0, 195, 3450],
    [42.5, 20.7, 197, 4500], [34.4, 18.4, 184, 3325], [46.0, 21.5, 193, 4200],
    [37.8, 17.1, 190, 3400], [37.7, 16.8, 186, 3900], [35.9, 19.2, 180, 3800],
    [38.2, 20.8, 181, 3950], [38.8, 18.0, 190, 4500], [35.3, 18.1, 187, 3800],
    [40.6, 18.6, 193, 3800], [36.5, 16.8, 186, 3325], [37.6, 19.1, 189, 3750]
  ];
  var C = [
    [46.5, 17.9, 192, 3500], [50.0, 18.4, 196, 3900], [51.3, 19.2, 193, 3650],
    [45.4, 18.7, 188, 4100], [52.7, 19.8, 197, 3725], [45.2, 17.8, 184, 3950],
    [46.1, 18.2, 196, 4250], [51.3, 19.9, 199, 4000], [46.0, 18.0, 194, 3800],
    [51.3, 18.4, 193, 3775], [46.6, 18.1, 190, 3800], [51.7, 19.7, 197, 4325],
    [47.0, 18.9, 190, 3775], [52.0, 20.0, 202, 4100], [45.9, 18.0, 193, 3650],
    [50.5, 18.7, 197, 3900], [50.3, 18.8, 200, 3800], [49.2, 18.2, 195, 4000],
    [48.4, 17.8, 190, 3525], [50.8, 19.0, 199, 3950]
  ];
  var G = [
    [46.1, 13.2, 211, 4500], [50.0, 16.3, 230, 5700], [48.7, 14.1, 210, 4450],
    [50.2, 15.8, 218, 5700], [45.1, 14.3, 215, 4800], [46.5, 13.7, 210, 4200],
    [45.7, 13.8, 211, 4875], [49.6, 15.0, 221, 5000], [50.8, 15.5, 222, 5750],
    [46.9, 14.2, 213, 4800], [48.4, 15.6, 221, 4700], [49.0, 15.4, 217, 5350],
    [46.6, 14.0, 212, 4200], [47.5, 13.9, 214, 4800], [49.4, 15.4, 220, 5250],
    [47.3, 15.4, 220, 5350], [46.8, 13.5, 215, 4600], [49.3, 15.5, 216, 5500],
    [48.6, 15.2, 215, 5500], [49.8, 15.9, 224, 5700], [46.2, 13.9, 211, 4800],
    [48.9, 15.0, 217, 5075], [47.0, 14.0, 213, 4850], [49.2, 15.2, 221, 5500]
  ];

  function penguinRows(key, label, arr) {
    return arr.map(function (v) {
      return { sp: key, spLabel: label, bill: v[0], depth: v[1], flip: v[2], mass: v[3] };
    });
  }
  var penguins = []
    .concat(penguinRows('adelie', '阿德利', A))
    .concat(penguinRows('chinstrap', '帽带', C))
    .concat(penguinRows('gentoo', '巴布亚', G));

  var penguinGroups = [
    { key: 'adelie', label: '阿德利', cls: 'g1' },
    { key: 'chinstrap', label: '帽带', cls: 'g2' },
    { key: 'gentoo', label: '巴布亚', cls: 'g3' }
  ];

  var mtcars = [
    { mpg: 21.0, disp: 160.0, hp: 110, wt: 2.620, qsec: 16.46 },
    { mpg: 21.0, disp: 160.0, hp: 110, wt: 2.875, qsec: 17.02 },
    { mpg: 22.8, disp: 108.0, hp: 93,  wt: 2.320, qsec: 18.61 },
    { mpg: 21.4, disp: 258.0, hp: 110, wt: 3.215, qsec: 19.44 },
    { mpg: 18.7, disp: 360.0, hp: 175, wt: 3.440, qsec: 17.02 },
    { mpg: 18.1, disp: 225.0, hp: 105, wt: 3.460, qsec: 20.22 },
    { mpg: 14.3, disp: 360.0, hp: 245, wt: 3.570, qsec: 15.84 },
    { mpg: 24.4, disp: 146.7, hp: 62,  wt: 3.190, qsec: 20.00 },
    { mpg: 22.8, disp: 140.8, hp: 95,  wt: 3.150, qsec: 22.90 },
    { mpg: 19.2, disp: 167.6, hp: 123, wt: 3.440, qsec: 18.30 },
    { mpg: 17.8, disp: 167.6, hp: 123, wt: 3.440, qsec: 18.90 },
    { mpg: 16.4, disp: 275.8, hp: 180, wt: 4.070, qsec: 17.40 },
    { mpg: 17.3, disp: 275.8, hp: 180, wt: 3.730, qsec: 17.60 },
    { mpg: 15.2, disp: 275.8, hp: 180, wt: 3.780, qsec: 18.00 },
    { mpg: 10.4, disp: 472.0, hp: 205, wt: 5.250, qsec: 17.98 },
    { mpg: 10.4, disp: 460.0, hp: 215, wt: 5.424, qsec: 17.82 },
    { mpg: 14.7, disp: 440.0, hp: 230, wt: 5.345, qsec: 17.42 },
    { mpg: 32.4, disp: 78.7,  hp: 66,  wt: 2.200, qsec: 19.47 },
    { mpg: 30.4, disp: 75.7,  hp: 52,  wt: 1.615, qsec: 18.52 },
    { mpg: 33.9, disp: 71.1,  hp: 65,  wt: 1.835, qsec: 19.90 },
    { mpg: 21.5, disp: 120.1, hp: 97,  wt: 2.465, qsec: 20.01 },
    { mpg: 15.5, disp: 318.0, hp: 150, wt: 3.520, qsec: 16.87 },
    { mpg: 15.2, disp: 304.0, hp: 150, wt: 3.435, qsec: 17.30 },
    { mpg: 13.3, disp: 350.0, hp: 245, wt: 3.840, qsec: 15.41 },
    { mpg: 19.2, disp: 400.0, hp: 175, wt: 3.845, qsec: 17.05 },
    { mpg: 27.3, disp: 79.0,  hp: 66,  wt: 1.935, qsec: 18.90 },
    { mpg: 26.0, disp: 120.3, hp: 91,  wt: 2.140, qsec: 16.70 },
    { mpg: 30.4, disp: 95.1,  hp: 113, wt: 1.513, qsec: 16.90 },
    { mpg: 15.8, disp: 351.0, hp: 264, wt: 3.170, qsec: 14.50 },
    { mpg: 19.7, disp: 145.0, hp: 175, wt: 2.770, qsec: 15.50 },
    { mpg: 15.0, disp: 301.0, hp: 335, wt: 3.570, qsec: 14.60 },
    { mpg: 21.4, disp: 121.0, hp: 109, wt: 2.780, qsec: 18.60 }
  ];

  var unemployment = [
    [2000, 5.8], [2000.5, 5.9], [2001, 6.4], [2001.5, 7.2],
    [2002, 8.0], [2002.5, 8.7], [2003, 8.8], [2003.5, 9.1],
    [2004, 9.0], [2004.5, 8.6], [2005, 8.3], [2005.5, 7.9],
    [2006, 7.4], [2006.5, 7.3], [2007, 7.5], [2007.5, 7.7],
    [2008, 8.6], [2008.5, 10.6], [2009, 13.6], [2009.5, 17.4],
    [2010, 19.2], [2010.5, 18.6], [2011, 18.2], [2011.5, 17.5],
    [2012, 17.7], [2012.5, 16.9], [2013, 16.5], [2013.5, 15.2],
    [2014, 14.0], [2014.5, 13.1], [2015, 12.6], [2015.5, 12.2]
  ];

  var savings = [
    [2000, 4.5], [2000.5, 4.2], [2001, 4.0], [2001.5, 3.8],
    [2002, 4.1], [2002.5, 4.6], [2003, 4.2], [2003.5, 4.0],
    [2004, 3.7], [2004.5, 3.4], [2005, 3.2], [2005.5, 3.0],
    [2006, 3.4], [2006.5, 3.6], [2007, 3.3], [2007.5, 3.0],
    [2008, 2.6], [2008.5, 3.4], [2009, 5.8], [2009.5, 6.5],
    [2010, 5.6], [2010.5, 5.9], [2011, 5.9], [2011.5, 5.4],
    [2012, 5.8], [2012.5, 7.4], [2013, 6.6], [2013.5, 5.9],
    [2014, 5.5], [2014.5, 5.2], [2015, 5.4], [2015.5, 5.1]
  ];

  var hwyByClass = [
    { label: '紧凑型', values: [26, 29, 32, 27, 31, 34, 29, 28, 33, 26] },
    { label: '中型', values: [27, 26, 29, 30, 24, 28, 27] },
    { label: '小型', values: [26, 29, 33, 28, 31, 35, 27] },
    { label: 'SUV', values: [18, 20, 17, 22, 19, 15, 21, 18] },
    { label: '皮卡', values: [17, 19, 15, 18, 16, 20] },
    { label: '双座跑车', values: [26, 25, 28, 24] }
  ];

  var irisWidth = [
    { label: 'setosa', cls: 'g1', values: [3.5, 3.4, 3.2, 3.1, 3.6, 3.9, 3.4, 3.4, 2.9, 3.1, 3.7, 3.4, 3.0, 3.0, 4.0, 4.4, 3.9, 3.5, 3.8, 3.8, 2.3, 3.4, 3.0, 3.2] },
    { label: 'versicolor', cls: 'g2', values: [3.2, 3.2, 3.1, 2.3, 2.8, 2.8, 3.3, 2.4, 2.9, 2.7, 2.0, 3.0, 2.2, 2.9, 2.9, 3.1, 3.0, 2.7, 2.2, 2.5, 2.8, 2.7, 2.9, 2.8] },
    { label: 'virginica', cls: 'g3', values: [3.3, 2.7, 3.0, 2.9, 3.0, 3.0, 2.5, 2.9, 2.5, 3.6, 3.2, 2.7, 3.0, 2.5, 2.8, 3.2, 3.0, 3.8, 2.6, 3.0, 3.4, 3.1, 3.0, 3.0] }
  ];

  var facetIris = [
    {
      label: 'setosa', cls: 'g1',
      points: [[5.1, 1.4], [4.9, 1.4], [4.7, 1.3], [4.6, 1.5], [5.0, 1.4], [5.4, 1.7], [4.6, 1.4], [5.0, 1.5],
        [4.4, 1.4], [4.9, 1.5], [5.4, 1.5], [4.8, 1.6], [4.8, 1.4], [4.3, 1.1], [5.8, 1.2], [5.7, 1.5],
        [5.4, 1.3], [5.1, 1.4], [5.7, 1.7], [5.1, 1.5]]
    },
    {
      label: 'versicolor', cls: 'g2',
      points: [[7.0, 4.7], [6.4, 4.5], [6.9, 4.9], [5.5, 4.0], [6.5, 4.6], [5.7, 4.5], [6.3, 4.7], [4.9, 3.3],
        [6.6, 4.6], [5.2, 3.9], [5.0, 3.5], [5.9, 4.2], [6.0, 4.0], [6.1, 4.7], [5.6, 3.6], [6.7, 4.4],
        [5.6, 4.5], [5.8, 4.1], [6.2, 4.5], [5.6, 3.9]]
    },
    {
      label: 'virginica', cls: 'g3',
      points: [[6.3, 6.0], [5.8, 5.1], [7.1, 5.9], [6.3, 5.6], [6.5, 5.8], [7.6, 6.6], [4.9, 4.5], [7.3, 6.3],
        [6.7, 5.8], [7.2, 6.1], [6.5, 5.1], [6.4, 5.3], [6.8, 5.5], [5.7, 5.0], [5.8, 5.1], [6.4, 5.3],
        [6.5, 5.5], [7.7, 6.7], [7.7, 6.9], [6.0, 5.0]]
    }
  ];

  var smoothPoints = mtcars.map(function (d) { return [d.wt, d.mpg]; });

  /* ---------- gallery ---------- */

  var examples = [
    {
      id: 'penguins-scatter',
      title: '企鹅的喙长与鳍长',
      desc: '按物种着色后，三个簇几乎自动分开——散点图最擅长的事。',
      category: '关系',
      catKey: 'relation',
      geom: 'geom_point',
      geoms: ['geom_point', 'scale_color_manual', 'theme_minimal'],
      dataset: 'penguins',
      dataNote: 'Palmer Penguins · 68 个观测',
      keywords: ['散点', 'scatter', '物种', '相关性', '点图'],
      alt: '企鹅喙长与鳍长的散点图，三个物种分别用蓝、红与绿标出。',
      insight: '颜色不是装饰，而是第三个维度：aes() 把 species 映射到 color，三个物种在同一坐标系里自然分群。巴布亚企鹅的鳍明显更长，而喙长的重叠说明单一特征并不足以区分物种。',
      legend: [
        { label: '阿德利', cls: 'g1' },
        { label: '帽带', cls: 'g2' },
        { label: '巴布亚', cls: 'g3' }
      ],
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import penguins\n\n' +
        'gg.ggplot(\n' +
        '    penguins,\n' +
        '    gg.aes(x="bill_mm", y="flipper_mm", color="species")\n' +
        ') + gg.geom_point(size=2.4, alpha=0.9) \\\n' +
        '  + gg.scale_color_manual(["#1A73E8", "#D93025", "#188038"]) \\\n' +
        '  + gg.labs(x="喙长 (mm)", y="鳍长 (mm)", color="物种") \\\n' +
        '  + gg.theme_minimal()',
      spec: {
        type: 'scatter', rows: penguins, x: 'bill', y: 'flip', colorField: 'sp',
        groups: penguinGroups, xLabel: '喙长 (mm)', yLabel: '鳍长 (mm)'
      }
    },
    {
      id: 'unemployment-line',
      title: '失业中位时长，2000–2015',
      desc: '一条折线就够了：把时间放在 x 轴，趋势自己会说话。',
      category: '趋势',
      catKey: 'trend',
      geom: 'geom_line',
      geoms: ['geom_line', 'scale_x_date', 'theme_minimal'],
      dataset: 'economics',
      dataNote: 'ggplot2 economics · 2000–2015',
      keywords: ['折线', 'line', '时间序列', '趋势', '经济'],
      alt: '2000 至 2015 年失业中位时长的折线图，2009 年后明显上升。',
      insight: '折线的价值在于连续：单月的起伏可能只是噪声，而一段时间的形状才是信号。2009 年前后的陡升，对应的是金融危机之后长期失业比例的上升。',
      legend: null,
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import economics\n\n' +
        'gg.ggplot(economics, gg.aes(x="date", y="uempmed")) \\\n' +
        '  + gg.geom_line(color="#1A73E8", size=1.1) \\\n' +
        '  + gg.scale_x_date(breaks="4 years", labels="%Y") \\\n' +
        '  + gg.labs(x="", y="失业中位时长 (周)") \\\n' +
        '  + gg.theme_minimal()',
      spec: {
        type: 'line', points: unemployment, cls: 'g2',
        xLabel: '年份', yLabel: '失业中位时长 (周)', xYear: true
      }
    },
    {
      id: 'bill-depth-hist',
      title: '喙深都落在哪里',
      desc: '直方图把连续变量切成区间，分布的形状立刻显现。',
      category: '分布',
      catKey: 'distribution',
      geom: 'geom_histogram',
      geoms: ['geom_histogram', 'labs', 'theme_minimal'],
      dataset: 'penguins',
      dataNote: 'Palmer Penguins · 68 个观测',
      keywords: ['直方图', 'histogram', '分布', '频数', '喙深'],
      alt: '企鹅喙深的直方图，分布呈双峰形态。',
      insight: '双峰不是噪声：体型较大的巴布亚企鹅喙更浅，与另外两个物种形成了两个中心。换一个分组变量再画一次，往往比反复调整区间更能解释形状。',
      legend: null,
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import penguins\n\n' +
        'gg.ggplot(penguins, gg.aes(x="bill_depth_mm")) \\\n' +
        '  + gg.geom_histogram(bins=13, fill="#1A73E8", color="white", size=0.3) \\\n' +
        '  + gg.labs(x="喙深 (mm)", y="个体数") \\\n' +
        '  + gg.theme_minimal()',
      spec: {
        type: 'hist', values: penguins.map(function (d) { return d.depth; }),
        bins: 13, xLabel: '喙深 (mm)', yLabel: '个体数'
      }
    },
    {
      id: 'species-bar',
      title: '三种企鹅的平均喙长',
      desc: '比较类别均值时，柱状图的长度比数字更直观。',
      category: '比较',
      catKey: 'comparison',
      geom: 'geom_col',
      geoms: ['geom_col', 'geom_text', 'scale_fill_manual'],
      dataset: 'penguins',
      dataNote: 'Palmer Penguins · 按物种分组',
      keywords: ['柱状图', 'bar', '均值', '比较', '物种'],
      alt: '三种企鹅平均喙长的柱状图，帽带与巴布亚接近，阿德利较短。',
      insight: '柱子从零开始，长度才能被正确解读——这是柱状图最容易被破坏的一条规则。数值标签只是补充，真正的比较发生在柱子的长度之间。',
      legend: null,
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import penguins\n\n' +
        'means = penguins.groupby("species", as_index=False)["bill_mm"].mean()\n\n' +
        'gg.ggplot(means, gg.aes(x="species", y="bill_mm", fill="species")) \\\n' +
        '  + gg.geom_col(width=0.56) \\\n' +
        '  + gg.geom_text(gg.aes(label="bill_mm"), nudge_y=0.8, size=9) \\\n' +
        '  + gg.scale_fill_manual(["#1A73E8", "#D93025", "#188038"]) \\\n' +
        '  + gg.labs(x="", y="平均喙长 (mm)") \\\n' +
        '  + gg.theme_minimal() + gg.theme(legend_position="none")',
      spec: {
        type: 'bar',
        items: [
          { label: '阿德利', value: 38.8, cls: 'g1' },
          { label: '帽带', value: 48.8, cls: 'g2' },
          { label: '巴布亚', value: 47.5, cls: 'g3' }
        ],
        yLabel: '平均喙长 (mm)'
      }
    },
    {
      id: 'mtcars-heatmap',
      title: 'mtcars：变量之间的相关性',
      desc: '把相关系数矩阵铺成颜色，正负强弱一眼可辨。',
      category: '关系',
      catKey: 'relation',
      geom: 'geom_tile',
      geoms: ['geom_tile', 'scale_fill_gradient2', 'geom_text'],
      dataset: 'mtcars',
      dataNote: 'mtcars · 32 款车型',
      keywords: ['热力图', 'heatmap', '相关性', '矩阵', 'tile'],
      alt: 'mtcars 五个变量的相关系数热力图，油耗与车重呈强负相关。',
      insight: '热力图牺牲了精确读数，换来整体图案：mpg 与 wt、disp、hp 的格子一眼就能看出强烈的负相关，而 disp 与 wt 之间接近 0.9。需要精确值时，再叠加数值标签。',
      legend: [
        { label: '负相关', cls: 'g2' },
        { label: '正相关', cls: 'g1' }
      ],
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import mtcars\n\n' +
        'corr = mtcars[["mpg", "disp", "hp", "wt", "qsec"]].corr()\n' +
        'long = corr.reset_index().melt(id_vars="index")\n\n' +
        'gg.ggplot(long, gg.aes(x="index", y="variable", fill="value")) \\\n' +
        '  + gg.geom_tile(color="white", size=0.8) \\\n' +
        '  + gg.geom_text(gg.aes(label="value"), digits=2, size=8) \\\n' +
        '  + gg.scale_fill_gradient2(low="#D93025", mid="#F8FAFD", high="#1A73E8", midpoint=0) \\\n' +
        '  + gg.labs(x="", y="") + gg.theme_minimal()',
      spec: {
        type: 'heatmap', rows: mtcars,
        fields: ['mpg', 'disp', 'hp', 'wt', 'qsec']
      }
    },
    {
      id: 'iris-violin',
      title: '鸢尾花萼宽的分布',
      desc: '小提琴图 = 箱线图 + 密度：既看中位数，也看形状。',
      category: '分布',
      catKey: 'distribution',
      geom: 'geom_violin',
      geoms: ['geom_violin', 'geom_boxplot', 'theme_minimal'],
      dataset: 'iris',
      dataNote: "Anderson's Iris · 72 个观测",
      keywords: ['小提琴', 'violin', '密度', '分布', '鸢尾'],
      alt: '三种鸢尾花萼片宽的分布小提琴图。',
      insight: '箱线图告诉你四分位，小提琴图还告诉你密度在哪里堆积。setosa 的萼宽明显更集中，而 virginica 的尾部更长——这些差异在单纯的中位数比较里会消失。',
      legend: [
        { label: 'setosa', cls: 'g1' },
        { label: 'versicolor', cls: 'g2' },
        { label: 'virginica', cls: 'g3' }
      ],
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import iris\n\n' +
        'gg.ggplot(iris, gg.aes(x="species", y="sepal_width", fill="species")) \\\n' +
        '  + gg.geom_violin(trim=False, alpha=0.5, color=None) \\\n' +
        '  + gg.geom_boxplot(width=0.12, outlier_shape=None, fill="white") \\\n' +
        '  + gg.labs(x="", y="萼片宽 (cm)") \\\n' +
        '  + gg.theme_minimal() + gg.theme(legend_position="none")',
      spec: {
        type: 'violin', groups: irisWidth, yLabel: '萼片宽 (cm)'
      }
    },
    {
      id: 'savings-area',
      title: '储蓄率随周期起伏',
      desc: '面积图强调累积量：基线之上的每一次隆起都有意义。',
      category: '趋势',
      catKey: 'trend',
      geom: 'geom_area',
      geoms: ['geom_area', 'geom_line', 'theme_minimal'],
      dataset: 'economics',
      dataNote: 'ggplot2 economics · 2000–2015',
      keywords: ['面积', 'area', '时间序列', '储蓄', '趋势'],
      alt: '个人储蓄率随年份变化的面积图，2008 年后出现明显隆起。',
      insight: '面积图适合从零开始的量：填色让「高于基线多少」变得可感。这里 2008 年之后储蓄率的抬升清晰可见，与折线相比，面积更强调体量而非仅仅方向。',
      legend: null,
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import economics\n\n' +
        'gg.ggplot(economics, gg.aes(x="date", y="psavert")) \\\n' +
        '  + gg.geom_area(fill="#1A73E8", alpha=0.18) \\\n' +
        '  + gg.geom_line(color="#1A73E8", size=0.9) \\\n' +
        '  + gg.labs(x="", y="个人储蓄率 (%)") \\\n' +
        '  + gg.theme_minimal()',
      spec: {
        type: 'area', points: savings, cls: 'g1',
        xLabel: '年份', yLabel: '个人储蓄率 (%)', xYear: true
      }
    },
    {
      id: 'mpg-box',
      title: '不同级别车型的高速油耗',
      desc: '箱线图把中位数、四分位与离群值压缩进一张图。',
      category: '比较',
      catKey: 'comparison',
      geom: 'geom_boxplot',
      geoms: ['geom_boxplot', 'coord_flip', 'theme_minimal'],
      dataset: 'mpg',
      dataNote: 'ggplot2 mpg · 6 个级别',
      keywords: ['箱线', 'boxplot', '四分位', '离群值', '油耗'],
      alt: '六个车型级别高速油耗的箱线图，双座跑车的分布最宽。',
      insight: '箱体是中间 50% 的数据，胡须之外的点值得单独追问。双座跑车的箱体偏高但离散度大，说明「级别」只是一个粗糙的分组变量。',
      legend: null,
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import mpg\n\n' +
        'gg.ggplot(mpg, gg.aes(x="class", y="hwy", fill="class")) \\\n' +
        '  + gg.geom_boxplot(width=0.5, outlier_size=1.6, alpha=0.85) \\\n' +
        '  + gg.labs(x="", y="高速油耗 (mpg)") \\\n' +
        '  + gg.theme_minimal() + gg.theme(legend_position="none")',
      spec: {
        type: 'box', groups: hwyByClass, yLabel: '高速油耗 (mpg)'
      }
    },
    {
      id: 'iris-facet',
      title: '一张图，三个物种',
      desc: '分面把同一套映射复制到子集上，比较发生在结构层面。',
      category: '分面',
      catKey: 'facet',
      geom: 'facet_wrap',
      geoms: ['facet_wrap', 'geom_point', 'theme_minimal'],
      dataset: 'iris',
      dataNote: "Anderson's Iris · 每种 20 个观测",
      keywords: ['分面', 'facet', '小倍数', '子图', '鸢尾'],
      alt: '按物种分为三格的鸢尾花散点图，setosa 与另外两类明显分离。',
      insight: '分面不是简单地"拆图"，而是让同一套标度在三个子集上重复出现。共享坐标轴之后，setosa 与另外两个物种的分离程度一目了然，比在一张图里叠三色更清楚。',
      legend: [
        { label: 'setosa', cls: 'g1' },
        { label: 'versicolor', cls: 'g2' },
        { label: 'virginica', cls: 'g3' }
      ],
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import iris\n\n' +
        'gg.ggplot(iris, gg.aes(x="sepal_length", y="petal_length", color="species")) \\\n' +
        '  + gg.geom_point(size=1.8) \\\n' +
        '  + gg.facet_wrap("~ species", nrow=1) \\\n' +
        '  + gg.labs(x="萼片长 (cm)", y="花瓣长 (cm)") \\\n' +
        '  + gg.theme_minimal() + gg.theme(legend_position="none")',
      spec: {
        type: 'facet', groups: facetIris,
        xLabel: '萼片长 (cm)', yLabel: '花瓣长 (cm)'
      }
    },
    {
      id: 'mtcars-smooth',
      title: '车越重，油耗越高？',
      desc: '散点之上叠一条平滑线，趋势就不再靠肉眼猜。',
      category: '关系',
      catKey: 'relation',
      geom: 'geom_smooth',
      geoms: ['geom_smooth', 'geom_point', 'theme_minimal'],
      dataset: 'mtcars',
      dataNote: 'mtcars · 32 款车型',
      keywords: ['平滑', 'smooth', '趋势线', '回归', '车重'],
      alt: '车重与油耗的散点图，叠加一条向下弯曲的平滑趋势线。',
      insight: '散点展示全部观测，平滑线只保留趋势。曲线在轻车上更陡、在重车上趋缓，这比一条直线更贴近数据；但如果样本很少，平滑线也可能只是过拟合的产物。',
      legend: null,
      code:
        'import gg4py as gg\n' +
        'from gg4py.data import mtcars\n\n' +
        'gg.ggplot(mtcars, gg.aes(x="wt", y="mpg")) \\\n' +
        '  + gg.geom_point(color="#5F6368", alpha=0.55, size=2) \\\n' +
        '  + gg.geom_smooth(method="loess", span=1.1, se=False,\n' +
        '                  color="#1A73E8", size=1.2) \\\n' +
        '  + gg.labs(x="车重 (1000 lbs)", y="油耗 (mpg)") \\\n' +
        '  + gg.theme_minimal()',
      spec: {
        type: 'smooth', points: smoothPoints,
        xLabel: '车重 (1000 lbs)', yLabel: '油耗 (mpg)'
      }
    }
  ];

  var categories = [
    { key: 'all', label: '全部' },
    { key: 'relation', label: '关系' },
    { key: 'trend', label: '趋势' },
    { key: 'distribution', label: '分布' },
    { key: 'comparison', label: '比较' },
    { key: 'facet', label: '分面' }
  ];

  /* ---------- translations ---------- *
   * Base content above is Chinese. Adding a locale means adding one entry
   * here; the i18n framework merges it in at read time. */

  var i18n = {
    en: {
      categories: {
        all: 'All',
        relation: 'Relationship',
        trend: 'Trend',
        distribution: 'Distribution',
        comparison: 'Comparison',
        facet: 'Facet'
      },
      labels: {
        '喙长 (mm)': 'Bill length (mm)',
        '鳍长 (mm)': 'Flipper length (mm)',
        '喙深 (mm)': 'Bill depth (mm)',
        '个体数': 'Individuals',
        '平均喙长 (mm)': 'Average bill length (mm)',
        '萼片宽 (cm)': 'Sepal width (cm)',
        '萼片长 (cm)': 'Sepal length (cm)',
        '花瓣长 (cm)': 'Petal length (cm)',
        '高速油耗 (mpg)': 'Highway mpg',
        '车重 (1000 lbs)': 'Weight (1000 lbs)',
        '油耗 (mpg)': 'Fuel economy (mpg)',
        '个人储蓄率 (%)': 'Personal savings rate (%)',
        '失业中位时长 (周)': 'Median duration (weeks)',
        '年份': 'Year',
        '阿德利': 'Adelie',
        '帽带': 'Chinstrap',
        '巴布亚': 'Gentoo',
        '负相关': 'Negative',
        '正相关': 'Positive',
        '紧凑型': 'Compact',
        '中型': 'Midsize',
        '小型': 'Subcompact',
        '皮卡': 'Pickup',
        '双座跑车': 'Two-seater'
      },
      examples: {
        'penguins-scatter': {
          title: 'Penguin bill and flipper length',
          desc: 'Colour by species and the three clusters separate almost on their own — exactly what scatter plots do best.',
          dataNote: 'Palmer Penguins · 68 observations',
          keywords: ['scatter', 'species', 'correlation', 'points'],
          alt: 'Scatter plot of penguin bill length against flipper length, with the three species marked in blue, red and green.',
          insight: 'Colour is not decoration but a third dimension: aes() maps species to colour, so the three species group naturally in one coordinate system. Gentoo flippers are clearly longer, while overlapping bills show a single feature is not enough to tell species apart.'
        },
        'unemployment-line': {
          title: 'Median unemployment duration, 2000–2015',
          desc: 'A single line is enough: put time on the x-axis and the trend speaks for itself.',
          dataNote: 'ggplot2 economics · 2000–2015',
          keywords: ['line', 'time series', 'trend', 'economics'],
          alt: 'Line chart of median unemployment duration from 2000 to 2015, rising sharply after 2009.',
          insight: 'A line earns its keep through continuity: monthly jitter may be noise, but the shape over time is signal. The steep rise around 2009 matches the increase in long-term unemployment after the financial crisis.'
        },
        'bill-depth-hist': {
          title: 'Where bill depth lands',
          desc: 'A histogram slices a continuous variable into bins so the shape of the distribution appears at once.',
          dataNote: 'Palmer Penguins · 68 observations',
          keywords: ['histogram', 'distribution', 'frequency', 'bill depth'],
          alt: 'Histogram of penguin bill depth showing a bimodal distribution.',
          insight: 'Two peaks are not noise: the larger Gentoo penguins have shallower bills, forming a second centre with the other two species. Re-plotting with a different grouping variable often explains the shape better than tweaking the bins.'
        },
        'species-bar': {
          title: 'Average bill length by species',
          desc: 'When comparing category means, bar length reads faster than numbers.',
          dataNote: 'Palmer Penguins · grouped by species',
          keywords: ['bar', 'mean', 'comparison', 'species'],
          alt: 'Bar chart of average bill length for three penguin species; Chinstrap and Gentoo are close, Adelie shorter.',
          insight: 'Bars must start at zero for their length to be read correctly — the rule most often broken in bar charts. Value labels only supplement; the real comparison happens between bar lengths.'
        },
        'mtcars-heatmap': {
          title: 'mtcars: correlations between variables',
          desc: 'Lay the correlation matrix out as colour and strength plus sign become obvious.',
          dataNote: 'mtcars · 32 car models',
          keywords: ['heatmap', 'correlation', 'matrix', 'tile'],
          alt: 'Correlation heatmap of five mtcars variables; fuel economy is strongly negatively correlated with weight.',
          insight: 'A heatmap trades precise reading for overall pattern: the cells for mpg against wt, disp and hp show strong negative correlation at a glance, while disp and wt sit near 0.9. Add value labels when exact numbers matter.'
        },
        'iris-violin': {
          title: 'Distribution of iris sepal width',
          desc: 'A violin plot = box plot + density: see the median and the shape.',
          dataNote: "Anderson's Iris · 72 observations",
          keywords: ['violin', 'density', 'distribution', 'iris'],
          alt: 'Violin plots of sepal width for three iris species.',
          insight: 'A box plot tells you the quartiles; a violin plot also shows where the density piles up. Setosa sepal width is clearly tighter while virginica has a longer tail — differences that vanish when you compare medians alone.'
        },
        'savings-area': {
          title: 'Savings rate rises and falls with the cycle',
          desc: 'An area chart emphasises accumulated amount: every bulge above the baseline counts.',
          dataNote: 'ggplot2 economics · 2000–2015',
          keywords: ['area', 'time series', 'savings', 'trend'],
          alt: 'Area chart of the personal savings rate over time, with a clear bulge after 2008.',
          insight: 'Area charts suit quantities that start at zero: the fill makes “how far above baseline” tangible. The post-2008 rise in the savings rate is clearly visible here; compared with a line, area stresses volume rather than direction alone.'
        },
        'mpg-box': {
          title: 'Highway fuel economy by vehicle class',
          desc: 'A box plot compresses median, quartiles and outliers into one chart.',
          dataNote: 'ggplot2 mpg · 6 classes',
          keywords: ['boxplot', 'quartile', 'outlier', 'fuel economy'],
          alt: 'Box plots of highway fuel economy for six vehicle classes; two-seaters have the widest spread.',
          insight: 'The box is the middle 50% of the data; points beyond the whiskers deserve their own questions. Two-seaters have a high box but wide spread, showing “class” is only a coarse grouping variable.'
        },
        'iris-facet': {
          title: 'One chart, three species',
          desc: 'Facets copy the same mapping onto subsets so comparison happens at the level of structure.',
          dataNote: "Anderson's Iris · 20 observations each",
          keywords: ['facet', 'small multiples', 'panels', 'iris'],
          alt: 'Iris scatter plot split into three panels by species; setosa is clearly separated from the other two.',
          insight: 'Faceting is not just “splitting” a chart: it repeats the same scales across three subsets. With shared axes, the separation of setosa from the other species is obvious — clearer than three colours overlaid in one panel.'
        },
        'mtcars-smooth': {
          title: 'Heavier cars, worse mileage?',
          desc: 'Overlay a smooth line on the scatter and the trend no longer needs eyeballing.',
          dataNote: 'mtcars · 32 car models',
          keywords: ['smooth', 'trend line', 'regression', 'weight'],
          alt: 'Scatter plot of car weight against fuel economy with a downward-curving smooth trend line.',
          insight: 'The scatter shows every observation; the smooth line keeps only the trend. The curve is steeper for light cars and flattens for heavy ones — closer to the data than a straight line, though with few samples a smooth line can also be overfitting.'
        }
      }
    }
  };

  window.GG4PY_GALLERY = {
    examples: examples,
    categories: categories,
    featured: 'penguins-scatter',
    i18n: i18n
  };
})();
