import { expect, test, type Page } from "@playwright/test";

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

const TOTAL_CASES = 532;
const TOTAL_FAMILIES = 58;

async function openGallery(page: Page): Promise<void> {
  await page.goto("/", { waitUntil: "networkidle" });
  // 532 张卡片在数据加载后一次性建好；等第一张卡的封面可点即视为就绪。
  await expect(page.locator(".card").first()).toBeVisible();
}

/** 搜索框有 120ms debounce（与原型一致），等过滤结果落定再断言。 */
async function search(page: Page, value: string): Promise<void> {
  await page.locator("#q").fill(value);
  await page.waitForTimeout(260);
}

const CJK = /[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]/;

/** 532 张卡片的当前标题（语言切换后逐条比对用）。 */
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
  test("532 张卡片、58 个族 + 全部", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await openGallery(page);

    await expect(page.locator(".card")).toHaveCount(TOTAL_CASES);
    await expect(page.locator(".card:not([hidden])")).toHaveCount(TOTAL_CASES);
    await expect(page.locator(".chip")).toHaveCount(TOTAL_FAMILIES + 1);
    await expect(page.locator("#count")).toHaveText(/532/);
    await expect(page.locator('[data-stat="examples"]')).toHaveText(String(TOTAL_CASES));
    await expect(page.locator('[data-stat="families"]')).toHaveText(String(TOTAL_FAMILIES));

    // 缩略图是构建期产物，不是占位。
    const source = await page.locator(".card img").first().getAttribute("src");
    expect(source).toMatch(/^data\/thumb\/.+\.svg$/);
  });

  test("按族筛选与清除", async ({ page }) => {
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
    await search(page, "alpha");
    await expect(page.locator(".card:not([hidden])").first()).toBeVisible();

    // case id 也是搜索词。
    await search(page, "geom-point-basic");
    await expect(page.locator(".card:not([hidden])")).toHaveCount(1);

    await search(page, "没有这个案例 zzz");
    await expect(page.locator(".card:not([hidden])")).toHaveCount(0);
    await expect(page.locator("#empty")).toBeVisible();

    // 空状态里的「清除筛选」恢复全部。
    await page.locator("#clear-filters").click();
    await expect(page.locator(".card:not([hidden])")).toHaveCount(TOTAL_CASES);
    await expect(page.locator("#q")).toHaveValue("");
  });

  test("?case= 深链直接打开详情", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/?case=geom-point-basic", { waitUntil: "networkidle" });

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

    // 关闭后深链参数被清理；上一个/下一个会重写它。
    await page.locator("#d-next").click();
    await expect(page).toHaveURL(/\?case=/);
    await page.locator("#d-close").click();
    await expect(dialog).not.toHaveAttribute("open", "");
    await expect(page).not.toHaveURL(/case=/);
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
    await expect(page.locator("#gallery-title")).toContainText("532");

    // 审计的阻塞项：英文模式下 532 张卡的标题必须全部是英文（无 CJK）。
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
    await page.goto("/?case=geom-point-basic", { waitUntil: "networkidle" });

    await page.locator("#d-edit").click();
    const input = page.locator("#d-code-input");
    await expect(input).toBeVisible();

    const original = await input.inputValue();
    const edited = `${original}\n# edited by the site test\n`;
    await input.fill(edited);
    await page.locator("#d-save").click();
    await expect(page.locator("#d-code-badge")).toBeVisible();

    const saved = await page.evaluate(() =>
      window.localStorage.getItem("gg4py.gallery.edits.v1"),
    );
    expect(saved).toContain("geom-point-basic");
    expect(saved).toContain("# edited by the site test");

    await page.reload({ waitUntil: "networkidle" });
    await expect(page.locator("#d-code-badge")).toBeVisible();

    // 结构检查：空代码不允许保存。
    await page.locator("#d-edit").click();
    await page.locator("#d-code-input").fill("   ");
    await page.locator("#d-save").click();
    await expect(page.locator("#d-code-status")).toHaveText(/不能为空|empty/i);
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
});
