import { defineConfig, devices } from "@playwright/test";

/**
 * Stage 1 的站点点测：9 个视口、532 卡、筛选/搜索/深链、zh/en、截图基线。
 *
 * 服务由 `src/build/serve.py` 提供（COOP/COEP + br 回放，与生产口径一致）；
 * 端口固定，方便失败时手动打开复现。
 */
export default defineConfig({
  testDir: ".",
  testMatch: "*.spec.ts",
  outputDir: "../test-results",
  snapshotPathTemplate: "./__screenshots__/{arg}{ext}",
  timeout: 90_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:8321",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    // 站点主语言是中文；用 en-US 的浏览器会让「默认语言」测试变成英文基线。
    locale: "zh-CN",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "python ../src/build/serve.py --port 8321",
    url: "http://127.0.0.1:8321/",
    reuseExistingServer: true,
    timeout: 60_000,
    env: { GALLERY_QUIET: "1" },
  },
});
