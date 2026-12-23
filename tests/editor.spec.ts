import { expect, test, type Page } from "@playwright/test";
import { spawn, type ChildProcess } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";

/**
 * 编辑器端到端验收（SIL-1079 / 技术方案 §10、§12）。
 *
 * | 验收项 | 怎么判 |
 * | --- | --- |
 * | 9 例 IR digest 与内核 CPython 一致 | `dist/runtime/editor-digests.json` 由
 *   `ggcore.script.run_script` 在 CPython 上生成，逐例比 sha256 与字节数 |
 * | 死循环恢复 ≤ 3 s | COOP/COEP 下 1 s 发 SIGINT；`metrics.lastRecovery.recoveredMs` ≤ 3000 |
 * | 没有隔离头也能恢复 | 单独起一个 `--no-isolation` 服务：8 s watchdog → terminate → 重建 |
 * | 5 种错误面 | 语法 / 1/0 / import skia / 无 build() / 空代码：message + 用户行号 + traceback，图保留 |
 * | 保存 / 刷新 / 恢复 | `gg4py.gallery.edits.v1` 跨 reload；「恢复默认」清掉并按原文回显 |
 *
 * 对照物取 CPython runner 的输出，不用站点自己渲染的结果自证。
 */

const REPO = process.cwd();
const CASES = JSON.parse(
  readFileSync(path.join(REPO, "dist/data/gallery.json"), "utf-8"),
) as { cases: { id: string; codePath: string }[] };
const DIGESTS = JSON.parse(
  readFileSync(path.join(REPO, "dist/runtime/editor-digests.json"), "utf-8"),
) as {
  cases: { id: string; digest: string; bytes: number; nodes: number }[];
  remote_smoke?: {
    id: string;
    source: string;
    digest: string;
    bytes: number;
    nodes: number;
  };
};

const CASE = "srplot-gene-fold-change-bar";
const byId = new Map(CASES.cases.map((item) => [item.id, item]));

/** 编辑器源码按需落盘（`data/code/<id>.py`），digest 链路直接读文件。 */
function sourceCode(item: { codePath: string }): string {
  return readFileSync(path.join(REPO, "dist", item.codePath), "utf-8");
}

const NORMAL_CODE = [
  "from ggcore.plot import ggplot, aes, geom_point",
  "from ggio.frame import to_column_table",
  "",
  'DATA = to_column_table({"x": [1.0, 2.0], "y": [2.0, 1.0]})',
  "",
  "def build():",
  '    return ggplot(DATA, aes(x="x", y="y")) + geom_point()',
  "",
].join("\n");

const LOOP_CODE = "while True:\n    pass\n";

interface Stats {
  state: string;
  isolated: boolean;
  metrics: {
    bootMs: number | null;
    lastRunMs: number | null;
    lastRecovery: {
      path: "interrupt" | "watchdog";
      triggerMs: number;
      recoveredMs: number;
      rebuildMs?: number;
    } | null;
  };
}

async function stats(page: Page): Promise<Stats> {
  return page.evaluate(() => {
    const api = (window as unknown as { GG4PY_WASM?: { stats(): Stats } }).GG4PY_WASM;
    if (!api) throw new Error("window.GG4PY_WASM 未安装");
    return api.stats();
  });
}

async function openCase(page: Page, id: string): Promise<void> {
  await page.goto(`/?case=${id}`, { waitUntil: "networkidle" });
  await expect(page.locator("#detail")).toHaveAttribute("open", "");
  await expect(page.locator("#d-chart")).toHaveAttribute("data-render", "ok");
}

async function enterEdit(page: Page): Promise<void> {
  await page.locator("#d-edit").click();
  await expect(page.locator("#d-cm .cm-editor")).toBeVisible();
}

/** 通过 CodeMirror 的 DOM 输入（真实键入路径，不是直接改 state）。 */
async function setCode(page: Page, text: string): Promise<void> {
  await page.locator("#d-cm .cm-content").click();
  await page.keyboard.press("Control+A");
  await page.keyboard.insertText(text);
  await page.waitForTimeout(80);
}

async function waitForState(page: Page, states: string[], timeout = 90_000): Promise<Stats> {
  const handle = await page.waitForFunction(
    (wanted: string[]) => {
      const api = (window as unknown as { GG4PY_WASM?: { stats(): { state: string } } }).GG4PY_WASM;
      if (!api) return false;
      return wanted.includes(api.stats().state);
    },
    states,
    { timeout, polling: 100 },
  );
  await handle.dispose();
  return stats(page);
}

async function renderViaBridge(
  page: Page,
  id: string,
): Promise<{ ok: true; digest: string; bytes: number; nodes: number } | { ok: false; error: unknown }> {
  const source = byId.get(id);
  if (!source) throw new Error(`gallery.json 缺少 ${id}`);
  return page.evaluate(async ([code, exampleId]) => {
    const api = (
      window as unknown as {
        GG4PY_WASM?: {
          render(options: { code: string; exampleId?: string }): Promise<{
            digest: string;
            bytes: number;
            nodes: number;
          }>;
        };
      }
    ).GG4PY_WASM;
    if (!api) return { ok: false as const, error: "GG4PY_WASM 未安装" };
    try {
      const result = await api.render({ code, exampleId });
      return { ok: true as const, digest: result.digest, bytes: result.bytes, nodes: result.nodes };
    } catch (error) {
      return { ok: false as const, error };
    }
  }, [sourceCode(source), id]);
}

test.describe("编辑器 · 运行时", () => {
  test("9 例 IR digest 与内核 CPython 一致", async ({ page }) => {
    await openCase(page, CASE);
    expect(DIGESTS.cases).toHaveLength(9);

    for (const expected of DIGESTS.cases) {
      const result = await renderViaBridge(page, expected.id);
      expect(result.ok, `${expected.id} 运行失败：${JSON.stringify(result)}`).toBe(true);
      if (!result.ok) continue;
      expect(result.digest, `${expected.id} digest`).toBe(expected.digest);
      expect(result.bytes, `${expected.id} IR 字节`).toBe(expected.bytes);
      expect(result.nodes, `${expected.id} 节点数`).toBe(expected.nodes);
    }
  });

  test("大数据集经浏览器真实 XHR 按需拉取（remote_smoke）", async ({ page }) => {
    await openCase(page, CASE);
    const smoke = DIGESTS.remote_smoke;
    expect(smoke, "editor-digests.json 缺少 remote_smoke").toBeTruthy();
    if (!smoke) return;
    const result = await page.evaluate(async (code) => {
      const api = (
        window as unknown as {
          GG4PY_WASM?: {
            render(options: { code: string; exampleId?: string }): Promise<{
              digest: string;
              bytes: number;
              nodes: number;
            }>;
          };
        }
      ).GG4PY_WASM;
      if (!api) return { ok: false as const, error: "GG4PY_WASM 未安装" };
      try {
        const rendered = await api.render({ code, exampleId: "dataset-remote-midwest" });
        return { ok: true as const, ...rendered };
      } catch (error) {
        return { ok: false as const, error };
      }
    }, smoke.source);
    expect(result.ok, `remote_smoke 运行失败：${JSON.stringify(result)}`).toBe(true);
    if (!result.ok) return;
    expect(result.digest, "midwest 远端拉取后的 IR digest").toBe(smoke.digest);
    expect(result.bytes, "midwest IR 字节").toBe(smoke.bytes);
    expect(result.nodes, "midwest 节点数").toBe(smoke.nodes);
  });

  test("UI 运行：状态机到 ok，图与 IR 同尺寸", async ({ page }) => {
    await openCase(page, CASE);
    await enterEdit(page);
    await setCode(page, NORMAL_CODE);
    await page.locator("#d-run").click();
    const done = await waitForState(page, ["ok", "error"]);
    expect(done.state).toBe("ok");
    await expect(page.locator("#d-code-status")).toContainText("运行完成");
    await expect(page.locator("#d-chart")).toHaveAttribute("data-run", "ok");
    // 这段代码没写 size，走 run_script 的 DEFAULT_SIZE（5.0×3.5 in = 360×252 pt）；
    // 全站 1 pt = 1 px，所以 SVG 的 width/height 就是 360/252。
    await expect(page.locator("#d-chart svg.gg-svg")).toHaveAttribute("width", "360");
    await expect(page.locator("#d-chart svg.gg-svg")).toHaveAttribute("height", "252");
    await expect(page.locator("#d-chart")).toHaveAttribute("data-size", "360x252");
  });
});

test.describe("编辑器 · 超时恢复", () => {
  test("COOP/COEP：死循环 1 s 中断，恢复 ≤ 3 s", async ({ page }) => {
    await openCase(page, CASE);
    await enterEdit(page);
    await setCode(page, LOOP_CODE);
    await page.locator("#d-run").click();

    await expect
      .poll(async () => (await stats(page)).metrics.lastRecovery, {
        timeout: 20_000,
        intervals: [100],
      })
      .not.toBeNull();
    const after = await stats(page);
    expect(after.isolated).toBe(true);
    expect(after.metrics.lastRecovery?.path).toBe("interrupt");
    // 验收口径：interrupt 生效后页面可用的时间 ≤ 3 s（实测约 1 s）。
    expect(after.metrics.lastRecovery?.recoveredMs ?? Infinity).toBeLessThanOrEqual(3000);
    expect(after.state).toBe("timeout");
    await expect(page.locator("#d-code-status")).toContainText("超时");
    // 页面没有卡死：同一 worker 接着跑一段正常代码。
    await setCode(page, NORMAL_CODE);
    await page.locator("#d-run").click();
    const rerun = await waitForState(page, ["ok", "error"]);
    expect(rerun.state).toBe("ok");
  });
});

test.describe("编辑器 · 无隔离头（terminate 兜底）", () => {
  // 由 `GALLERY_TEST_PORT` 派生，保证与主服务的端口不撞。
  const PORT = Number(process.env.GALLERY_TEST_PORT ?? 8300) + 100;
  const ORIGIN = `http://127.0.0.1:${PORT}`;
  let server: ChildProcess | null = null;

  test.beforeAll(async () => {
    server = spawn(
      process.env.GALLERY_PYTHON ?? "python",
      ["src/build/serve.py", "--port", String(PORT), "--no-isolation"],
      { cwd: REPO, env: { ...process.env, GALLERY_QUIET: "1" }, stdio: "ignore" },
    );
    const started = Date.now();
    for (;;) {
      try {
        const response = await fetch(`${ORIGIN}/`);
        if (response.ok) break;
      } catch {
        /* 还没起来 */
      }
      if (Date.now() - started > 20_000) throw new Error("no-isolation 服务没有起来");
      await new Promise((resolve) => setTimeout(resolve, 200));
    }
  });

  test.afterAll(async () => {
    server?.kill("SIGTERM");
    server = null;
  });

  test("8 s watchdog → terminate → 重建后可继续运行", async ({ browser }) => {
    const page = await browser.newPage();
    await page.goto(`${ORIGIN}/?case=${CASE}`, { waitUntil: "networkidle" });
    await expect(page.locator("#d-chart")).toHaveAttribute("data-render", "ok");
    expect(await page.evaluate(() => crossOriginIsolated)).toBe(false);

    await enterEdit(page);
    await setCode(page, LOOP_CODE);
    await page.locator("#d-run").click();

    await expect
      .poll(async () => (await stats(page)).metrics.lastRecovery, {
        timeout: 30_000,
        intervals: [200],
      })
      .not.toBeNull();
    const after = await stats(page);
    expect(after.metrics.lastRecovery?.path).toBe("watchdog");
    expect(after.metrics.lastRecovery?.triggerMs ?? 0).toBeGreaterThanOrEqual(7500);

    // 重建完成后页面可继续运行（重建耗时另行记录在 rebuildMs）。
    await setCode(page, NORMAL_CODE);
    await page.locator("#d-run").click();
    const rerun = await waitForState(page, ["ok", "error"], 90_000);
    expect(rerun.state).toBe("ok");
    expect(rerun.metrics.lastRecovery?.rebuildMs ?? Infinity).toBeGreaterThan(0);
    await page.close();
  });
});

test.describe("编辑器 · 错误面", () => {
  const cases = [
    {
      name: "除零",
      code: [
        "from ggcore.plot import ggplot, aes, geom_point",
        "from ggio.frame import to_column_table",
        'DATA = to_column_table({"x": [1.0], "y": [2.0]})',
        "def build():",
        "    return 1 / 0",
        "",
      ].join("\n"),
      message: "ZeroDivisionError",
      line: "第 5 行",
      trace: "line 5",
    },
    {
      name: "语法错误",
      code: "def build(:\n    return None\n",
      message: "SyntaxError",
      line: "第 1 行",
      trace: "SyntaxError",
    },
    {
      name: "import skia",
      code: "import skia\n",
      message: "ModuleNotFoundError",
      line: "第 1 行",
      trace: "skia",
    },
    {
      name: "没有 build()",
      code: "x = 1\n",
      message: "没有出图",
      line: "",
      trace: "没有出图",
    },
  ];

  test("语法 / 1÷0 / import skia / 无 build() / 空代码", async ({ page }) => {
    await openCase(page, CASE);
    await enterEdit(page);

    for (const item of cases) {
      await setCode(page, item.code);
      await page.locator("#d-run").click();
      await expect(page.locator("#d-run-error")).toBeVisible({ timeout: 60_000 });
      await expect(page.locator("#d-run-message")).toContainText(item.message);
      if (item.line) await expect(page.locator("#d-run-line")).toContainText(item.line);
      await expect(page.locator("#d-run-trace")).toContainText(item.trace);
      // 上一次成功的图必须保留（技术方案 §10.3：错误不白屏）。
      await expect(page.locator("#d-chart svg.gg-svg")).toHaveCount(1);
    }

    // 空代码：前端直接拦下，不启动 worker。
    await setCode(page, "   \n");
    await page.locator("#d-run").click();
    await expect(page.locator("#d-run-error")).toBeVisible();
    await expect(page.locator("#d-run-message")).toContainText("不能为空");
    await expect(page.locator("#d-chart svg.gg-svg")).toHaveCount(1);
  });
});

test.describe("编辑器 · 持久化", () => {
  test("保存 → 刷新 → 恢复默认", async ({ page }) => {
    await openCase(page, CASE);
    const original = (await page.locator("#d-code").textContent())?.trim() ?? "";
    expect(original.length).toBeGreaterThan(0);

    await enterEdit(page);
    await setCode(page, NORMAL_CODE);
    await page.locator("#d-save").click();
    // 保存后有「已修改」徽标，且只读视图换成新代码。
    await expect(page.locator("#d-code-badge")).toBeVisible();
    await expect(page.locator("#d-code")).toContainText("to_column_table");

    await page.reload({ waitUntil: "networkidle" });
    await expect(page.locator("#detail")).toHaveAttribute("open", "");
    await enterEdit(page);
    await expect(page.locator("#d-cm .cm-content")).toContainText("to_column_table");

    // 恢复默认：本地修改清空，只读视图回到内核产线的原文。
    await page.locator("#d-reset").click();
    await page.locator("#d-cancel").click();
    await expect(page.locator("#d-code")).toHaveText(original);
    await expect(page.locator("#d-code-badge")).toBeHidden();
    const stored = await page.evaluate(() => localStorage.getItem("gg4py.gallery.edits.v1"));
    expect(stored === null || !stored.includes(CASE)).toBe(true);
  });
});
