import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  retries: 0,
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL || "http://127.0.0.1:15173",
    channel: "msedge",
    headless: true,
    viewport: { width: 1440, height: 900 },
    trace: "off",
  },
});
