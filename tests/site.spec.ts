import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";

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
) as { cases: unknown[]; families: unknown[]; tags: unknown[] };
const TOTAL_CASES = GALLERY_DATA.cases.length;
const TOTAL_FAMILIES = GALLERY_DATA.families.length;
const TOTAL_TAGS = GALLERY_DATA.tags.length;

async function openGallery(page: Page): Promise<void> {
  await page.goto("/", { waitUntil: "networkidle" });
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
    await expect(page.locator(".chip")).toHaveCount(TOTAL_TAGS + 1);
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

  test("右上角没有「开始使用」入口", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);

    await expect(page.locator(".app-cta")).toHaveCount(0);
    await expect(page.locator(".app-bar")).not.toContainText("开始使用");
    await page.locator("#lang-select").selectOption("en");
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page.locator(".app-bar")).not.toContainText("Get started");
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

  test("1 px/pt：图库卡 / 精选 / 详情占位 / 现场 SVG 同一内在尺寸", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);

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

  // 参考图里就在画布外的文字，只能按「不比参考更宽」验收，不能要求进画布：
  // `gallery-scatterplot-labels` 的 expected.svg 把这两个车名居中在 x=527.0、
  // IR 声明宽度 72.1 / 64.5 pt，右缘 563.1 / 569.9 > viewBox 547.2。这是案例
  // 几何（面板外的 `geom_text`）本身如此，改它要动几何或重出参考，超出本单范围。
  // 站点 CSS 的旧规则（全量 mono）会把右缘再推 10 pt，这里只留字体度量差 2 pt。
  const REFERENCE_OUTSIDE: Record<string, { text: string; right: number }[]> = {
    "gallery-scatterplot-labels": [
      { text: "Cadillac Fleetwood", right: 565.1 },
      { text: "Chrysler Imperial", right: 571.9 },
    ],
  };

  for (const key of CASES) {
    test(`${key}：每个 <text> 的 bbox 落在 viewBox 内`, async ({ page }) => {
      test.skip(!ids.has(key), `${key} 不在 docs/cases/（随 SIL-1176 并入后自动覆盖）`);
      await page.setViewportSize({ width: 1440, height: 900 });
      await page.goto(`/?case=${key}`, { waitUntil: "networkidle" });
      await page.waitForFunction(
        () => document.querySelector("#d-chart")?.getAttribute("data-render") === "ok",
      );
      await page.evaluate(() => document.fonts.ready);

      // 逐 `<text>` 量页面 bbox，再按详情视图的显示缩放折回 viewBox 的 pt。
      const measured = await page.evaluate(() => {
        const svg = document.querySelector("#d-chart svg.gg-svg") as SVGSVGElement;
        const vb = svg.viewBox.baseVal;
        const rect = svg.getBoundingClientRect();
        const sx = rect.width / vb.width;
        const sy = rect.height / vb.height;
        const rows = Array.from(svg.querySelectorAll("text")).map((node) => {
          const box = node.getBoundingClientRect();
          return {
            text: (node.textContent ?? "").trim(),
            family: getComputedStyle(node).fontFamily.split(",")[0]!.replace(/"/g, ""),
            x0: vb.x + (box.left - rect.left) / sx,
            x1: vb.x + (box.right - rect.left) / sx,
            y0: vb.y + (box.top - rect.top) / sy,
            y1: vb.y + (box.bottom - rect.top) / sy,
          };
        });
        return { width: vb.width, height: vb.height, rows };
      });

      const eps = 0.5;
      const overflow = measured.rows.filter(
        (row) =>
          row.text !== "" &&
          (row.x0 < -eps ||
            row.x1 > measured.width + eps ||
            row.y0 < -eps ||
            row.y1 > measured.height + eps),
      );
      // 审计要的逐案例数字：总 text 数 / 越界数 / 四个极值 / 实际落到的字族。
      const round = (value: number) => Math.round(value * 10) / 10;
      const extreme = (pick: (row: (typeof measured.rows)[number]) => number, low: boolean) =>
        round(
          measured.rows.reduce(
            (best, row) => (low ? Math.min(best, pick(row)) : Math.max(best, pick(row))),
            low ? Infinity : -Infinity,
          ),
        );
      console.log(
        `TEXTFIT ${key} total=${measured.rows.length} over=${overflow.length} ` +
          `viewBox=${round(measured.width)}x${round(measured.height)} ` +
          `x=[${extreme((row) => row.x0, true)}, ${extreme((row) => row.x1, false)}] ` +
          `y=[${extreme((row) => row.y0, true)}, ${extreme((row) => row.y1, false)}] ` +
          `families=${[...new Set(measured.rows.map((row) => row.family))].join("|")}`,
      );

      // 回归防线：渲染器文本不许再被站点 mono 栈接走（SIL-1178 的根因）。
      const mono = measured.rows.filter((row) => /Roboto Mono|monospace/i.test(row.family));
      expect(mono.map((row) => row.text)).toEqual([]);

      const allowed = REFERENCE_OUTSIDE[key] ?? [];
      const unexpected = overflow.filter(
        (row) => !allowed.some((item) => item.text === row.text),
      );
      expect(unexpected.map((row) => `${row.text} x=[${row.x0}, ${row.x1}]`)).toEqual([]);

      // 参考图本身就越界的文字：只允许字体度量差（旧 mono 会再宽 10 pt 以上）。
      for (const item of allowed) {
        const row = measured.rows.find((candidate) => candidate.text === item.text);
        expect(row, `${key}: 找不到 ${item.text}`).toBeTruthy();
        expect(row!.x1).toBeLessThanOrEqual(item.right);
        expect(row!.x0).toBeGreaterThanOrEqual(-eps);
        expect(row!.y1).toBeLessThanOrEqual(measured.height + eps);
      }
    });
  }
});

test.describe("字体（自托管 + CJK 子集，技术方案 §9/§11）", () => {
  test("三条 UI 栈都落到同一份自托管 CJK 子集，中文不出豆腐块", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    const requested: string[] = [];
    page.on("request", (request) => {
      const url = request.url();
      if (url.endsWith(".woff2")) requested.push(url.split("/").pop() ?? url);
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

test.describe("截图基线（与 design/prototype 同一视觉系统）", () => {
  for (const viewport of [
    { name: "desktop-1440", width: 1440, height: 900 },
    { name: "tablet-landscape-1024", width: 1024, height: 768 },
    { name: "mobile-standard-390", width: 390, height: 844 },
  ] as const) {
    test(`${viewport.name} 首屏`, async ({ page }) => {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await openGallery(page);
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
