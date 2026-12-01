import { defineConfig, devices } from "@playwright/test";

/**
 * 站点与编辑器的 Playwright 配置。
 *
 * 服务由 `src/build/serve.py` 提供（COOP/COEP + br 回放，与生产口径一致）。
 *
 * **端口随机**：共享工作区里多个任务会同时跑 `pixi run check`，固定端口 +
 * `reuseExistingServer: true` 会复用到别人旧 `dist/` 的服务（Stage 2 在共享
 * 工作区踩过：深链拿到的是另一份 gallery.json）。这里每次启动都选一个空闲
 * 端口、禁止复用，两次并行任务互不污染。
 */

function hash(text: string): number {
  let value = 0;
  for (const ch of text) value = (value * 31 + ch.charCodeAt(0)) >>> 0;
  return value;
}

// 端口必须**确定性**：Playwright 的 worker 进程会重新加载配置，`Math.random()`
// 会让 baseURL 与 webServer 落在不同端口。用仓库路径的哈希，同一 checkout 稳定、
// 不同任务的工作区互不相同。
const PORT = Number(process.env.GALLERY_TEST_PORT ?? 8300 + (hash(process.cwd()) % 600));

export default defineConfig({
  testDir: ".",
  testMatch: "*.spec.ts",
  outputDir: "../test-results",
  snapshotPathTemplate: "./__screenshots__/{arg}{ext}",
  timeout: 120_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    // 站点主语言是中文；用 en-US 的浏览器会让「默认语言」测试变成英文基线。
    locale: "zh-CN",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: `python ../src/build/serve.py --port ${PORT}`,
    url: `http://127.0.0.1:${PORT}/`,
    reuseExistingServer: false,
    timeout: 60_000,
    env: { GALLERY_QUIET: "1" },
  },
});
