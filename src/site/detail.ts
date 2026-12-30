/** 详情弹窗：左图右码、上一个/下一个、复制、编辑与保存（localStorage）。
 *
 * stage 2 起图表是现场渲染：`#d-chart` 先放缩略图，再 fetch `data/ir/<case>.cbor`
 * 交给 `src/site/render` 渲染成 DOM SVG 并替换。缩略图只是加载占位，不是最终图
 * （技术方案 §8 的缩略图口径）；渲染失败时回退缩略图并给出原因。
 */

import { EditorPanel } from "./editor/panel";
import type { RunSuccess } from "./editor/runtime";
import { highlight } from "./highlight";
import { pick, t } from "./i18n";
import { renderScene } from "./render";
import type { GalleryCase } from "./types";

const EDITS_KEY = "gg4py.gallery.edits.v1";
const SVG_NS = "http://www.w3.org/2000/svg";
const XLINK_NS = "http://www.w3.org/1999/xlink";

export interface DetailOptions {
  visible: () => GalleryCase[];
  get: (id: string) => GalleryCase | undefined;
  tagLabel: (tag: string) => string;
  onNavigate: (id: string | null) => void;
}

type StatusKind = "" | "ok" | "error";

export class Detail {
  private readonly dialog = document.getElementById("detail") as HTMLDialogElement;
  /** SIL-1452 稳定编号（`#NNN`，补零 3 位），与族标签同一行显示。 */
  private readonly dNo = document.getElementById("d-no") as HTMLElement;
  private readonly dCat = document.getElementById("d-cat") as HTMLElement;
  private readonly dTags = document.getElementById("d-tags") as HTMLElement;
  private readonly dTitle = document.getElementById("d-title") as HTMLElement;
  private readonly dDesc = document.getElementById("d-desc") as HTMLElement;
  private readonly dSourceWrap = document.getElementById("d-source-wrap") as HTMLElement;
  private readonly dSource = document.getElementById("d-source") as HTMLAnchorElement;
  private readonly dSourceText = document.getElementById("d-source-text") as HTMLElement;
  private readonly dChart = document.getElementById("d-chart") as HTMLElement;
  private readonly dChartNote = document.getElementById("d-chart-note") as HTMLElement;
  private readonly dExportSvg = document.getElementById("d-export-svg") as HTMLButtonElement;
  private readonly dExportPng = document.getElementById("d-export-png") as HTMLButtonElement;
  private readonly dLegend = document.getElementById("d-legend") as HTMLElement;
  private readonly dInsight = document.getElementById("d-insight") as HTMLElement;
  private readonly dData = document.getElementById("d-data") as HTMLElement;
  private readonly dGeoms = document.getElementById("d-geoms") as HTMLElement;
  private readonly dCode = document.getElementById("d-code") as HTMLElement;
  private readonly dCopy = document.getElementById("d-copy") as HTMLButtonElement;
  private readonly dIndex = document.getElementById("d-index") as HTMLElement;
  private readonly dPrev = document.getElementById("d-prev") as HTMLButtonElement;
  private readonly dNext = document.getElementById("d-next") as HTMLButtonElement;
  private readonly dClose = document.getElementById("d-close") as HTMLButtonElement;
  private readonly dExpand = document.getElementById("d-expand") as HTMLButtonElement;
  private readonly dEdit = document.getElementById("d-edit") as HTMLButtonElement;
  private readonly dCodeView = document.getElementById("d-code-view") as HTMLElement;
  private readonly dCodeEditor = document.getElementById("d-code-editor") as HTMLElement;
  private readonly dHighlight = document.getElementById("d-highlight") as HTMLElement;
  private readonly dHighlightPre = this.dHighlight.parentElement as HTMLElement;
  private readonly dInput = document.getElementById("d-code-input") as HTMLTextAreaElement;
  private readonly dStatus = document.getElementById("d-code-status") as HTMLElement;
  private readonly dHint = document.getElementById("d-code-hint") as HTMLElement;
  private readonly dBadge = document.getElementById("d-code-badge") as HTMLElement;
  private readonly dCancel = document.getElementById("d-cancel") as HTMLButtonElement;
  private readonly dSave = document.getElementById("d-save") as HTMLButtonElement;
  private readonly dReset = document.getElementById("d-reset") as HTMLButtonElement;
  private readonly dRun = document.getElementById("d-run") as HTMLButtonElement;
  private readonly panel: EditorPanel;

  private edits: Record<string, string> = this.loadEdits();
  private currentId: string | null = null;
  private trigger: HTMLElement | null = null;
  private editingId: string | null = null;
  private expanded = false;
  /** IR 字节缓存：在「上一个 / 下一个」之间来回切时不重复下载。 */
  private readonly irCache = new Map<string, Promise<Uint8Array>>();
  /** 编辑器源码按 case 缓存：详情打开时才 fetch，不进首屏 gallery.json。 */
  private readonly codeCache = new Map<string, Promise<string>>();
  private readonly loadedCode = new Map<string, string>();
  /** 同一时刻只让最后一次渲染写 DOM；切 case 时旧请求作废。 */
  private chartToken = 0;
  private chartSvg: SVGSVGElement | null = null;

  constructor(private readonly options: DetailOptions) {
    this.panel = new EditorPanel({
      currentId: () => this.currentId,
      getCode: () =>
        this.editingId !== null
          ? this.panel.value()
          : this.currentId
            ? this.codeFor(this.options.get(this.currentId) as GalleryCase)
            : "",
      onRunSuccess: (result) => this.showRunChart(result),
      onEditChange: (text) => {
        this.dInput.value = text;
        this.setStatus("code.status.unsaved");
      },
    });
    this.bind();
  }

  get isOpen(): boolean {
    return this.dialog.open;
  }

  get current(): string | null {
    return this.currentId;
  }

  open(id: string, trigger: HTMLElement | null = null): void {
    const item = this.options.get(id);
    if (!item) return;
    this.currentId = id;
    this.trigger = trigger;
    this.fill(item);
    void this.ensureCode(item);
    if (!this.dialog.open) {
      this.dialog.showModal();
      document.body.classList.add("no-scroll");
    }
    this.resetScroll();
    this.dClose.focus();
    this.syncExpandButton();
    this.options.onNavigate(id);
  }

  close(): void {
    if (this.dialog.open) this.dialog.close();
  }

  private syncExpandButton(): void {
    const label = t(this.expanded ? "detail.collapse" : "detail.expand");
    this.dExpand.classList.toggle("is-expanded", this.expanded);
    this.dExpand.setAttribute("aria-pressed", this.expanded ? "true" : "false");
    this.dExpand.setAttribute("aria-label", label);
    this.dExpand.setAttribute("title", label);
  }

  /** 优先用原生全屏；不可用时退回 `.is-expanded` 铺满窗口。 */
  private setExpanded(next: boolean): void {
    if (next === this.expanded) {
      this.syncExpandButton();
      return;
    }
    this.expanded = next;
    this.dialog.classList.toggle("is-expanded", next);
    if (next) {
      if (document.fullscreenEnabled && typeof this.dialog.requestFullscreen === "function") {
        this.dialog.requestFullscreen().catch(() => {
          /* 全屏被拒绝时保留 `.is-expanded` 回退布局。 */
        });
      }
    } else if (document.fullscreenElement === this.dialog) {
      document.exitFullscreen().catch(() => {});
    }
    this.syncExpandButton();
  }

  /** 语言切换后重绘当前详情（不动编辑状态）。 */
  relocalize(): void {
    if (!this.dialog.open || !this.currentId) return;
    const item = this.options.get(this.currentId);
    if (!item) return;
    this.syncExpandButton();
    if (this.editingId) {
      this.renderIntro(item);
      this.dHint.textContent = t("code.hint");
      this.updateBadge(item);
      return;
    }
    this.fill(item, false);
  }

  private resetScroll(): void {
    const grid = this.dialog.querySelector<HTMLElement>(".detail-grid");
    const left = this.dialog.querySelector<HTMLElement>(".detail-left");
    const pre = this.dialog.querySelector<HTMLElement>(".detail-pre");
    if (grid) grid.scrollTop = 0;
    if (left) left.scrollTop = 0;
    if (pre) {
      pre.scrollTop = 0;
      pre.scrollLeft = 0;
    }
  }

  /** 左栏简介：标签 pill → 名称 → 描述 → 解读卡 → 参考来源。 */
  private renderIntro(item: GalleryCase): void {
    const tags = item.tags?.length ? item.tags : [item.family];
    this.dNo.textContent = `#${String(item.no).padStart(3, "0")}`;
    this.dCat.textContent = `${this.options.tagLabel(tags[0] ?? item.family)} · ${item.geoms[0] ?? item.family}`;

    this.dTags.innerHTML = "";
    tags.forEach((key, index) => {
      const span = document.createElement("span");
      span.className = `tag-pill${index === 0 ? " is-primary" : ""}`;
      span.textContent = this.options.tagLabel(key);
      this.dTags.appendChild(span);
    });

    this.dTitle.textContent = pick(item.title);
    this.dDesc.textContent = pick(item.desc);

    const insight = pick(item.insight);
    this.dInsight.textContent = insight;
    this.dInsight.hidden = !insight;

    const source = item.source;
    if (source && source.label) {
      this.dSourceWrap.hidden = false;
      this.dSourceText.textContent = source.label;
      if (source.url) {
        this.dSource.href = source.url;
        this.dSource.setAttribute("target", "_blank");
        this.dSource.classList.remove("is-text");
        this.dSource.setAttribute(
          "aria-label",
          t("detail.sourceAria", { name: source.label }),
        );
        this.dSource.removeAttribute("aria-disabled");
      } else {
        this.dSource.removeAttribute("href");
        this.dSource.removeAttribute("target");
        this.dSource.classList.add("is-text");
        this.dSource.setAttribute("aria-disabled", "true");
        this.dSource.removeAttribute("aria-label");
      }
    } else {
      this.dSourceWrap.hidden = true;
      this.dSource.removeAttribute("href");
      this.dSource.removeAttribute("target");
      this.dSource.classList.remove("is-text");
      this.dSource.removeAttribute("aria-disabled");
      this.dSourceText.textContent = "";
    }

    this.dData.textContent = t("detail.builtin");
  }

  private fill(item: GalleryCase, rerender = true): void {
    this.renderIntro(item);

    this.dGeoms.innerHTML = "";
    const geoms = item.geoms.length ? item.geoms : [t("detail.noGeom")];
    for (const geom of geoms) {
      const code = document.createElement("code");
      code.textContent = geom;
      this.dGeoms.appendChild(code);
    }

    this.dLegend.hidden = true;
    this.dLegend.innerHTML = "";

    if (rerender || this.chartSvg === null) {
      // 缩略图只做加载占位；现场渲染完成后整块替换（技术方案 §8）。
      this.showThumb(item);
      this.dChart.dataset.render = "loading";
      this.setChartNote("");
      void this.renderChart(item);
    } else {
      // 切语言只换文案：同一张图不重建，避免闪烁与重复布局。
      this.chartSvg.setAttribute("aria-label", pick(item.title));
    }

    this.showCodeView(item);

    const list = this.options.visible();
    let index = list.findIndex((entry) => entry.id === item.id);
    if (index === -1) {
      index = this.options.visible().findIndex((entry) => entry.id === item.id);
    }
    this.dIndex.textContent = `${index + 1} / ${list.length || this.options.visible().length}`;
    this.dPrev.disabled = list.length < 2;
    this.dNext.disabled = list.length < 2;
  }

  private codeFor(item: GalleryCase): string {
    return this.edits[item.id] ?? this.loadedCode.get(item.id) ?? "";
  }

  /** 下载编辑器源码（按 case 缓存）；失败不缓存，重开可重试。 */
  private loadCode(item: GalleryCase): Promise<string> {
    const cached = this.codeCache.get(item.id);
    if (cached) return cached;
    const request = fetch(item.codePath, { credentials: "same-origin" })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.text();
      })
      .then((text) => {
        this.loadedCode.set(item.id, text);
        return text;
      })
      .catch((error: unknown) => {
        this.codeCache.delete(item.id);
        throw error;
      });
    this.codeCache.set(item.id, request);
    return request;
  }

  private async ensureCode(item: GalleryCase): Promise<void> {
    try {
      await this.loadCode(item);
    } catch (error) {
      if (this.currentId === item.id && !this.editingId) {
        const detail = error instanceof Error ? error.message : String(error);
        this.dCode.textContent = `${t("detail.codeError")} ${detail}`;
      }
      return;
    }
    if (this.currentId === item.id && !this.editingId) this.showCodeView(item);
  }

  /* --- 现场渲染（stage 2） ------------------------------------------------ */

  private showThumb(item: GalleryCase): void {
    const [width, height] = item.size;
    this.dChart.innerHTML = `<img class="chart-img" src="${item.thumb}" alt="" decoding="async" width="${width}" height="${height}">`;
    this.setExportReady(false);
  }

  private setExportReady(ready: boolean): void {
    this.dExportSvg.disabled = !ready;
    this.dExportPng.disabled = !ready;
  }

  private setChartNote(message: string, kind: "error" | "" = ""): void {
    this.dChartNote.textContent = message;
    this.dChartNote.hidden = message === "";
    this.dChartNote.dataset.state = kind;
  }

  /** 下载 IR（按 case 缓存）；失败时不缓存，下次重开可重试。 */
  private loadIr(item: GalleryCase): Promise<Uint8Array> {
    const cached = this.irCache.get(item.id);
    if (cached) return cached;
    const request = fetch(item.ir, { credentials: "same-origin" })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.arrayBuffer();
      })
      .then((buffer) => new Uint8Array(buffer))
      .catch((error: unknown) => {
        this.irCache.delete(item.id);
        throw error;
      });
    this.irCache.set(item.id, request);
    return request;
  }

  private async renderChart(item: GalleryCase): Promise<void> {
    const token = ++this.chartToken;
    this.chartSvg = null;
    try {
      const bytes = await this.loadIr(item);
      if (token !== this.chartToken || this.currentId !== item.id) return;
      const rendered = renderScene(this.dChart, bytes, {
        scale: plotScale(),
        label: pick(item.title),
        onError: (error) => this.chartFailed(item, error, token),
      });
      if (!rendered || token !== this.chartToken) return;
      this.chartSvg = rendered.svg;
      this.setExportReady(true);
      this.dChart.dataset.render = "ok";
      this.dChart.dataset.size = `${rendered.width}x${rendered.height}`;
    } catch (error) {
      this.chartFailed(item, error, token);
    }
  }

  /** 渲染失败：保留缩略图占位并说明原因（技术方案 §8 / §13 stage 2）。 */
  private chartFailed(item: GalleryCase, error: unknown, token: number): void {
    if (token !== this.chartToken) return;
    console.warn(`IR 渲染失败（${item.id}）`, error);
    const detail = error instanceof Error ? error.message : String(error);
    if (this.chartSvg === null) {
      this.showThumb(item);
      this.setExportReady(false);
    }
    this.dChart.dataset.render = "error";
    this.setChartNote(`${t("detail.chartError")} ${detail}`, "error");
  }

  private loadEdits(): Record<string, string> {
    try {
      const raw = window.localStorage.getItem(EDITS_KEY);
      return raw ? (JSON.parse(raw) as Record<string, string>) : {};
    } catch {
      return {};
    }
  }

  private persistEdits(): void {
    try {
      window.localStorage.setItem(EDITS_KEY, JSON.stringify(this.edits));
    } catch {
      /* 配额满或被禁用时保存只生效到本次会话。 */
    }
  }

  private setStatus(key: string | null, kind: StatusKind = ""): void {
    if (!key) {
      this.dStatus.hidden = true;
      this.dStatus.textContent = "";
      this.dStatus.className = "code-status";
      return;
    }
    this.dStatus.hidden = false;
    this.dStatus.textContent = t(key);
    this.dStatus.className =
      "code-status" + (kind === "ok" ? " is-ok" : kind === "error" ? " is-error" : "");
  }

  private updateBadge(item: GalleryCase): void {
    this.dBadge.hidden = !this.edits[item.id];
  }

  private showCodeView(item: GalleryCase): void {
    this.editingId = null;
    this.panel.leave();
    this.dCodeView.hidden = false;
    this.dCodeEditor.hidden = true;
    this.dEdit.hidden = false;
    this.dCopy.hidden = false;
    this.dCancel.hidden = true;
    this.dSave.hidden = true;
    this.dReset.hidden = true;
    this.dRun.hidden = true;
    this.dHint.textContent = t("code.hintView");
    const ready = this.loadedCode.has(item.id);
    this.dCode.innerHTML = ready ? highlight(this.codeFor(item)) : "";
    // 源码是打开详情时按需 fetch 的；加载完成前不能复制或进入编辑。
    this.dEdit.disabled = !ready;
    this.dCopy.disabled = !ready;
    const pre = this.dCode.parentElement;
    if (pre) {
      pre.scrollTop = 0;
      pre.scrollLeft = 0;
    }
    this.dCopy.textContent = t("detail.copy");
    this.dCopy.classList.remove("is-done");
    this.updateBadge(item);
    this.setStatus(null);
  }

  private async enterEdit(): Promise<void> {
    const item = this.currentId ? this.options.get(this.currentId) : undefined;
    if (!item) return;
    try {
      await this.loadCode(item);
    } catch {
      return;
    }
    if (this.currentId !== item.id) return;
    this.editingId = item.id;
    // 先喂给 textarea（CodeMirror 加载失败时的回退），再异步挂载 CodeMirror。
    this.dInput.value = this.codeFor(item);
    this.refreshHighlight();
    this.dCodeView.hidden = true;
    this.dCodeEditor.hidden = false;
    this.dEdit.hidden = true;
    this.dCopy.hidden = true;
    this.dCancel.hidden = false;
    this.dSave.hidden = false;
    this.dReset.hidden = false;
    this.dRun.hidden = false;
    this.dHint.textContent = t("code.hint");
    this.setStatus("code.status.editing");
    this.panel.reset();
    void this.panel.enter(this.codeFor(item));
  }

  private cancelEdit(): void {
    const item = this.currentId ? this.options.get(this.currentId) : undefined;
    if (item) this.showCodeView(item);
  }

  private syncScroll(): void {
    this.dHighlightPre.scrollTop = this.dInput.scrollTop;
    this.dHighlightPre.scrollLeft = this.dInput.scrollLeft;
  }

  private refreshHighlight(): void {
    this.dHighlight.innerHTML = highlight(this.dInput.value + "\n");
    this.syncScroll();
  }

  private save(): void {
    const item = this.currentId ? this.options.get(this.currentId) : undefined;
    if (!item) return;
    const code = this.panel.value();
    const check = checkStructure(code);
    if (!check.ok) {
      this.setStatus(check.key ?? "code.err.invalid", "error");
      snackbar(t("code.snack.blocked"));
      return;
    }
    this.setStatus("code.status.checking");
    if (code === (this.loadedCode.get(item.id) ?? "")) delete this.edits[item.id];
    else this.edits[item.id] = code;
    this.persistEdits();
    this.showCodeView(item);
    this.setStatus("code.status.saved", "ok");
    snackbar(t("code.snack.saved"));
  }

  /** 运行成功的 IR：与详情页首次渲染共用同一条 `renderScene` 路径。 */
  private showRunChart(result: RunSuccess): void {
    const item = this.currentId ? this.options.get(this.currentId) : undefined;
    if (!item) return;
    // 作废正在进行的 fetch 渲染，避免它稍后覆盖运行结果。
    this.chartToken += 1;
    const rendered = renderScene(this.dChart, result.ir, {
      scale: plotScale(),
      label: pick(item.title),
    });
    if (!rendered) {
      this.chartFailed(item, new Error(t("detail.chartError")), this.chartToken);
      return;
    }
    this.chartSvg = rendered.svg;
    this.setExportReady(true);
    this.dChart.dataset.render = "ok";
    this.dChart.dataset.run = "ok";
    this.dChart.dataset.size = `${rendered.width}x${rendered.height}`;
    this.setChartNote("");
  }

  /* --- 导出（PNG / SVG） -------------------------------------------------- */

  /**
   * 导出当前图表：直接把 `renderScene` 产出的 DOM SVG 序列化，不再走一遍取数；
   * PNG 用浏览器原生 canvas 位图化，不引入后端或运行时依赖。
   */
  private async exportChart(format: "svg" | "png"): Promise<void> {
    const svg = this.chartSvg;
    if (!svg) {
      snackbar(t("detail.exportFail"));
      return;
    }
    const id = this.currentId ?? "chart";
    try {
      const { markup, width, height } = serializeSvg(svg);
      const blob =
        format === "svg"
          ? new Blob([markup], { type: "image/svg+xml;charset=utf-8" })
          : await rasterizeSvg(markup, width, height);
      const name = `${id}.${format}`;
      downloadBlob(blob, name);
      snackbar(t("detail.exportDone", { name }));
    } catch (error) {
      console.warn(`导出 ${format} 失败`, error);
      snackbar(t("detail.exportFail"));
    }
  }

  /** 「恢复默认」：清掉该 case 的本地修改，编辑器回到内核产线的原始代码。 */
  private resetEdit(): void {
    const item = this.currentId ? this.options.get(this.currentId) : undefined;
    if (!item) return;
    const original = this.loadedCode.get(item.id) ?? "";
    delete this.edits[item.id];
    this.persistEdits();
    this.panel.setValue(original);
    this.panel.reset();
    this.dInput.value = original;
    this.dCode.innerHTML = highlight(original);
    this.refreshHighlight();
    this.updateBadge(item);
    this.setStatus("code.status.reset", "ok");
    snackbar(t("code.status.reset"));
  }

  private navigate(step: number): void {
    if (!this.dialog.open || !this.currentId) return;
    const list = this.options.visible();
    if (!list.length) return;
    const index = list.findIndex((entry) => entry.id === this.currentId);
    if (index === -1) return;
    const next = list[(index + step + list.length) % list.length];
    if (!next) return;
    this.currentId = next.id;
    this.fill(next);
    void this.ensureCode(next);
    this.resetScroll();
    this.options.onNavigate(next.id);
  }

  private async copyCode(): Promise<void> {
    const item = this.currentId ? this.options.get(this.currentId) : undefined;
    if (!item) return;
    await this.loadCode(item).catch(() => null);
    if (!this.loadedCode.has(item.id)) return;
    const ok = await copyText(this.codeFor(item));
    if (ok) {
      this.dCopy.textContent = t("copy.done");
      this.dCopy.classList.add("is-done");
      window.setTimeout(() => {
        this.dCopy.textContent = t("detail.copy");
        this.dCopy.classList.remove("is-done");
      }, 1700);
      snackbar(t("copy.codeDone"));
    } else {
      snackbar(t("copy.failMsg"));
    }
  }

  private bind(): void {
    this.dPrev.addEventListener("click", () => this.navigate(-1));
    this.dNext.addEventListener("click", () => this.navigate(1));
    this.dClose.addEventListener("click", () => this.dialog.close());
    this.dExpand.addEventListener("click", () => this.setExpanded(!this.expanded));
    document.addEventListener("fullscreenchange", () => {
      if (!this.expanded) return;
      if (document.fullscreenElement === this.dialog) return;
      this.expanded = false;
      this.dialog.classList.remove("is-expanded");
      this.syncExpandButton();
    });
    this.dialog.addEventListener("click", (event) => {
      if (event.target === this.dialog) this.dialog.close();
    });
    this.dialog.addEventListener("close", () => {
      document.body.classList.remove("no-scroll");
      this.currentId = null;
      this.editingId = null;
      this.chartToken += 1;
      this.chartSvg = null;
      this.setExpanded(false);
      this.setExportReady(false);
      this.options.onNavigate(null);
      const trigger = this.trigger;
      if (trigger && document.contains(trigger) && !trigger.closest("[hidden]")) {
        trigger.focus();
      } else {
        this.dialog
          .querySelector<HTMLElement>(".card:not([hidden]) .card-cover")
          ?.focus();
      }
    });
    document.addEventListener("keydown", (event) => {
      if (!this.dialog.open || event.metaKey || event.ctrlKey || event.altKey) return;
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      const target = event.target as HTMLElement | null;
      const tag = (target?.tagName ?? "").toLowerCase();
      if (tag === "input" || tag === "textarea") return;
      if (target?.closest(".detail-right")) return;
      event.preventDefault();
      this.navigate(event.key === "ArrowRight" ? 1 : -1);
    });

    this.dEdit.addEventListener("click", () => void this.enterEdit());
    this.dCancel.addEventListener("click", () => this.cancelEdit());
    this.dSave.addEventListener("click", () => this.save());
    this.dReset.addEventListener("click", () => this.resetEdit());
    this.dCopy.addEventListener("click", () => void this.copyCode());
    this.dExportSvg.addEventListener("click", () => void this.exportChart("svg"));
    this.dExportPng.addEventListener("click", () => void this.exportChart("png"));
    this.dInput.addEventListener("input", () => {
      this.refreshHighlight();
      this.setStatus("code.status.unsaved");
    });
    this.dInput.addEventListener("scroll", () => this.syncScroll());
    this.dInput.addEventListener("keydown", (event) => {
      if (event.key !== "Tab" || event.metaKey || event.ctrlKey || event.altKey) return;
      event.preventDefault();
      const start = this.dInput.selectionStart;
      const end = this.dInput.selectionEnd;
      const value = this.dInput.value;
      this.dInput.value = `${value.slice(0, start)}  ${value.slice(end)}`;
      this.dInput.selectionStart = this.dInput.selectionEnd = start + 2;
      this.refreshHighlight();
      this.setStatus("code.status.unsaved");
    });
  }
}

/** 把页面里已经画好的 DOM SVG 变成可独立打开的文本：补命名空间与白底，
 * 宽高沿用 `<svg>` 的内在尺寸（1 pt = 1 px），保证下载文件与画布一致。 */
function serializeSvg(svg: SVGSVGElement): {
  markup: string;
  width: number;
  height: number;
} {
  const clone = svg.cloneNode(true) as SVGSVGElement;
  clone.setAttribute("xmlns", SVG_NS);
  clone.setAttribute("xmlns:xlink", XLINK_NS);
  const width = svg.width.baseVal.value || Number.parseFloat(svg.getAttribute("width") ?? "");
  const height = svg.height.baseVal.value || Number.parseFloat(svg.getAttribute("height") ?? "");
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) {
    throw new Error("图表尺寸无效");
  }
  clone.setAttribute("width", String(width));
  clone.setAttribute("height", String(height));

  // 页面里的 SVG 依赖页面底色；独立文件补一层白底，避免透明背景观感不一致。
  const background = document.createElementNS(SVG_NS, "rect");
  background.setAttribute("x", "0");
  background.setAttribute("y", "0");
  background.setAttribute("width", String(width));
  background.setAttribute("height", String(height));
  background.setAttribute("fill", "#ffffff");
  const defs = clone.querySelector("defs");
  if (defs) defs.after(background);
  else clone.prepend(background);

  return { markup: new XMLSerializer().serializeToString(clone), width, height };
}

/** 用浏览器原生 canvas 把同一份 SVG 位图化成 PNG（不新增依赖）。 */
function rasterizeSvg(markup: string, width: number, height: number): Promise<Blob> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(new Blob([markup], { type: "image/svg+xml;charset=utf-8" }));
    const image = new Image();
    image.decoding = "async";
    const cleanup = () => URL.revokeObjectURL(url);
    image.onload = () => {
      try {
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(width));
        canvas.height = Math.max(1, Math.round(height));
        const context = canvas.getContext("2d");
        if (!context) throw new Error("canvas 2d 不可用");
        context.fillStyle = "#ffffff";
        context.fillRect(0, 0, canvas.width, canvas.height);
        context.drawImage(image, 0, 0, canvas.width, canvas.height);
        canvas.toBlob(
          (blob) => {
            cleanup();
            if (blob) resolve(blob);
            else reject(new Error("canvas.toBlob 返回空"));
          },
          "image/png",
        );
      } catch (error) {
        cleanup();
        reject(error instanceof Error ? error : new Error(String(error)));
      }
    };
    image.onerror = () => {
      cleanup();
      reject(new Error("SVG 位图化失败"));
    };
    image.src = url;
  });
}

function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.rel = "noopener";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  // 立即 revoke 会让部分浏览器（含 Chromium 的下载路径）拿不到内容，下一帧再回收。
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** 结构检查：括号配平、字符串闭合、存在绘图调用。忽略注释与字符串内容。 */
export function checkStructure(code: string): {
  ok: boolean;
  key?: string;
  token?: string;
} {
  if (!code.trim()) return { ok: false, key: "code.err.empty" };
  const stack: string[] = [];
  let quote: string | null = null;
  let triple = false;
  let i = 0;
  while (i < code.length) {
    const ch = code[i];
    if (quote) {
      if (ch === "\\") {
        i += 2;
        continue;
      }
      if (triple) {
        if (ch === quote && code.slice(i, i + 3) === quote.repeat(3)) {
          quote = null;
          triple = false;
          i += 3;
          continue;
        }
      } else if (ch === quote) {
        quote = null;
        i += 1;
        continue;
      }
      i += 1;
      continue;
    }
    if (ch === "#") {
      while (i < code.length && code[i] !== "\n") i += 1;
      continue;
    }
    if (ch === "'" || ch === '"') {
      if (code.slice(i, i + 3) === ch.repeat(3)) {
        quote = ch;
        triple = true;
        i += 3;
        continue;
      }
      quote = ch;
      triple = false;
      i += 1;
      continue;
    }
    if (ch === "(" || ch === "[" || ch === "{") {
      stack.push(ch);
      i += 1;
      continue;
    }
    if (ch === ")" || ch === "]" || ch === "}") {
      const pair = ch === ")" ? "(" : ch === "]" ? "[" : "{";
      if (stack.pop() !== pair) return { ok: false, key: "code.err.brackets", token: ch };
      i += 1;
      continue;
    }
    i += 1;
  }
  if (quote) return { ok: false, key: "code.err.string" };
  if (stack.length) {
    return { ok: false, key: "code.err.brackets", token: stack[stack.length - 1] };
  }
  // 图库 case 有三种形态：语法层 ggplot(...)、spec dict（"layers"）、裸 grob/gtable。
  // 三者共同的锚点是 `build()`；新写的代码只要命中任一形态即可。
  if (
    !/(?:gg\.)?ggplot\s*\(|["']layers["']\s*:|["'](?:grob|gtable)["']\s*:|def\s+build\s*\(/.test(
      code,
    )
  ) {
    return { ok: false, key: "code.err.noPlot" };
  }
  return { ok: true };
}

/** 全站 pt → px 倍数。token 定义在 `site.css`，图库、详情、编辑器共用一份。 */
function plotScale(): number {
  const raw = getComputedStyle(document.documentElement).getPropertyValue("--plot-scale");
  const value = Number.parseFloat(raw);
  return Number.isFinite(value) && value > 0 ? value : 1;
}

export async function copyText(text: string): Promise<boolean> {
  if (navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      return legacyCopy(text);
    }
  }
  return legacyCopy(text);
}

function legacyCopy(text: string): boolean {
  try {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.top = "-1000px";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(area);
    return ok;
  } catch {
    return false;
  }
}

let snackbarTimer: number | null = null;

export function snackbar(message: string): void {
  const node = document.getElementById("snackbar");
  if (!node) return;
  node.textContent = message;
  node.classList.add("is-visible");
  if (snackbarTimer) window.clearTimeout(snackbarTimer);
  snackbarTimer = window.setTimeout(() => node.classList.remove("is-visible"), 2400);
}
