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
  private cards = new Map<string, HTMLElement>();
  private tag = ALL;
  private query = "";
  private readonly reduceMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)",
  ).matches;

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
      window.addEventListener("resize", update);
      this.syncRailFade = update;
    }
  }

  private syncRailFade: () => void = () => {};

  get all(): GalleryCase[] {
    return this.cases;
  }

  get(id: string): GalleryCase | undefined {
    return this.byId.get(id);
  }

  setData(data: GalleryData): void {
    this.data = data;
    this.cases = data.cases;
    this.byId = new Map(data.cases.map((item) => [item.id, item]));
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
    this.syncChips();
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

  private renderChips(): void {
    if (!this.data) return;
    const host = this.elements.chips;
    host.innerHTML = "";
    const chips: { key: string; label: string; count: number }[] = [
      { key: ALL, label: t("chips.all"), count: this.cases.length },
      ...this.tagEntries().map((tag) => ({
        key: tag.key,
        label: locale() === "en" ? tag.en : tag.zh,
        count: tag.count,
      })),
    ];
    for (const chip of chips) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "chip";
      button.dataset.cat = chip.key;
      button.innerHTML = `<span>${escapeHtml(chip.label)}</span><span class="chip-n">${chip.count}</span>`;
      button.addEventListener("click", () => {
        this.tag = chip.key;
        this.syncChips();
        this.applyFilter(true);
      });
      host.appendChild(button);
    }
    this.syncChips();
    this.syncRailFade();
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

  private renderCards(): void {
    const host = this.elements.grid;
    host.innerHTML = "";
    this.cards.clear();
    const fragment = document.createDocumentFragment();
    this.cases.forEach((item, index) => {
      const card = document.createElement("article");
      card.className = "card";
      card.dataset.id = item.id;
      const open = t("card.openAria", { title: pick(item.title) });
      const geom = item.geoms[0] ?? item.family;
      card.innerHTML = [
        `<button class="card-cover" type="button" data-open="${escapeHtml(item.id)}" aria-label="${escapeHtml(open)}"></button>`,
        `<div class="card-top"><div class="card-tags">${this.tagsMarkup(item)}</div><span class="card-idx">${String(index + 1).padStart(3, "0")}</span></div>`,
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

  private renderFeature(): void {
    if (!this.data) return;
    const id = this.data.featured[0];
    const item = id ? this.byId.get(id) : undefined;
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
    if (title) title.textContent = pick(item.title);
    if (desc) desc.textContent = pick(item.desc);
    if (geom) geom.textContent = item.geoms[0] ?? item.family;
    const chart = feature.querySelector<HTMLElement>("[data-feature-chart]");
    if (chart) chart.innerHTML = this.thumbMarkup(item, "eager");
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
