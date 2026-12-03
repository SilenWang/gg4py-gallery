/** 站点数据结构 —— 由 `pixi run build:data` 写进 dist/data/gallery.json。 */

export interface Localized {
  zh: string;
  en: string;
}

export interface GalleryCase {
  id: string;
  family: string;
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

export interface GalleryData {
  source: { repository: string; rev: string; cases: number };
  families: Family[];
  featured: string[];
  cases: GalleryCase[];
}

export type Locale = "zh" | "en";
