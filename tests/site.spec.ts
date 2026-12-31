import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";

import { decodeNos } from "../src/site/nos";
import { decodeScene } from "../src/site/render/ir";
import type { IrNode } from "../src/site/render/ir";

/** 技术方案 §13 / DESIGN-HANDOFF 的 2025–2026 视口矩阵。 */
const VIEWPORTS = [
  { name: "mobile-compact-360", width: 360, height: 800 },
  { name: "mobile-standard-390", width: 390, height: 844 },
  { name: "mobile-large-430", width: 430, height: 932 },
  { name: "foldable-600", width: 600, height: 960 },
  { name: "tablet-portrait-820", width: 820, height: 1180 },
  { name: "tablet-landscape-1024", width: 1024, height: 768 },
  { name: "laptop-1366", width: 1366, height: 768 },
  { name: "desktop-1440", width: 1440, height: 900 },
  { name: "wide-1920", width: 1920, height: 1080 },
] as const;

/** 卡片 / 族 / 标签数随 `docs/cases/` 变化，一律从构建产物读，不写死（SIL-1172）。 */
const GALLERY_DATA = JSON.parse(
  readFileSync(new URL("../dist/data/gallery.json", import.meta.url), "utf8"),
) as { cases: unknown[]; families: unknown[]; tags: unknown[]; nos: number[] };
const TOTAL_CASES = GALLERY_DATA.cases.length;
const TOTAL_FAMILIES = GALLERY_DATA.families.length;
const TOTAL_TAGS = GALLERY_DATA.tags.length;

/** IR 里 `kind: "text"` 节点逐行的参考宽度（pt），顺序与渲染器写出的 `<text>` 一致。
 *
 * 这是 SIL-1178 允许边界的来源：「参考盒」= 锚点 + IR 的 `width` 缓冲，不掺任何
 * 本机实测值。锚点由 IR 的 `pos` 固定在页面坐标里、与字族无关，`text-anchor`
 * 决定它是左缘（`start`）、右缘（`end`）还是中心（`middle`）：
 *
 *     start  → [左缘, 左缘 + width]
 *     end    → [右缘 - width, 右缘]
 *     middle → [中心 - width/2, 中心 + width/2]
 *
 * 旋转文字（轴标题）的轴对齐外框按旋转角合成宽高，见用例里的推导。
 */
function referenceTextWidths(caseId: string): number[] {
  const bytes = readFileSync(new URL(`../dist/data/ir/${caseId}.cbor`, import.meta.url));
  const scene = decodeScene(new Uint8Array(bytes));
  const widths: number[] = [];
  const walk = (node: IrNode): void => {
    if (node.kind === "text") {
      const buffer = node.bufs.width;
      const rows = buffer?.rows ?? node.texts.length;
      for (let row = 0; row < rows; row += 1) {
        const width = buffer?.data[row];
        if (typeof width !== "number") {
          throw new Error(`${caseId}: IR 文本第 ${row} 行缺少 width`);
        }
        widths.push(width);
      }
      return;
    }
    for (const child of node.children) walk(child);
  };
  walk(scene.root);
  return widths;
}

async function openGallery(page: Page, query = ""): Promise<void> {
  await page.goto(`/${query}`, { waitUntil: "networkidle" });
  // 79 张卡片在数据加载后一次性建好；等第一张卡的封面可点即视为就绪。
  await expect(page.locator(".card").first()).toBeVisible();
}

/** 搜索框有 120ms debounce（与原型一致），等过滤结果落定再断言。 */
async function search(page: Page, value: string): Promise<void> {
  await page.locator("#q").fill(value);
  await page.waitForTimeout(260);
}

const CJK = /[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]/;

/** 79 张卡片的当前标题（语言切换后逐条比对用）。 */
async function cardTitles(page: Page): Promise<string[]> {
  return page
    .locator(".card .card-body h3")
    .evaluateAll((nodes) => nodes.map((node) => node.textContent?.trim() ?? ""));
}

async function horizontalOverflow(page: Page): Promise<number> {
  return page.evaluate(() => {
    const doc = document.documentElement;
    return Math.max(doc.scrollWidth, document.body.scrollWidth) - doc.clientWidth;
  });
}

test.describe("视口契约", () => {
  for (const viewport of VIEWPORTS) {
    test(`${viewport.name}: 无横向滚动`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await openGallery(page);
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);

      // 打开详情后仍然不横向溢出（弹窗宽度是 100vw - gutter 的口径）。
      await page.locator(".card-cover").first().click();
      await expect(page.locator("#detail")).toHaveAttribute("open", "");
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    });
  }
});

test.describe("英文文案", () => {
  for (const viewport of [
    { name: "360", width: 360, height: 800 },
    { name: "390", width: 390, height: 844 },
    { name: "1024", width: 1024, height: 768 },
  ] as const) {
    test(`${viewport.name}: ?lang=en 无横向滚动`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await page.goto("/?lang=en", { waitUntil: "networkidle" });
      await expect(page.locator(".card").first()).toBeVisible();
      await expect(page.locator("html")).toHaveAttribute("lang", "en");
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    });
  }
});

test.describe("图库", () => {
  test(`${TOTAL_CASES} 张卡片、多标签 + 全部`, async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);

    await expect(page.locator(".card")).toHaveCount(TOTAL_CASES);
    await expect(page.locator(".card:not([hidden])")).toHaveCount(TOTAL_CASES);
    await expect(page.locator(".chip").first()).toBeVisible();
    await expect(page.locator("#tag-more-btn")).toBeVisible();
    await page.locator("#tag-more-btn").click();
    await expect(page.locator(".tag-option")).toHaveCount(TOTAL_TAGS + 1);
    await page.keyboard.press("Escape");
    await expect(page.locator("#tag-panel")).toBeHidden();
    await expect(page.locator(".card .card-tags .tag-pill").first()).toBeVisible();
    await expect(page.locator("#count")).toContainText(String(TOTAL_CASES));
    await expect(page.locator('[data-stat="examples"]')).toHaveText(String(TOTAL_CASES));
    await expect(page.locator('[data-stat="families"]')).toHaveText(String(TOTAL_FAMILIES));

    // 缩略图是构建期产物，不是占位。
    const source = await page.locator(".card img").first().getAttribute("src");
    expect(source).toMatch(/^data\/thumb\/.+\.svg$/);
  });

  test("按标签筛选与清除", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);

    const chip = page.locator('.chip[data-cat="geom-point"]');
    const chipCount = Number(await chip.locator(".chip-n").textContent());
    expect(chipCount).toBeGreaterThan(0);

    await chip.scrollIntoViewIfNeeded();
    await chip.click();
    await expect(chip).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator(".card:not([hidden])")).toHaveCount(chipCount);
    await expect(page.locator("#count")).toContainText(`/ ${TOTAL_CASES}`);

    // 「清除筛选」只在空状态里出现；这里走 chips 的「全部」，与用户路径一致。
    const all = page.locator('.chip[data-cat="all"]');
    await all.scrollIntoViewIfNeeded();
    await all.click();
    await expect(page.locator(".card:not([hidden])")).toHaveCount(TOTAL_CASES);
    await expect(page.locator('.chip[data-cat="all"]')).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  test("标签更多面板：搜索并选择折叠的标签", async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 768 });
    await openGallery(page);

    const hiddenChip = page.locator('.chip[data-cat="geom-dotplot"]');
    await expect(hiddenChip).toHaveCount(0);

    await page.locator("#tag-more-btn").click();
    await expect(page.locator("#tag-panel")).toBeVisible();
    await page.locator("#tag-search").fill("dotplot");
    await expect(page.locator(".tag-option")).toHaveCount(1);
    await page.locator("#tag-search").fill("没有这个标签 zzz");
    await expect(page.locator(".tag-option")).toHaveCount(0);
    await expect(page.locator("#tag-panel-empty")).toBeVisible();
    await page.locator("#tag-search").fill("dotplot");
    await page.locator('.tag-option[data-cat="geom-dotplot"]').click();

    await expect(page.locator("#tag-panel")).toBeHidden();
    await expect(page.locator('.chip[data-cat="geom-dotplot"]')).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await expect(page.locator(".card:not([hidden])")).toHaveCount(1);
  });

  // 首屏筛选栏还没吸顶时，面板向下展开会跑出视口（SIL-1185 实测 1920×1080
  // 只有 124/420 px 可见、1680×1050 只有 94 px）。面板要么向下、要么翻到上方，
  // 但必须整块落在视口内；页内滚动后锚点位置变了，同样要重新贴合。
  // 三个视口都断言 `boundingBox()` 完全在 `viewportSize()` 内 —— `toBeVisible()`
  // 对「露出 124 px」也算通过，钉不住这条回归。
  for (const viewport of [
    { name: "wide-1920", width: 1920, height: 1080 },
    { name: "desktop-1680x1050", width: 1680, height: 1050 },
    { name: "desktop-1440x900", width: 1440, height: 900 },
    // SIL-1186 实测面板底 767.7/768（贴边 0.3 px）；这条视口钉住 8px 边缘留白。
    { name: "laptop-1366x768", width: 1366, height: 768 },
  ] as const) {
    test(`标签更多面板：${viewport.name} 首屏整块落在视口内、且不拽走页面`, async ({
      page,
    }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await openGallery(page);
      const vp = page.viewportSize();
      expect(vp).not.toBeNull();
      // 原型的 `scroll-behavior: smooth` 会让 scrollTo / scrollBy 动画几十毫秒，
      // 断言量到的会是途中位置：测试内关掉，滚动即时生效。
      await page.evaluate(async () => {
        await document.fonts.ready;
        document.documentElement.style.setProperty("scroll-behavior", "auto", "important");
        window.scrollTo(0, 0);
      });
      // 1440×900 首屏里筛选栏贴着视口下沿，按钮整颗在折线以下；像用户那样
      // 先把它滚进视口再点。
      await page.locator("#tag-more-btn").scrollIntoViewIfNeeded();
      const scrollBefore = await page.evaluate(() => window.scrollY);

      // 用页面内的 click()，免得 Playwright 的 scrollIntoView 干扰「打开面板
      // 自身是否改变滚动位置」这条断言。
      await page.evaluate(() => document.querySelector<HTMLElement>("#tag-more-btn")?.click());
      const panel = page.locator("#tag-panel");
      await expect(panel).toBeVisible();
      // 入场动画带 4px 位移，等它跑完再量。
      await page.waitForFunction(() => {
        const node = document.querySelector("#tag-panel");
        return !!node && node.getAnimations().every((a) => a.playState !== "running");
      });

      const first = await panel.boundingBox();
      expect(first).not.toBeNull();
      // 与锚点、与视口上/下边缘各留 --space-2 = 8px；向下展开时上面只受锚点
      // 约束，向上展开时 y 正好是 8。
      expect(first!.y).toBeGreaterThanOrEqual(8);
      expect(first!.y + first!.height).toBeLessThanOrEqual(vp!.height - 8);
      expect(first!.x).toBeGreaterThanOrEqual(0);
      expect(first!.x + first!.width).toBeLessThanOrEqual(vp!.width);
      // 高度接近它自己的上限（420px），不是被裁成一条。1366×768 首屏里筛选栏
      // 还在折线附近，面板翻到上方后由「上方剩余高度」夹到约 351px，属正常上限。
      expect(first!.height).toBeGreaterThanOrEqual(vp!.height >= 900 ? 380 : 300);

      // 打开面板不改变滚动位置：`tagSearch.focus()` 曾把页面拽走 486 px。
      expect(await page.evaluate(() => window.scrollY)).toBe(scrollBefore);

      // 滚到筛选栏吸顶：锚点换位置，面板必须重新贴合，仍然整块可见且留 8px。
      await page.evaluate(() => window.scrollBy(0, 1400));
      await expect
        .poll(async () => {
          const box = await panel.boundingBox();
          return box ? Math.round(box.y + box.height) : Number.POSITIVE_INFINITY;
        })
        .toBeLessThanOrEqual(vp!.height - 8);
      await expect
        .poll(async () => {
          const box = await panel.boundingBox();
          return box ? Math.round(box.y) : Number.NEGATIVE_INFINITY;
        })
        .toBeGreaterThanOrEqual(8);
      expect((await panel.boundingBox())!.height).toBeGreaterThanOrEqual(300);
      expect(await page.evaluate(() => window.scrollY)).toBeGreaterThan(scrollBefore);

      // 面板没被遮死：搜索框和第一行标签都拿到了布局高度。
      await expect(page.locator("#tag-search")).toBeVisible();
      const options = page.locator(".tag-option");
      expect(await options.count()).toBeGreaterThan(0);
      await expect(options.first()).toBeVisible();
    });
  }

  test("精选示例：换一张", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page, "?featured=gallery-scatterplot-basic");

    const title = page.locator('[data-feature-field="title"]');
    const cover = page.locator(".feature [data-open]");
    const beforeTitle = await title.textContent();
    const beforeCover = await cover.getAttribute("data-open");
    expect(beforeTitle).toBeTruthy();
    expect(beforeCover).toBe("gallery-scatterplot-basic");

    await page.locator("#feature-shuffle").click();
    await expect.poll(async () => title.textContent()).not.toBe(beforeTitle);
    expect(await cover.getAttribute("data-open")).not.toBe(beforeCover);
  });

  test("中文与英文搜索", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);

    await search(page, "散点");
    await expect(page.locator(".card:not([hidden])").first()).toBeVisible();
    const zhHits = await page.locator(".card:not([hidden])").count();
    expect(zhHits).toBeGreaterThan(0);
    expect(zhHits).toBeLessThan(TOTAL_CASES);

    // 英文标题同样可搜（stage 1 的 en 标题由 case 语义派生）。
    await search(page, "scatter");
    await expect(page.locator(".card:not([hidden])").first()).toBeVisible();

    // case id 也是搜索词。
    await search(page, "srplot-gene-fold-change-bar");
    await expect(page.locator(".card:not([hidden])")).toHaveCount(1);

    await search(page, "没有这个案例 zzz");
    await expect(page.locator(".card:not([hidden])")).toHaveCount(0);
    await expect(page.locator("#empty")).toBeVisible();

    // 空状态里的「清除筛选」恢复全部。
    await page.locator("#clear-filters").click();
    await expect(page.locator(".card:not([hidden])")).toHaveCount(TOTAL_CASES);
    await expect(page.locator("#q")).toHaveValue("");
  });

  test("两页导航：四项链接 + 开始使用 CTA，首页不再有 idea / install 段", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);

    await expect(page.locator("body")).toHaveAttribute("data-page", "gallery");
    const nav = page.locator(".app-nav");
    await expect(nav.locator("a")).toHaveCount(4);
    await expect(nav.locator("a").nth(0)).toHaveAttribute("href", "index.html#gallery");
    await expect(nav.locator("a").nth(0)).toHaveAttribute("aria-current", "page");
    await expect(nav.locator("a").nth(0)).toHaveText("图库");
    await expect(nav.locator("a").nth(1)).toHaveAttribute("href", "guide.html#idea");
    await expect(nav.locator("a").nth(2)).toHaveAttribute("href", "guide.html#install");
    await expect(nav.locator("a").nth(3)).toHaveAttribute("href", "guide.html#mcp");

    const cta = page.locator(".app-bar .app-cta");
    await expect(cta).toHaveCount(1);
    await expect(cta).toHaveAttribute("href", "guide.html#install");
    await expect(cta).toHaveText("开始使用");

    // 首页只剩图库：idea / install 整节与 hero 安装块、按钮组都移走了。
    await expect(page.locator("#idea")).toHaveCount(0);
    await expect(page.locator("section#install")).toHaveCount(0);
    await expect(page.locator(".hero .install")).toHaveCount(0);
    await expect(page.locator(".hero-actions")).toHaveCount(0);
    await expect(page.locator("a[href='#idea'], a[href='#install']")).toHaveCount(0);

    const foot = page.locator(".foot-nav a");
    await expect(foot).toHaveCount(5);
    await expect(foot.nth(0)).toHaveAttribute("href", "index.html#gallery");
    await expect(foot.nth(1)).toHaveAttribute("href", "guide.html#idea");
    await expect(foot.nth(2)).toHaveAttribute("href", "guide.html#install");
    await expect(foot.nth(3)).toHaveAttribute("href", "guide.html#mcp");
    await expect(foot.nth(4)).toHaveAttribute("href", "https://github.com/SilenWang/gg4py");

    // 语言切换同步顶栏与 CTA（共享 i18n 字典）。
    await page.locator("#lang-select").selectOption("en");
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(cta).toHaveText("Get started");
    await expect(nav.locator("a").nth(1)).toHaveText("Design");
    await expect(nav.locator("a").nth(2)).toHaveText("Install");
  });

  test("「运行」入口只在编辑态出现", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/?case=srplot-gene-fold-change-bar", { waitUntil: "networkidle" });
    await expect(page.locator("#d-chart")).toHaveAttribute("data-render", "ok");

    // 查看态：没有「运行」入口（不编辑就不会变图）。
    await expect(page.locator("#d-run")).toBeHidden();

    await page.locator("#d-edit").click();
    await expect(page.locator("#d-run")).toBeVisible();
    await page.locator("#d-cancel").click();
    await expect(page.locator("#d-run")).toBeHidden();
  });

  test("导出 SVG / PNG：能打开且尺寸与画布一致", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/?case=srplot-gene-fold-change-bar", { waitUntil: "networkidle" });
    await expect(page.locator("#d-chart")).toHaveAttribute("data-render", "ok");
    await expect(page.locator("#d-export-svg")).toBeEnabled();
    await expect(page.locator("#d-export-png")).toBeEnabled();

    const [svgDownload] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("#d-export-svg").click(),
    ]);
    expect(svgDownload.suggestedFilename()).toBe("srplot-gene-fold-change-bar.svg");
    const svg = readFileSync((await svgDownload.path()) as string, "utf8");
    const root = svg.match(/^<svg\b[^>]*>/)?.[0] ?? "";
    expect(root).toContain('xmlns="http://www.w3.org/2000/svg"');
    expect(root).toMatch(/\bwidth="288"/);
    expect(root).toMatch(/\bheight="216"/);
    expect(svg).toContain('fill="#ffffff"');

    const [pngDownload] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("#d-export-png").click(),
    ]);
    expect(pngDownload.suggestedFilename()).toBe("srplot-gene-fold-change-bar.png");
    const png = readFileSync((await pngDownload.path()) as string);
    expect(png.subarray(1, 4).toString("ascii")).toBe("PNG");
    expect(png.readUInt32BE(16)).toBe(288);
    expect(png.readUInt32BE(20)).toBe(216);
  });

  test("?case= 深链直接打开详情", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/?case=srplot-gene-fold-change-bar", { waitUntil: "networkidle" });

    const dialog = page.locator("#detail");
    await expect(dialog).toHaveAttribute("open", "");
    await expect(page.locator("#d-title")).not.toBeEmpty();
    // stage 2：详情是现场渲染，不是缩略图（缩略图只做加载占位）。
    const chart = page.locator("#d-chart svg.gg-svg");
    await expect(chart).toHaveAttribute("width", "288");
    await expect(chart).toHaveAttribute("height", "216");
    await expect(page.locator("#d-chart")).toHaveAttribute("data-render", "ok");
    await expect(page.locator("#d-chart")).toHaveAttribute("data-size", "288x216");
    await expect(page.locator("#d-chart img")).toHaveCount(0);
    await expect(page.locator("#d-chart-note")).toBeHidden();
    await expect(page.locator("#d-code")).toContainText("ggplot");

    // 详情左栏简介：多标签 pill、解读卡、可点的参考来源。
    await expect(page.locator("#d-tags .tag-pill").first()).toBeVisible();
    await expect(page.locator("#d-tags .tag-pill").first()).toHaveClass(/is-primary/);
    await expect(page.locator("#d-insight")).not.toBeEmpty();
    await expect(page.locator("#d-source-wrap")).toBeVisible();
    await expect(page.locator("#d-source")).toHaveAttribute(
      "href",
      /^https:\/\/www\.bioinformatics\.com\.cn\//,
    );

    // 关闭后深链参数被清理；上一个/下一个会重写它。
    await page.locator("#d-next").click();
    await expect(page).toHaveURL(/\?case=/);
    await page.locator("#d-close").click();
    await expect(dialog).not.toHaveAttribute("open", "");
    await expect(page).not.toHaveURL(/case=/);
  });

  test("详情：放大 / 收起", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/?case=srplot-gene-fold-change-bar", { waitUntil: "networkidle" });

    const dialog = page.locator("#detail");
    const expand = page.locator("#d-expand");
    await expect(page.locator("#d-chart svg.gg-svg")).toBeVisible();
    await expect(expand).toHaveAttribute("aria-pressed", "false");

    await expand.click();
    await expect(dialog).toHaveClass(/is-expanded/);
    await expect(expand).toHaveAttribute("aria-pressed", "true");

    await expand.click();
    await expect(dialog).not.toHaveClass(/is-expanded/);
    await expect(expand).toHaveAttribute("aria-pressed", "false");
  });

  test("1 px/pt：图库卡 / 精选 / 详情占位 / 现场 SVG 同一内在尺寸", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page, "?featured=gallery-scatterplot-basic");

    // 1) 图库卡：缩略图的内在尺寸 = case 的 px 尺寸（288×216），不是 96dpi 的 384×288。
    const card = page.locator('.card[data-id="srplot-gene-fold-change-bar"] img.chart-img');
    await card.scrollIntoViewIfNeeded();
    await expect.poll(async () => card.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBe(288);
    expect(await card.evaluate((img: HTMLImageElement) => img.naturalHeight)).toBe(216);
    expect(await card.getAttribute("width")).toBe("288");
    expect(await card.getAttribute("height")).toBe("216");

    // 2) 精选卡（featured[0] = gallery-scatterplot-basic）：同一套 px 内在尺寸。
    const feature = page.locator('[data-feature-chart] img.chart-img');
    await expect
      .poll(async () => feature.evaluate((img: HTMLImageElement) => img.naturalWidth))
      .toBe(504);
    expect(await feature.evaluate((img: HTMLImageElement) => img.naturalHeight)).toBe(374);

    // 3) 详情占位：把 IR 请求卡住，占位缩略图必须与现场 SVG 同尺寸（替换不跳变）。
    let release: () => void = () => {};
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    await page.route("**/data/ir/srplot-gene-fold-change-bar.cbor", async (route) => {
      await gate;
      await route.continue();
    });
    await page.goto("/?case=srplot-gene-fold-change-bar", { waitUntil: "domcontentloaded" });
    const placeholder = page.locator("#d-chart img.chart-img");
    await expect(placeholder).toBeVisible();
    await expect
      .poll(async () => placeholder.evaluate((img: HTMLImageElement) => img.naturalWidth))
      .toBe(288);
    expect(await placeholder.evaluate((img: HTMLImageElement) => img.naturalHeight)).toBe(216);
    await expect(page.locator("#d-chart svg.gg-svg")).toHaveCount(0);

    // 4) 现场 SVG：放行 IR 后内在尺寸等于占位缩略图，显示层撑满左栏（width:100%）。
    release();
    const chart = page.locator("#d-chart svg.gg-svg");
    await expect(chart).toHaveAttribute("width", "288");
    await expect(chart).toHaveAttribute("height", "216");
    await expect(page.locator("#d-chart")).toHaveAttribute("data-render", "ok");
    const display = await chart.evaluate((node) => ({
      css: getComputedStyle(node).width,
      host: node.parentElement?.clientWidth ?? 0,
      placeholder: 0,
    }));
    expect(Number.parseFloat(display.css)).toBeGreaterThanOrEqual(display.host - 1);

    // 5) 720 宽的 case 同一口径：缩略图不是 96 dpi 的 960×1152。
    await page.goto("/?case=srplot-dumbbell-chart", { waitUntil: "networkidle" });
    const bigChart = page.locator("#d-chart svg.gg-svg");
    await expect(bigChart).toHaveAttribute("width", "720");
    await expect(bigChart).toHaveAttribute("height", "864");
    await page.goto("/", { waitUntil: "networkidle" });
    const bigCard = page.locator('.card[data-id="srplot-dumbbell-chart"] img.chart-img');
    await bigCard.scrollIntoViewIfNeeded();
    await expect
      .poll(async () => bigCard.evaluate((img: HTMLImageElement) => img.naturalWidth))
      .toBe(720);
    expect(await bigCard.evaluate((img: HTMLImageElement) => img.naturalHeight)).toBe(864);
  });

  test("IR 取不到时回退缩略图并给出原因", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.route("**/data/ir/srplot-gene-fold-change-bar.cbor", (route) => route.abort());
    await page.goto("/?case=srplot-gene-fold-change-bar", { waitUntil: "domcontentloaded" });

    await expect(page.locator("#d-chart")).toHaveAttribute("data-render", "error");
    const thumb = page.locator("#d-chart img.chart-img");
    await expect(thumb).toBeVisible();
    await expect(thumb).toHaveAttribute("src", /data\/thumb\/srplot-gene-fold-change-bar\.svg$/);
    await expect(page.locator("#d-chart svg.gg-svg")).toHaveCount(0);
    await expect(page.locator("#d-chart-note")).toBeVisible();
    await expect(page.locator("#d-chart-note")).toContainText(/渲染失败|render failed/i);
  });

  test("zh / en 切换：英文标题不含中文", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);

    const zhTitles = await cardTitles(page);
    expect(zhTitles).toHaveLength(TOTAL_CASES);
    expect(zhTitles.some((value) => CJK.test(value))).toBe(true);

    await page.locator("#lang-select").selectOption("en");
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page.locator(".chip").first()).toContainText("All");
    await expect(page.locator("#gallery-title")).toContainText(String(TOTAL_CASES));

    // 审计的阻塞项：英文模式下 79 张卡的标题必须全部是英文（无 CJK）。
    const enTitles = await cardTitles(page);
    expect(enTitles).toHaveLength(TOTAL_CASES);
    const leaked = enTitles.filter((value) => !value || CJK.test(value));
    expect(leaked, `含中文的英文标题：${leaked.slice(0, 5).join(" | ")}`).toEqual([]);
    expect(enTitles[0]).not.toBe(zhTitles[0]);

    // 详情弹窗与族 chips 也要跟着切到英文。
    await page.locator('.chip[data-cat="geom-point"]').scrollIntoViewIfNeeded();
    await page.locator('.chip[data-cat="geom-point"]').click();
    await expect(page.locator('.chip[data-cat="geom-point"]')).toContainText("Scatter");

    await page.locator("#lang-select").selectOption("zh");
    await expect(page.locator("html")).toHaveAttribute("lang", "zh-CN");
    expect(await cardTitles(page)).toEqual(zhTitles);
  });

  test("编辑与保存写入 localStorage", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/?case=srplot-gene-fold-change-bar", { waitUntil: "networkidle" });

    await page.locator("#d-edit").click();
    // stage 3 起编辑态是 CodeMirror（按需加载）；textarea 只做加载失败的回退。
    const editor = page.locator("#d-cm .cm-content");
    await expect(editor).toBeVisible();

    await editor.click();
    // macOS 的「文档末尾/全选」是 Meta，Linux 是 Control；测试要两端都能跑。
    const primary = process.platform === "darwin" ? "Meta" : "Control";
    await page.keyboard.press(`${primary}+End`);
    await page.keyboard.insertText("\n# edited by the site test\n");
    await page.locator("#d-save").click();
    await expect(page.locator("#d-code-badge")).toBeVisible();

    const saved = await page.evaluate(() =>
      window.localStorage.getItem("gg4py.gallery.edits.v1"),
    );
    expect(saved).toContain("srplot-gene-fold-change-bar");
    expect(saved).toContain("# edited by the site test");

    await page.reload({ waitUntil: "networkidle" });
    await expect(page.locator("#d-code-badge")).toBeVisible();

    // 结构检查：空代码不允许保存。
    await page.locator("#d-edit").click();
    await expect(editor).toBeVisible();
    await editor.click();
    await page.keyboard.press(`${primary}+A`);
    await page.keyboard.insertText("   ");
    await page.locator("#d-save").click();
    await expect(page.locator("#d-code-status")).toHaveText(/不能为空|empty/i);
  });
});


async function openGuide(page: Page, query = ""): Promise<void> {
  await page.goto(`/guide.html${query}`, { waitUntil: "networkidle" });
  await expect(page.locator("#guide-title")).toBeVisible();
}

test.describe("guide 页（SIL-1460）", () => {
  const TOOL_NAMES = [
    "get_started",
    "get_syntax_guide",
    "list_families",
    "search_cases",
    "get_case",
    "get_drawing_guide",
  ];

  test("三节内容齐全，加载不请求图库数据 / Pyodide / worker", async ({ page }) => {
    const paths: string[] = [];
    page.on("request", (request) => paths.push(new URL(request.url()).pathname));
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGuide(page);

    await expect(page.locator("body")).toHaveAttribute("data-page", "guide");
    await expect(page.locator(".app-nav a[aria-current='page']")).toHaveText("设计理念");
    await expect(page.locator(".app-nav a[aria-current='page']")).toHaveAttribute("href", "#idea");
    await expect(page.locator(".app-cta")).toHaveAttribute("href", "#install");

    // hero + TOC 三项
    await expect(page.locator(".guide-badge")).toHaveCount(3);
    await expect(page.locator(".toc-item")).toHaveCount(3);
    await expect(page.locator('[data-section-link="idea"]')).toContainText("设计理念");
    await expect(page.locator('[data-section-link="install"]')).toContainText("安装");
    await expect(page.locator('[data-section-link="mcp"]')).toContainText("MCP 服务");

    // 设计理念：4 条原则（第 4 条为本轮新增）+ 第一张图代码与复制。
    await expect(page.locator("#idea .principles > li")).toHaveCount(4);
    await expect(page.locator("#idea")).toContainText("逐像素对齐上游");
    await expect(page.locator("#idea")).toContainText("from gg4py import");
    await expect(page.locator("#first-plot-code")).toContainText("to_column_table");
    await expect(page.locator('[data-copy-target="first-plot-code"]')).toBeVisible();

    // 3 个安装页签 + 右侧环境要求 / 自检。
    await expect(page.locator("#install .seg-tab")).toHaveCount(3);
    await expect(page.locator("#install-panel-pip")).toBeVisible();
    await expect(page.locator("#install-panel-pip")).toContainText("pip install 'gg4py[render]'");
    await expect(page.locator("#install-panel-pip .extra-row")).toHaveCount(4);
    await expect(page.locator(".install-side .req-list li")).toHaveCount(4);
    await expect(page.locator(".install-side")).toContainText(
      'python -c "import gg4py; print(gg4py.__version__)"',
    );

    // MCP：端点 + 3 页签 + 只读边界。
    await expect(page.locator(".endpoint-url")).toHaveText("https://gg4py.link/mcp");
    await expect(page.locator("#mcp .seg-tab")).toHaveCount(3);
    await expect(page.locator("#mcp-panel-claude")).toBeVisible();
    await expect(page.locator(".mcp-side")).toContainText("只读边界");
    await expect(page.locator(".mcp-side .flow-list li")).toHaveCount(4);

    // 不加载图库数据、首页 bundle、编辑器 / worker / Pyodide，也不走 Google Fonts。
    expect(paths).toContain("/assets/guide.js");
    expect(paths).toContain("/assets/app.css");
    expect(paths).not.toContain("/data/gallery.json");
    expect(paths).not.toContain("/assets/app.js");
    expect(paths.some((path) => /\/assets\/(editor|worker)\.js$/.test(path))).toBe(false);
    expect(paths.some((path) => /pyodide|runtime\//.test(path))).toBe(false);
    expect(paths.some((path) => /fonts\.googleapis\.com|fonts\.gstatic\.com/.test(path))).toBe(false);

    const html = await page.content();
    expect(html).not.toContain("data-od-id");
    expect(html).not.toContain("fonts.googleapis.com");
  });

  test("标题与 description 按页面切换，中英文同步刷新", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGuide(page);

    await expect(page).toHaveTitle("gg4py 指南 — 设计理念、安装与 MCP");
    await expect(page.locator('meta[name="description"]')).toHaveAttribute(
      "content",
      /pip \/ pixi 安装/,
    );
    await expect(page.locator('[data-section-link="install"] .toc-desc')).toHaveText(
      "pip 作为库，pixi / conda 频道安装",
    );

    await page.locator("#lang-select").selectOption("en");
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page).toHaveTitle("gg4py guide — design notes, install and MCP");
    await expect(page.locator('meta[name="description"]')).toHaveAttribute(
      "content",
      /pip and pixi install/,
    );
    await expect(page.locator('[data-section-link="install"] .toc-desc')).toHaveText(
      "pip as a library, pixi and conda channels",
    );
    await expect(page.locator("#install-tab-pip")).toHaveText("pip · library");
    await expect(page.locator("#mcp .tool-name").first()).toHaveText("get_started");

    // 共享 gg4py.locale：回到图库页仍是英文，且图库标题没有被 guide 的 meta 污染。
    await page.goto("/", { waitUntil: "networkidle" });
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page).toHaveTitle("gg4py Gallery — samples for the grammar of graphics");
    await page.goto("/guide.html?lang=zh", { waitUntil: "networkidle" });
    await expect(page.locator("html")).toHaveAttribute("lang", "zh-CN");
    await expect(page).toHaveTitle("gg4py 指南 — 设计理念、安装与 MCP");
  });

  test("页签：点击与方向键 / Home / End，两个 tab 组互不影响", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGuide(page);

    await expect(page.locator("#install-tab-pip")).toHaveAttribute("aria-selected", "true");
    await expect(page.locator("#install-tab-pip")).toHaveAttribute("tabindex", "0");
    await expect(page.locator("#install-tab-pixi")).toHaveAttribute("tabindex", "-1");
    await expect(page.locator("#install-panel-pixi")).toBeHidden();

    // 点击 pixi：面板切换，MCP 组保持 claude。
    await page.locator("#install-tab-pixi").click();
    await expect(page.locator("#install-tab-pixi")).toHaveAttribute("aria-selected", "true");
    await expect(page.locator("#install-panel-pip")).toBeHidden();
    await expect(page.locator("#install-panel-pixi")).toBeVisible();
    await expect(page.locator("#install-panel-pixi")).toContainText(
      "pixi global install --channel https://prefix.dev/sylens gg4py",
    );
    await expect(page.locator("#mcp-tab-claude")).toHaveAttribute("aria-selected", "true");
    await expect(page.locator("#mcp-panel-claude")).toBeVisible();

    // 键盘：聚焦当前 tab，ArrowRight/ArrowLeft/Home/End 循环并在 tab 间移动焦点。
    await page.locator("#install-tab-pixi").focus();
    await page.keyboard.press("ArrowRight");
    await expect(page.locator("#install-tab-conda")).toBeFocused();
    await expect(page.locator("#install-tab-conda")).toHaveAttribute("aria-selected", "true");
    await expect(page.locator("#install-panel-conda")).toBeVisible();
    await expect(page.locator("#install-panel-pixi")).toBeHidden();
    await expect(page.locator("#install-panel-conda")).toContainText(
      "conda create -n gg4py -c https://prefix.dev/sylens -c conda-forge gg4py",
    );

    await page.keyboard.press("ArrowRight");
    await expect(page.locator("#install-tab-pip")).toBeFocused();
    await expect(page.locator("#install-panel-pip")).toBeVisible();
    await page.keyboard.press("End");
    await expect(page.locator("#install-tab-conda")).toHaveAttribute("aria-selected", "true");
    await page.keyboard.press("Home");
    await expect(page.locator("#install-tab-pip")).toHaveAttribute("aria-selected", "true");
    await page.keyboard.press("ArrowLeft");
    await expect(page.locator("#install-tab-conda")).toHaveAttribute("aria-selected", "true");

    // MCP 组：点击 / 键盘切换，install 组保持 conda。
    await page.locator("#mcp-tab-json").click();
    await expect(page.locator("#mcp-tab-json")).toHaveAttribute("aria-selected", "true");
    await expect(page.locator("#mcp-panel-json")).toBeVisible();
    await expect(page.locator("#mcp-panel-claude")).toBeHidden();
    await expect(page.locator("#install-tab-conda")).toHaveAttribute("aria-selected", "true");
    await page.locator("#mcp-tab-json").focus();
    await page.keyboard.press("ArrowLeft");
    await expect(page.locator("#mcp-tab-claude")).toBeFocused();
    await expect(page.locator("#mcp-panel-claude")).toBeVisible();
    await page.keyboard.press("ArrowLeft");
    await expect(page.locator("#mcp-tab-curl")).toHaveAttribute("aria-selected", "true");
    await expect(page.locator("#mcp-panel-curl")).toBeVisible();
  });

  test("复制：data-copy / data-copy-target 保留原始格式，失败有提示", async ({ page }) => {
    await page.addInitScript(() => {
      const state = window as unknown as { __copied?: string; __failCopy?: boolean };
      Object.defineProperty(navigator, "clipboard", {
        configurable: true,
        value: {
          writeText: async (text: string) => {
            if (state.__failCopy) throw new Error("denied");
            state.__copied = text;
          },
        },
      });
      const originalExec = document.execCommand.bind(document);
      document.execCommand = ((command: string, ...rest: unknown[]) => {
        if (state.__failCopy && command === "copy") return false;
        return originalExec(command, ...(rest as []));
      }) as typeof document.execCommand;
    });
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGuide(page);

    const pipCopy = page.locator('[data-copy="pip install \'gg4py[render]\'"]');
    await pipCopy.click();
    await expect
      .poll(() => page.evaluate(() => (window as unknown as { __copied?: string }).__copied))
      .toBe("pip install 'gg4py[render]'");
    await expect(pipCopy).toHaveClass(/is-done/);
    await expect(pipCopy.locator("span")).toHaveText("命令已复制");
    await expect(page.locator("#snackbar")).toHaveClass(/is-visible/);
    await expect(page.locator("#snackbar")).toHaveText("安装命令已复制到剪贴板");
    await expect(pipCopy.locator("span")).toHaveText("复制", { timeout: 2600 });
    await expect(pipCopy).not.toHaveClass(/is-done/);

    // data-copy-target 读 textContent，JSON 的换行与缩进逐字一致。
    await page.locator("#mcp-tab-json").click();
    const jsonText = await page.locator("#mcp-json").textContent();
    await page.locator('[data-copy-target="mcp-json"]').click();
    await expect
      .poll(() => page.evaluate(() => (window as unknown as { __copied?: string }).__copied))
      .toBe(jsonText);
    expect(jsonText).toContain('\n  "mcpServers": {');

    await page.locator("#mcp-tab-curl").click();
    const curlText = await page.locator("#mcp-curl").textContent();
    await page.locator('[data-copy-target="mcp-curl"]').click();
    await expect
      .poll(() => page.evaluate(() => (window as unknown as { __copied?: string }).__copied))
      .toBe(curlText);
    expect(curlText).toContain("MCP-Protocol-Version: 2026-07-28");

    // 失败：走 fallback 仍失败时提示 copy.failMsg，不切「已复制」。
    await page.evaluate(() => {
      (window as unknown as { __failCopy?: boolean }).__failCopy = true;
    });
    const checkCopy = page.locator('[data-copy^="python -c"]');
    await checkCopy.click();
    await expect(page.locator("#snackbar")).toHaveText("复制失败，请手动选择文本。");
    await expect(checkCopy).not.toHaveClass(/is-done/);
  });

  test("MCP：6 个工具名逐字一致，协议 / 发现入口与文档和后端一致", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGuide(page);

    await expect(page.locator("#mcp .tool-name")).toHaveText(TOOL_NAMES);
    await expect(page.locator("#mcp")).toContainText("2026-07-28");
    await expect(page.locator("#mcp")).toContainText("server/discover");
    await expect(page.locator("#mcp")).toContainText("405");
    await page.locator("#mcp-tab-curl").click();
    const curl = await page.locator("#mcp-curl").textContent();
    expect(curl).toContain("https://gg4py.link/mcp");
    expect(curl).toContain("MCP-Protocol-Version: 2026-07-28");
    expect(curl).toContain('"method":"server/discover"');

    const docs = readFileSync(new URL("../docs/mcp.md", import.meta.url), "utf8");
    const backend = readFileSync(new URL("../functions/mcp.ts", import.meta.url), "utf8");
    for (const name of TOOL_NAMES) {
      expect(docs, `docs/mcp.md 缺少 ${name}`).toContain(name);
      expect(backend, `functions/mcp.ts 缺少 ${name}`).toContain(name);
    }
    expect(docs).toContain("2026-07-28");
    expect(backend).toContain("2026-07-28");
  });

  test("目录滚动高亮：切 .is-active 与 aria-current", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGuide(page);
    await page.evaluate(async () => {
      await document.fonts.ready;
      document.documentElement.style.setProperty("scroll-behavior", "auto", "important");
    });

    await page.evaluate(() => document.getElementById("mcp")?.scrollIntoView({ block: "start" }));
    await expect(page.locator('[data-section-link="mcp"]')).toHaveClass(/is-active/);
    await expect(page.locator('[data-section-link="mcp"]')).toHaveAttribute("aria-current", "true");
    await expect(page.locator('[data-section-link="install"]')).not.toHaveClass(/is-active/);
    await expect(page.locator('[data-section-link="install"]')).not.toHaveAttribute(
      "aria-current",
      "true",
    );

    await page.evaluate(() => document.getElementById("install")?.scrollIntoView({ block: "start" }));
    await expect(page.locator('[data-section-link="install"]')).toHaveClass(/is-active/);
    await expect(page.locator('[data-section-link="install"]')).toHaveAttribute(
      "aria-current",
      "true",
    );
    await expect(page.locator('[data-section-link="mcp"]')).not.toHaveClass(/is-active/);
  });

  for (const viewport of VIEWPORTS) {
    test(`${viewport.name}: guide 无横向滚动`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await openGuide(page);
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
      // 每组页签都切一遍，长命令 / JSON / curl 都不撑破页面。
      await page.locator("#install-tab-conda").click();
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
      await page.locator("#mcp-tab-json").click();
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
      await page.locator("#mcp-tab-curl").click();
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    });
  }

  for (const viewport of [
    { name: "360", width: 360, height: 800 },
    { name: "390", width: 390, height: 844 },
    { name: "1024", width: 1024, height: 768 },
    { name: "1440", width: 1440, height: 900 },
  ] as const) {
    test(`${viewport.name}: guide ?lang=en 无横向滚动、title 为英文`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await openGuide(page, "?lang=en");
      await expect(page.locator("html")).toHaveAttribute("lang", "en");
      await expect(page).toHaveTitle("gg4py guide — design notes, install and MCP");
      expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
    });
  }

  test("移动端（390）：nav 隐藏但 TOC 可跳转，触控目标 ≥ 44px", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await openGuide(page);
    await expect(page.locator(".app-nav")).toBeHidden();
    await expect(page.locator(".toc-card")).toBeVisible();

    const small = await page.evaluate(() => {
      const nodes = Array.from(
        document.querySelectorAll<HTMLElement>(".seg-tab, .cmd-copy, .toc-item, .app-cta"),
      );
      return nodes
        .filter((node) => {
          const rect = node.getBoundingClientRect();
          const style = getComputedStyle(node);
          return rect.width > 0 && rect.height > 0 && style.visibility !== "hidden";
        })
        .map((node) => ({
          label: node.textContent?.trim().slice(0, 30),
          height: node.getBoundingClientRect().height,
        }))
        .filter((item) => item.height < 44);
    });
    expect(small).toEqual([]);

    await page.locator('[data-section-link="mcp"]').click();
    await expect(page).toHaveURL(/#mcp$/);
    await expect(page.locator("#mcp-title")).toBeVisible();
    expect(await horizontalOverflow(page)).toBeLessThanOrEqual(0);
  });
});

/** SIL-1452 稳定编号：卡片 / 详情 / `?case=<编号>` 深链都走 meta.toml 的 `no`。
 *  编号线上以顶层 `nos`（zigzag 差值）打包，这里用与站点同一解码端还原后核对；
 *  页面级用例走站点真实加载路径，隐含覆盖「解码→回填→渲染」整条链。 */
test.describe("稳定编号（SIL-1452）", () => {
  const decodedNos = decodeNos(GALLERY_DATA.nos);
  const numberedCases = GALLERY_DATA.cases.map((item, index) => ({
    id: (item as { id: string }).id,
    no: decodedNos[index],
  }));

  test("编号唯一、从 1 起、无重复占号", () => {
    const nos = numberedCases.map((item) => item.no);
    expect(nos).toHaveLength(TOTAL_CASES);
    expect(new Set(nos).size).toBe(nos.length);
    expect(Math.min(...nos)).toBe(1);
    for (const no of nos) expect(no).toBeGreaterThanOrEqual(1);
  });

  test("线上不逐案例存 `no`，编号走顶层 `nos` 打包", () => {
    expect(GALLERY_DATA.nos).toHaveLength(TOTAL_CASES);
    for (const item of GALLERY_DATA.cases) {
      expect(item as Record<string, unknown>).not.toHaveProperty("no");
    }
  });

  test("卡片右上角是稳定编号，不是展示位次", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);
    const actual = await page.$$eval(".card", (els) =>
      els.map((el) => [
        el.getAttribute("data-id"),
        el.querySelector(".card-idx")?.textContent ?? "",
      ]),
    );
    const expected = new Map(
      numberedCases.map((item) => [item.id, String(item.no).padStart(3, "0")]),
    );
    expect(actual).toHaveLength(TOTAL_CASES);
    for (const [id, idx] of actual) {
      const want = expected.get(id ?? "");
      expect(want, `卡片 ${id} 应有稳定编号`).toBeDefined();
      expect(idx, `卡片 ${id} 的编号`).toBe(want);
    }
  });

  test("?case=<编号> 深链打开对应案例，详情头显示编号", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    const target = numberedCases.reduce((a, b) => (b.no > a.no ? b : a));
    await page.goto(`/?case=${target.no}`, { waitUntil: "networkidle" });

    await expect(page.locator("#detail")).toHaveAttribute("open", "");
    await expect(page.locator("#d-no")).toHaveText(`#${String(target.no).padStart(3, "0")}`);
    // 打开后深链被改写为 case id（writeDeepLink 的口径），编号仍在详情头可见。
    await expect(page).toHaveURL(new RegExp(`\\?case=${target.id}`));
  });

  test("按 id 打开的案例，详情头同样显示编号", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    const target = numberedCases[0];
    await page.goto(`/?case=${target.id}`, { waitUntil: "networkidle" });
    await expect(page.locator("#d-no")).toHaveText(`#${String(target.no).padStart(3, "0")}`);
  });
});

test.describe("详情视图：图表文本不越界（SIL-1178）", () => {
  // 覆盖审计点名的 5 个案例。`srplot-enrich-hbar` 随 SIL-1176（PR #60）并入
  // `docs/cases/`，在本单合并前的主干上还不存在——缺案例时 skip，并入后自动生效。
  const CASES = [
    "srplot-enrich-hbar",
    "gallery-scatterplot-labels",
    "gallery-density-basic",
    "srplot-dumbbell-chart",
    "gallery-circular-barplot",
  ] as const;
  const ids = new Set((GALLERY_DATA.cases as { id: string }[]).map((item) => item.id));

  // 允许的字体度量差（相对 IR 宽度的比例，审计返工 #3）。
  //
  // IR 的 `width` 是内核用 **Arimo** 量出来的（`ggcore.metrics.rules` 的
  // `default_font_stack` 首项），站点把图表文本钉在自托管的 **Roboto** 上
  // （`--font-body`，见 prototype.css）。两者都是 grotesque，但字宽不同：
  // 5 个案例里最大的逐行差是 `Amplification`，IR 49.89 pt / Roboto 55.49 pt
  // = +11.2%。取 15% 作为上界，给字距取整与不同字重的命中留余量。
  //
  // 这个上界只回答「比参考更宽才算失败」，不是逐案例的实测白名单：站点自托管
  // 字体后，同一段文字在任何机器上的宽度都一样，11.2% 是本仓库字体文件的常量，
  // 不是某台机器的度量。旧的全量 mono 规则会让 `srplot-enrich-hbar` 的 178.9 pt
  // 最长行标签变成 246.3 pt（+37.7%），仍会被这条上界拦住。
  const FONT_DRIFT = 0.15;

  for (const key of CASES) {
    test(`${key}：每个 <text> 的墨迹不越过 IR 参考盒`, async ({ page }) => {
      test.skip(!ids.has(key), `${key} 不在 docs/cases/（随 SIL-1176 并入后自动覆盖）`);
      await page.setViewportSize({ width: 1440, height: 900 });
      await page.goto(`/?case=${key}`, { waitUntil: "networkidle" });
      await page.waitForFunction(
        () => document.querySelector("#d-chart")?.getAttribute("data-render") === "ok",
      );
      await page.evaluate(() => document.fonts.ready);

      // 每个 `<text>` 的参考宽度来自 IR 的 `width` 缓冲（局部单位），个数必须与
      // 页面上的 `<text>` 一一对应（渲染器一行文字一个元素，遍历顺序与 IR 一致）。
      const widths = referenceTextWidths(key);

      // 逐 `<text>` 量页面墨迹盒（折回 viewBox 的 pt），并按 IR 反推「参考盒」：
      // `<text>` 的局部坐标以锚点为原点、文字沿 +x，局部矩形是
      //   left = anchor === "start" ? 0 : anchor === "end" ? −width : −width / 2
      //   top  = baseline === "top" ? 0 : baseline === "bottom" ? −h : −h / 2
      //   [left, top, width, h]，h = 单行 size、多行 (最后一行的 y 偏移 − 第一行的
      //   y 偏移) + size ——与 `src/site/render/render.ts` 的 `drawText` 同一口径。
      // 再用元素自己的 CTM 把它投到 viewBox：参考盒只依赖 IR 的 width / 字号 /
      // 锚点 / angle 和 IR 自己写下的 transform，**不掺任何本机实测值**。
      // 审计点名的 scatterplot 右缘就是这样来的：expected.svg 把车名居中在
      // x = 32.778 + 494.259 = 527.0，IR width = 72.12，参考右缘 563.1（> 547.2），
      // 不需要、也不允许再写一个本机量到的 565.1。
      const measured = await page.evaluate((textWidths: number[]) => {
        const svg = document.querySelector("#d-chart svg.gg-svg") as SVGSVGElement;
        const vb = svg.viewBox.baseVal;
        const rect = svg.getBoundingClientRect();
        const sx = rect.width / vb.width;
        const sy = rect.height / vb.height;
        const screenToViewBox = svg.getScreenCTM()!.inverse();
        const rows = Array.from(svg.querySelectorAll("text")).map((node, index) => {
          const box = node.getBoundingClientRect();
          const size = Number.parseFloat(getComputedStyle(node).fontSize);
          const width = Math.abs(textWidths[index] ?? 0);
          const anchor = node.getAttribute("text-anchor") ?? "middle";
          const baseline = node.getAttribute("data-baseline") ?? "middle";
          const tspans = Array.from(node.querySelectorAll("tspan"));
          const offsets = tspans.map((tspan) => Number.parseFloat(tspan.getAttribute("y") ?? "0"));
          const height =
            offsets.length > 1 ? Math.max(...offsets) - Math.min(...offsets) + size : size;
          const left = anchor === "start" ? 0 : anchor === "end" ? -width : -width / 2;
          const top = baseline === "top" ? 0 : baseline === "bottom" ? -height : -height / 2;
          const localToViewBox = screenToViewBox.multiply(node.getScreenCTM()!);
          const origin = new DOMPoint(0, 0).matrixTransform(localToViewBox);
          const tip = new DOMPoint(1, 0).matrixTransform(localToViewBox);
          const length = Math.hypot(tip.x - origin.x, tip.y - origin.y);
          const axis = { x: (tip.x - origin.x) / length, y: (tip.y - origin.y) / length };
          const ink = [
            [box.left, box.top],
            [box.right, box.top],
            [box.right, box.bottom],
            [box.left, box.bottom],
          ].map(([x, y]) => ({
            x: vb.x + (x - rect.left) / sx,
            y: vb.y + (y - rect.top) / sy,
          }));
          const along = ink.map(
            (point) => (point.x - origin.x) * axis.x + (point.y - origin.y) * axis.y,
          );
          const corners = [
            [left, top],
            [left + width, top],
            [left + width, top + height],
            [left, top + height],
          ].map(([x, y]) => new DOMPoint(x, y).matrixTransform(localToViewBox));
          return {
            text: (node.textContent ?? "").trim(),
            family: getComputedStyle(node).fontFamily.split(",")[0]!.replace(/"/g, ""),
            size,
            width,
            scale: length,
            // 锚点语义与 drawText 一致：局部 x 从 left 到 left + width；
            // `length` 是局部单位 → viewBox 的缩放，墨迹投影也在 viewBox 里。
            refAlong: { start: left * length, end: (left + width) * length },
            inkAlong: { start: Math.min(...along), end: Math.max(...along) },
            x0: Math.min(...ink.map((point) => point.x)),
            x1: Math.max(...ink.map((point) => point.x)),
            y0: Math.min(...ink.map((point) => point.y)),
            y1: Math.max(...ink.map((point) => point.y)),
            ref: {
              x0: Math.min(...corners.map((point) => point.x)),
              x1: Math.max(...corners.map((point) => point.x)),
              y0: Math.min(...corners.map((point) => point.y)),
              y1: Math.max(...corners.map((point) => point.y)),
            },
          };
        });
        // 自托管 Roboto 真的进场了（否则 computed 仍是 Roboto，只是回落字形）。
        const robotoLoaded = Array.from(document.fonts).some(
          (face) => face.family.replace(/["']/g, "") === "Roboto" && face.status === "loaded",
        );
        return { width: vb.width, height: vb.height, rows, robotoLoaded };
      }, widths);

      expect(widths.length, `${key}: IR 文本行数与 DOM <text> 数不一致`).toBe(
        measured.rows.length,
      );

      const round = (value: number) => Math.round(value * 10) / 10;
      const families = [...new Set(measured.rows.map((row) => row.family))];
      let referenceOutside = 0;
      let maxWidth = 1;
      const offenders: string[] = [];

      for (const row of measured.rows) {
        // 参考盒（IR 宽度的左/右缘）与 viewBox 的关系，决定这一行是否允许出画布。
        const refXOutside = row.ref.x0 < 0 || row.ref.x1 > measured.width;
        const refYOutside = row.ref.y0 < 0 || row.ref.y1 > measured.height;
        if (refXOutside || refYOutside) referenceOutside += 1;

        // 1）沿文字方向的宽度：只允许 Arimo → Roboto 的相对误差。
        const tolerance = row.width * row.scale * FONT_DRIFT;
        if (row.width > 0) {
          // 墨迹沿文字方向的跨度 / IR 宽度：TEXTFIT 里的 maxWidth 就是这条上界的
          // 实际余量，审计可以拿它复核 15% 够不够。
          maxWidth = Math.max(
            maxWidth,
            (row.inkAlong.end - row.inkAlong.start) / (row.width * row.scale),
          );
        }
        if (
          row.inkAlong.start < row.refAlong.start - tolerance ||
          row.inkAlong.end > row.refAlong.end + tolerance
        ) {
          offenders.push(
            `${row.text} along=${round(row.inkAlong.start)}..${round(row.inkAlong.end)} ` +
              `> ${round(row.refAlong.start)}..${round(row.refAlong.end)}`,
          );
        }

        // 2）真正的裁切口径：墨迹必须落在 viewBox 内。参考图自己就画在画布外的
        //    文字（`geom_text` 落在面板外，expected.svg 同样如此）按参考盒验收，
        //    不去跟 viewBox 比——这是案例几何，改它要动几何或重出参考，超出本单
        //    范围。垂直方向的容差按 IR 字号给（Chrome 的 <text> 外框是 em 盒，
        //    比 size 高约 17%）。
        const leak = row.size * row.scale * FONT_DRIFT;
        if (!refXOutside && (row.x0 < -leak || row.x1 > measured.width + leak)) {
          offenders.push(`${row.text} 超出 viewBox 左右缘：${round(row.x0)}..${round(row.x1)}`);
        }
        if (!refYOutside && (row.y0 < -leak || row.y1 > measured.height + leak)) {
          offenders.push(`${row.text} 超出 viewBox 上下缘：${round(row.y0)}..${round(row.y1)}`);
        }
      }

      // 审计要的逐案例数字（GitHub runner 上的输出就是验收证据）。
      const extreme = (pick: (row: (typeof measured.rows)[number]) => number, low: boolean) =>
        round(
          measured.rows.reduce(
            (best, row) => (low ? Math.min(best, pick(row)) : Math.max(best, pick(row))),
            low ? Infinity : -Infinity,
          ),
        );
      console.log(
        `TEXTFIT ${key} total=${measured.rows.length} refOutside=${referenceOutside} ` +
          `over=${offenders.length} viewBox=${round(measured.width)}x${round(measured.height)} ` +
          `x=[${extreme((row) => row.x0, true)}, ${extreme((row) => row.x1, false)}] ` +
          `y=[${extreme((row) => row.y0, true)}, ${extreme((row) => row.y1, false)}] ` +
          `maxWidth=${Math.round(maxWidth * 1000) / 1000} families=${families.join("|")}`,
      );

      // 根因防线：渲染器文本必须钉在站点自托管字族上，而不是 mono / 系统 sans。
      expect(families).toEqual(["Roboto"]);
      expect(measured.robotoLoaded, `${key}: 自托管 Roboto 没有加载`).toBe(true);
      expect(offenders).toEqual([]);
    });
  }
});

test.describe("字体（自托管 + CJK 子集，技术方案 §9/§11）", () => {
  test("三条 UI 栈都落到同一份自托管 CJK 子集，中文不出豆腐块", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    const requested: string[] = [];
    page.on("request", (request) => {
      // 字体 URL 带 `?v=`（`build:site` 的缓存版本号），按 pathname 判后缀。
      const url = new URL(request.url());
      if (url.pathname.endsWith(".woff2")) requested.push(url.pathname.split("/").pop() ?? url.pathname);
    });
    await openGallery(page);
    await page.evaluate(() => document.fonts.ready);

    // 子集确实被下载，且不是那份 36 MB 的整包（整包不在 dist 里，这只是口径断言）。
    expect(requested).toContain("noto-sans-cjk-sc-subset.woff2");
    expect(requested).toContain("roboto-latin.woff2");

    // display / body / mono 三条栈解析出来都指向同一份自托管字节。
    const stacks = await page.evaluate(() => {
      const root = getComputedStyle(document.documentElement);
      return {
        display: root.getPropertyValue("--font-display").trim(),
        body: root.getPropertyValue("--font-body").trim(),
        mono: root.getPropertyValue("--font-mono").trim(),
        cjk: document.fonts.check('400 16px "Noto Sans CJK SC"', "图形语法"),
        roboto: document.fonts.check('400 16px Roboto', "Gallery"),
      };
    });
    for (const stack of [stacks.display, stacks.body, stacks.mono]) {
      expect(stack).toContain('"Noto Sans CJK SC"');
      expect(stack).not.toContain("Google Sans");
    }
    expect(stacks.cjk).toBe(true);
    expect(stacks.roboto).toBe(true);
  });
});

test.describe("缓存（/assets/* 7 天强缓存，SIL-1188）", () => {
  test("入口资产 URL 带同一个内容版本号，新 HTML 不会配旧 bundle", async ({ page }) => {
    const urls: string[] = [];
    page.on("request", (request) => {
      const url = new URL(request.url());
      if (url.pathname.startsWith("/assets/") && /\.(js|css|woff2)$/.test(url.pathname)) {
        urls.push(request.url());
      }
    });
    await openGallery(page);
    await page.evaluate(() => document.fonts.ready);

    expect(urls.some((url) => url.includes("/assets/app.js?v="))).toBe(true);
    expect(urls.some((url) => url.includes("/assets/app.css?v="))).toBe(true);
    const versions = new Set(urls.map((url) => new URL(url).searchParams.get("v")));
    expect([...versions]).toHaveLength(1);
    expect([...versions][0]).toBeTruthy();
  });
});

test.describe("截图基线（与 design/prototype 同一视觉系统）", () => {
  for (const viewport of [
    { name: "desktop-1440", width: 1440, height: 900 },
    { name: "tablet-landscape-1024", width: 1024, height: 768 },
    { name: "mobile-standard-390", width: 390, height: 844 },
  ] as const) {
    test(`${viewport.name} 首屏`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await openGallery(page, "?featured=gallery-scatterplot-basic");
      await page.evaluate(() => document.fonts.ready);
      await expect(page).toHaveScreenshot(`home-${viewport.name}.png`, {
        animations: "disabled",
        caret: "hide",
        maxDiffPixelRatio: 0.02,
        scale: "css",
      });
    });
  }

  // 详情弹窗的视觉基线：现场渲染的 SVG 撑满左栏（与占位缩略图同尺寸），
  // 属性断言抓不到「缩成 288px、两侧留白」这类回归，所以按截图钉住。
  test("desktop-1440 详情弹窗", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/?case=srplot-gene-fold-change-bar", { waitUntil: "networkidle" });
    await expect(page.locator("#d-chart svg.gg-svg")).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    await expect(page).toHaveScreenshot("detail-1440-srplot-gene-fold-change-bar.png", {
      animations: "disabled",
      caret: "hide",
      maxDiffPixelRatio: 0.02,
      scale: "css",
    });
  });
});
