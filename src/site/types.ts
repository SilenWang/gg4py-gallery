/** 站点数据结构 —— 由 `pixi run build:data` 写进 dist/data/gallery.json。 */

export interface Localized {
  zh: string;
  en: string;
}

export interface SourceRef {
  label: string;
  url?: string | null;
}

export interface GalleryCase {
  id: string;
  /** SIL-1452 稳定编号（meta.toml 的 `no`，只增不减）：卡片/详情/`?case=<编号>` 深链都用它。
   *  线上不逐案例落盘——gallery.json 以顶层 `nos`（zigzag 差值）打包，加载时由
   *  `loadData` 解码回填，内存契约不变。 */
  no: number;
  family: string;
  /** 多标签：族标签在前（图是什么），能力标签随后（用了什么）。 */
  tags: string[];
  /** 参考来源；`url` 可缺省（本地复刻条目只有来源名）。 */
  source?: SourceRef | null;
  title: Localized;
  desc: Localized;
  insight: Localized;
  geoms: string[];
  needs: string[];
  /** 编辑器源码文件（按需 fetch，详情打开/进入编辑时才加载）。 */
  codePath: string;
  ir: string;
  thumb: string;
  /** 内在尺寸（px）= IR 的 pt 尺寸（1 pt = 1 px），卡片/精选/详情占位与现场 SVG 共用。 */
  size: [number, number];
  ci: boolean;
}

export interface Family {
  key: string;
  zh: string;
  en: string;
  count: number;
}

/** 筛选栏的标签项；结构同 `Family`，但包含跨族的能力标签。 */
export type Tag = Family;

export interface GalleryData {
  source: { repository: string; rev: string; cases: number };
  families: Family[];
  /** 标签注册表（族标签 + 能力标签）。旧数据没有该字段时回退到 `families`。 */
  tags?: Tag[];
  featured: string[];
  /** SIL-1452：与 `cases` 同序的编号 zigzag 差值（首值以 0 为基线），
   *  `loadData` 用 `decodeNos` 解回后回填到各案例的 `no`。 */
  nos: number[];
  cases: GalleryCase[];
}

export type Locale = "zh" | "en";
