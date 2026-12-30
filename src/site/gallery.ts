/** 图库：79 张卡片、族 chips、中英文搜索、筛选与空状态。
 *
 * 布局与类名全部沿用 `design/prototype`：`.gallery-grid` / `.card` / `.card-top` /
 * `.card-chart` / `.card-body` / `.card-foot`。唯一替换是原先 `charts.js` 手绘的
 * SVG 换成了构建期缩略图 `<img>`（技术方案 §4.2）。
 */

import { escapeHtml } from "./highlight";
import { locale, pick, t } from "./i18n";
import type { GalleryCase, GalleryData, Localized } from "./types";

export interface GalleryElements {
  grid: HTMLElement;
  chips: HTMLElement;
  count: HTMLElement;
  empty: HTMLElement;
  state: HTMLElement;
}

const ALL = "all";

export class Gallery {
  private data: GalleryData | null = null;
  private cases: GalleryCase[] = [];
  private byId = new Map<string, GalleryCase>();
  /** SIL-1452 稳定编号 → 案例：`?case=<编号>` 深链与编号搜索用。 */
  private byNumber = new Map<number, GalleryCase>();
  private cards = new Map<string, HTMLElement>();
  private tag = ALL;
  private query = "";
  private featureId: string | null = null;
  private featurePool: string[] = [];
  private resizeTimer: number | null = null;
  private placeFrame: number | null = null;
  private readonly reduceMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)",
  ).matches;

  private readonly tagMoreBtn = document.getElementById("tag-more-btn") as
    | HTMLButtonElement
    | null;
  private readonly tagMoreCount = document.getElementById("tag-more-count");
  private readonly tagPanel = document.getElementById("tag-panel");
  private readonly tagPanelList = document.getElementById("tag-panel-list");
  private readonly tagPanelEmpty = document.getElementById("tag-panel-empty");
  private readonly tagSearch = document.getElementById(
    "tag-search",
  ) as HTMLInputElement | null;
  private readonly featureShuffle = document.getElementById(
    "feature-shuffle",
  ) as HTMLButtonElement | null;

  constructor(private readonly elements: GalleryElements) {
    const rail = elements.chips;
    const wrap = rail.closest<HTMLElement>(".chips-wrap");
    if (wrap) {
      const update = () => {
        const max = rail.scrollWidth - rail.clientWidth;
        wrap.classList.toggle("can-left", rail.scrollLeft > 1);
        wrap.classList.toggle("can-right", rail.scrollLeft < max - 1);
      };
      rail.addEventListener("scroll", update, { passive: true });
      this.syncRailFade = update;
    }
    window.addEventListener("resize", () => {
      this.syncRailFade();
      if (this.tagPanel && !this.tagPanel.hidden) this.placeTagPanel();
      if (this.resizeTimer) window.clearTimeout(this.resizeTimer);
      this.resizeTimer = window.setTimeout(() => this.renderChips(), 150);
    });
    this.tagMoreBtn?.addEventListener("click", () => {
      if (this.tagPanel?.hidden) this.openTagPanel();
      else this.closeTagPanel(false);
    });
    this.tagSearch?.addEventListener("input", () => this.renderTagPanel());
    this.featureShuffle?.addEventListener("click", () => this.shuffleFeature());
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && this.tagPanel && !this.tagPanel.hidden) {
        event.preventDefault();
        this.closeTagPanel(true);
      }
    });
  }

  private syncRailFade: () => void = () => {};

  get all(): GalleryCase[] {
    return this.cases;
  }

  get(id: string): GalleryCase | undefined {
    return this.byId.get(id);
  }

  /** SIL-1452：按稳定编号取案例（`?case=<纯数字>` 深链）。 */
  caseByNumber(no: number): GalleryCase | undefined {
    return this.byNumber.get(no);
  }

  setData(data: GalleryData): void {
    this.data = data;
    this.cases = data.cases;
    this.byId = new Map(data.cases.map((item) => [item.id, item]));
    this.byNumber = new Map(data.cases.map((item) => [item.no, item]));
    this.featurePool = data.featured.filter((id) => this.byId.has(id));
    if (!this.featurePool.length) {
      this.featurePool = data.cases.map((item) => item.id);
    }
    const requested = new URLSearchParams(window.location.search).get("featured");
    this.featureId =
      requested && this.byId.has(requested) ? requested : this.pickFeatured();
    this.elements.state.hidden = true;
    this.renderTitle();
    this.renderStats();
    this.renderChips();
    this.renderCards();
    this.renderFeature();
    this.applyFilter(false);
  }

  showError(): void {
    this.elements.state.hidden = false;
    this.elements.state.textContent = t("gallery.error");
  }

  /** 当前筛选结果 —— 详情弹窗「上一个/下一个」与计数都用它。 */
  visible(): GalleryCase[] {
    return this.cases.filter((item) => this.matches(item));
  }

  /** 切换语言后重绘所有文案（卡片数量不变，不重建 DOM 之外的任何状态）。 */
  relocalize(): void {
    if (!this.data) return;
    this.renderTitle();
    this.renderStats();
    this.renderChips();
    for (const item of this.cases) {
      const card = this.cards.get(item.id);
      if (!card) continue;
      const tags = card.querySelector<HTMLElement>(".card-tags");
      const title = card.querySelector(".card-body h3");
      const desc = card.querySelector(".card-body p");
      const cover = card.querySelector<HTMLElement>(".card-cover");
      const open = t("card.openAria", { title: pick(item.title) });
      if (tags) tags.innerHTML = this.tagsMarkup(item);
      if (title) title.textContent = pick(item.title);
      if (desc) desc.textContent = pick(item.desc);
      if (cover) cover.setAttribute("aria-label", open);
    }
    this.renderFeature();
    this.applyFilter(false);
    this.syncRailFade();
  }

  setQuery(value: string): void {
    this.query = value;
    this.applyFilter(true);
  }

  getQuery(): string {
    return this.query;
  }

  clearFilters(): void {
    this.tag = ALL;
    this.query = "";
    const input = document.getElementById("q") as HTMLInputElement | null;
    if (input) input.value = "";
    this.renderChips();
    this.applyFilter(true);
  }

  /* ------------------------------------------------------------------ */

  private tagEntries() {
    return this.data?.tags ?? this.data?.families ?? [];
  }

  private tagEntry(key: string) {
    return this.tagEntries().find((item) => item.key === key);
  }

  /** 标签的中文/英文文案；详情弹窗也用它，避免第二份映射。 */
  tagLabelFor(key: string): string {
    const entry = this.tagEntry(key);
    if (!entry) return key;
    return locale() === "en" ? entry.en : entry.zh;
  }

  /** 卡片顶部的标签 pill：前两个 + 「+N」，与原型同一套 tag-pill。 */
  private tagsMarkup(item: GalleryCase): string {
    const keys = item.tags?.length ? item.tags : [item.family];
    const labels = keys.map((key) => this.tagLabelFor(key));
    const shown = labels.slice(0, 2);
    const more = labels.length - shown.length;
    return (
      shown
        .map(
          (label, index) =>
            `<span class="tag-pill${index === 0 ? " is-primary" : ""}">${escapeHtml(label)}</span>`,
        )
        .join("") +
      (more > 0
        ? `<span class="tag-more">${escapeHtml(t("card.moreTags", { n: more }))}</span>`
        : "")
    );
  }

  private renderStats(): void {
    if (!this.data) return;
    const geoms = new Set(this.cases.flatMap((item) => item.geoms));
    const values: Record<string, string> = {
      examples: String(this.cases.length),
      charts: String(this.cases.length),
      families: String(this.data.families.length),
      geoms: String(geoms.size),
    };
    document.querySelectorAll<HTMLElement>("[data-stat]").forEach((node) => {
      const key = node.dataset.stat ?? "";
      if (values[key]) node.textContent = values[key];
    });
  }

  /** 标题里的张数由数据渲染（SIL-1172），不在文案里写死。 */
  private renderTitle(): void {
    const title = document.getElementById("gallery-title");
    if (title) title.textContent = t("gallery.title", { n: this.cases.length });
  }

  private tagOptions(): { key: string; label: string; count: number }[] {
    return [
      { key: ALL, label: t("chips.all"), count: this.cases.length },
      ...this.tagEntries().map((tag) => ({
        key: tag.key,
        label: locale() === "en" ? tag.en : tag.zh,
        count: tag.count,
      })),
    ];
  }

  /** 标签栏只展示前几个；「更多」面板承载全部标签与搜索。 */
  private visibleTagLimit(): number {
    const width = window.innerWidth;
    if (width >= 1180) return 6;
    if (width >= 960) return 5;
    if (width >= 720) return 4;
    return 3;
  }

  private chipNode(chip: { key: string; label: string; count: number }): HTMLElement {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "chip";
    button.dataset.cat = chip.key;
    button.innerHTML = `<span>${escapeHtml(chip.label)}</span><span class="chip-n">${chip.count}</span>`;
    button.addEventListener("click", () => this.setTag(chip.key));
    return button;
  }

  private renderChips(): void {
    if (!this.data) return;
    const all = this.tagOptions();
    const limit = this.visibleTagLimit();
    let visible = all.slice(0, limit);
    const selected = this.tag === ALL ? null : all.find((chip) => chip.key === this.tag);
    if (selected && !visible.includes(selected)) {
      visible = [
        ...visible.slice(0, Math.max(1, limit - 1)),
        selected,
      ];
    }

    const host = this.elements.chips;
    host.innerHTML = "";
    for (const chip of visible) host.appendChild(this.chipNode(chip));
    this.syncChips();
    this.syncTagMore(all, visible);
    this.syncRailFade();
    if (this.tagPanel && !this.tagPanel.hidden) this.renderTagPanel();
  }

  private syncChips(): void {
    this.elements.chips
      .querySelectorAll<HTMLElement>(".chip")
      .forEach((chip) =>
        chip.setAttribute(
          "aria-pressed",
          chip.dataset.cat === this.tag ? "true" : "false",
        ),
      );
  }

  private setTag(key: string): void {
    this.tag = key;
    this.renderChips();
    this.elements.chips
      .querySelector<HTMLElement>(`.chip[data-cat="${key}"]`)
      ?.focus();
    this.applyFilter(true);
  }

  private syncTagMore(
    all: { key: string; label: string; count: number }[],
    visible: { key: string; label: string; count: number }[],
  ): void {
    if (!this.tagMoreBtn) return;
    const hidden = all.length - visible.length;
    this.tagMoreBtn.hidden = hidden <= 0;
    if (this.tagMoreCount) this.tagMoreCount.textContent = hidden > 0 ? `+${hidden}` : "";
    if (this.tagMoreBtn.hidden) this.closeTagPanel(false);
  }

  private renderTagPanel(): void {
    if (!this.tagPanelList) return;
    const query = (this.tagSearch?.value ?? "").trim().toLowerCase();
    const tags = this.tagOptions().filter((tag) => {
      if (!query) return true;
      return `${tag.label} ${tag.key}`.toLowerCase().includes(query);
    });

    this.tagPanelList.innerHTML = "";
    for (const tag of tags) {
      const option = document.createElement("button");
      option.type = "button";
      option.className = "tag-option";
      option.dataset.cat = tag.key;
      option.setAttribute("aria-pressed", tag.key === this.tag ? "true" : "false");
      option.innerHTML = `<span>${escapeHtml(tag.label)}</span><span class="tag-option-n">${tag.count}</span>`;
      option.addEventListener("click", () => {
        this.closeTagPanel(false);
        this.setTag(tag.key);
      });
      this.tagPanelList.appendChild(option);
    }
    if (this.tagPanelEmpty) this.tagPanelEmpty.hidden = tags.length > 0;
    this.tagPanelList.hidden = tags.length === 0;
  }

  private readonly onDocPointerDown = (event: Event): void => {
    const target = event.target as Node | null;
    if (!target) return;
    if (this.tagPanel?.contains(target) || this.tagMoreBtn?.contains(target)) return;
    this.closeTagPanel(false);
  };

  /** 面板只按锚点这一侧剩余的可视高度落位：优先向下展开；下方不够高而上方更
   * 宽裕时翻到上方（`bottom: 100%`），并把 `max-height` 夹到这一侧剩余高度。
   * 首屏筛选栏还没吸顶时，向下展开会直接跑出视口（1920×1080 只有 124/420 px
   * 可见）。 */
  private placeTagPanel(): void {
    const panel = this.tagPanel;
    const anchor = this.tagMoreBtn;
    if (!panel || !anchor || panel.hidden) return;
    // --space-2：锚点与面板之间留一次，面板与视口上/下边缘再留一次。
    const gap = 8;
    panel.classList.remove("is-up");
    panel.style.removeProperty("--tag-panel-room");
    const natural = panel.getBoundingClientRect().height;
    // 面板的定位基准是最近的定位祖先：宽屏是「更多」按钮的包裹层，窄屏
    // （≤1199）是整条筛选栏，`top/bottom: 100%` 相对它算。量它才是面板真实
    // 的边界——窄屏用按钮矩形会差 2px，面板正好探出视口底。
    const parent = (panel.offsetParent as HTMLElement | null) ?? anchor;
    const rect = parent.getBoundingClientRect();
    // 面板贴着锚点那一侧、再往外 gap 才是视口边缘，所以这一侧要扣两次 gap：
    // 只扣一次时 1366×768 面板底落在 767.7/768，贴边只剩 0.3 px（SIL-1186）。
    const below = window.innerHeight - rect.bottom - gap * 2;
    const above = rect.top - gap * 2;
    const up = below < natural && above > below;
    const room = Math.max(0, up ? above : below);
    panel.classList.toggle("is-up", up);
    panel.style.setProperty("--tag-panel-room", `${Math.round(room)}px`);
  }

  /** 面板开着时页面滚动/改尺寸会改变锚点位置：按帧重算，避免展开途中跑出视口。 */
  private readonly onPanelViewportChange = (): void => {
    if (this.placeFrame !== null) return;
    this.placeFrame = window.requestAnimationFrame(() => {
      this.placeFrame = null;
      this.placeTagPanel();
    });
  };

  private openTagPanel(): void {
    if (!this.tagPanel || !this.tagMoreBtn || this.tagMoreBtn.hidden) return;
    if (this.tagSearch) this.tagSearch.value = "";
    this.renderTagPanel();
    this.tagPanel.hidden = false;
    this.placeTagPanel();
    this.tagMoreBtn.setAttribute("aria-expanded", "true");
    this.tagMoreBtn.classList.add("is-open");
    document.addEventListener("pointerdown", this.onDocPointerDown, true);
    document.addEventListener("scroll", this.onPanelViewportChange, { passive: true });
    if (this.tagSearch && window.innerWidth > 720) {
      // 面板已经整块落在视口内，不需要也不应该把页面滚过去：1440×900 打开
      // 面板时 `focus()` 曾把页面拽下 486 px（e43dc10 实测 scrollY 48 → 534）。
      this.tagSearch.focus({ preventScroll: true });
    } else this.tagPanel?.focus({ preventScroll: true });
  }

  private closeTagPanel(refocus: boolean): void {
    if (!this.tagPanel || this.tagPanel.hidden) return;
    this.tagPanel.hidden = true;
    if (this.tagMoreBtn) {
      this.tagMoreBtn.setAttribute("aria-expanded", "false");
      this.tagMoreBtn.classList.remove("is-open");
    }
    document.removeEventListener("pointerdown", this.onDocPointerDown, true);
    document.removeEventListener("scroll", this.onPanelViewportChange);
    if (this.placeFrame !== null) {
      window.cancelAnimationFrame(this.placeFrame);
      this.placeFrame = null;
    }
    if (refocus) this.tagMoreBtn?.focus();
  }

  private renderCards(): void {
    const host = this.elements.grid;
    host.innerHTML = "";
    this.cards.clear();
    const fragment = document.createDocumentFragment();
    this.cases.forEach((item) => {
      const card = document.createElement("article");
      card.className = "card";
      card.dataset.id = item.id;
      const open = t("card.openAria", { title: pick(item.title) });
      const geom = item.geoms[0] ?? item.family;
      card.innerHTML = [
        `<button class="card-cover" type="button" data-open="${escapeHtml(item.id)}" aria-label="${escapeHtml(open)}"></button>`,
        // SIL-1452：卡片右上角是 meta.toml 的稳定编号（补零 3 位），不是展示位次。
        `<div class="card-top"><div class="card-tags">${this.tagsMarkup(item)}</div><span class="card-idx">${String(item.no).padStart(3, "0")}</span></div>`,
        `<div class="card-chart">${this.thumbMarkup(item, "lazy")}</div>`,
        `<div class="card-body"><h3>${escapeHtml(pick(item.title))}</h3><p>${escapeHtml(pick(item.desc))}</p></div>`,
        `<div class="card-foot"><code>${escapeHtml(geom)}</code><div class="card-actions"><span class="go">${escapeHtml(t("card.viewCode"))}<svg class="od-icon go-arrow" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 4l-1.41 1.41L16.17 11H4v2h12.17l-5.58 5.59L12 20l8-8z"/></svg></span></div></div>`,
      ].join("");
      fragment.appendChild(card);
      this.cards.set(item.id, card);
    });
    host.appendChild(fragment);
    this.cards.forEach((_, id) => {
      /* 点击由 main 的全局委托处理，与原型一致。 */
      void id;
    });
  }

  /** 精选只在 curated 的 `featured` 池里轮换；池为空时回退到全部案例。 */
  private pickFeatured(except: string | null = null): string | null {
    const pool = this.featurePool.length
      ? this.featurePool
      : this.cases.map((item) => item.id);
    if (!pool.length) return null;
    if (pool.length === 1) return pool[0] ?? null;
    let id = pool[Math.floor(Math.random() * pool.length)] ?? pool[0]!;
    if (id === except) {
      id = pool[(pool.indexOf(id) + 1) % pool.length] ?? pool[0]!;
    }
    return id;
  }

  private shuffleFeature(): void {
    if (!this.data) return;
    this.featureId = this.pickFeatured(this.featureId);
    this.renderFeature(true);
  }

  private renderFeature(animate = false): void {
    if (!this.data) return;
    if (!this.featureId || !this.byId.has(this.featureId)) {
      this.featureId = this.pickFeatured();
    }
    const item = this.featureId ? this.byId.get(this.featureId) : undefined;
    if (!item) return;
    const feature = document.querySelector<HTMLElement>(".feature");
    if (!feature) return;
    const cover = feature.querySelector<HTMLElement>("[data-open]");
    if (cover) {
      cover.dataset.open = item.id;
      cover.setAttribute(
        "aria-label",
        t("card.openAria", { title: pick(item.title) }),
      );
    }
    const title = feature.querySelector<HTMLElement>('[data-feature-field="title"]');
    const desc = feature.querySelector<HTMLElement>('[data-feature-field="desc"]');
    const geom = feature.querySelector<HTMLElement>('[data-feature-field="geom"]');
    const micro = feature.querySelector<HTMLElement>('[data-feature-field="micro"]');
    if (title) title.textContent = pick(item.title);
    if (desc) desc.textContent = pick(item.desc);
    if (geom) geom.textContent = item.geoms[0] ?? item.family;
    if (micro) {
      const tags = item.tags?.length ? item.tags : [item.family];
      const labels = tags.slice(0, 2).map((key) => this.tagLabelFor(key));
      micro.textContent = labels.join(" / ") || item.family;
    }
    const chart = feature.querySelector<HTMLElement>("[data-feature-chart]");
    if (chart) chart.innerHTML = this.thumbMarkup(item, "eager");
    if (animate && !this.reduceMotion) {
      feature.classList.remove("is-swapping");
      void feature.offsetWidth;
      feature.classList.add("is-swapping");
    }
  }

  /** 缩略图：`width`/`height` 用 case 自己的 px 尺寸，与现场渲染的 `<svg>` 同口径。 */
  private thumbMarkup(item: GalleryCase, loading: "eager" | "lazy"): string {
    const [width, height] = item.size;
    return `<img class="chart-img" src="${escapeHtml(item.thumb)}" alt="" loading="${loading}" decoding="async" width="${width}" height="${height}">`;
  }

  private haystack(item: GalleryCase): string {
    const tags = item.tags?.length ? item.tags : [item.family];
    const parts: string[] = [
      item.id,
      // SIL-1452：稳定编号可搜索（`42` / `#042` 都能命中）。
      String(item.no),
      `#${String(item.no).padStart(3, "0")}`,
      item.family,
      ...tags,
      ...tags.map((key) => this.tagLabelFor(key)),
      item.title.zh,
      item.title.en,
      item.desc.zh,
      item.desc.en,
      item.insight.zh,
      item.insight.en,
      ...item.geoms,
    ];
    return parts.join(" ").toLowerCase();
  }

  private matches(item: GalleryCase): boolean {
    const tags = item.tags?.length ? item.tags : [item.family];
    if (this.tag !== ALL && !tags.includes(this.tag)) return false;
    const query = this.query.trim().toLowerCase();
    if (!query) return true;
    const hay = this.haystack(item);
    return query.split(/\s+/).every((word) => hay.includes(word));
  }

  private applyFilter(animate: boolean): void {
    const visible = this.visible();
    const shown = new Set(visible.map((item) => item.id));
    for (const [id, card] of this.cards) {
      const show = shown.has(id);
      card.hidden = !show;
      card.classList.remove("enter");
      if (show && animate && !this.reduceMotion) {
        void card.offsetWidth;
        card.classList.add("enter");
      }
    }
    const filtered = this.tag !== ALL || this.query.trim() !== "";
    this.elements.count.textContent = filtered
      ? t("count.filtered", { shown: visible.length, total: this.cases.length })
      : t("count.total", { n: visible.length });
    this.elements.empty.hidden = visible.length > 0;

    if (!filtered) {
      this.elements.chips
        .querySelector<HTMLElement>(`.chip[data-cat="${ALL}"]`)
        ?.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    this.syncRailFade();
  }
}

/** 供详情/深链使用：语言无关的标题读取。 */
export function caseTitle(item: GalleryCase): string {
  return pick(item.title as Localized);
}
