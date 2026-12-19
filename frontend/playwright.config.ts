// SDD-ST-POR-01 and SDD-ST-SET-01: the acceptance flows in Chromium (Chrome, Edge), Firefox and
// WebKit (Safari) at 1280 × 720. Run against a running app: `make up`, then `pnpm e2e`.
// Staging: E2E_BASE_URL=https://jester.<ip>.sslip.io E2E_API_URL=https://jester.<ip>.sslip.io pnpm e2e
import { defineConfig, devices } from "@playwright/test";

const viewport = { width: 1280, height: 720 };
const chromiumPath = process.env.PW_CHROMIUM_PATH; // e.g. a system Chrome when downloads are blocked

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1, // the tests share the demo data and reset it
  retries: process.env.CI ? 1 : 0,
  timeout: 60_000,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:3000",
    viewport,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        viewport,
        launchOptions: chromiumPath ? { executablePath: chromiumPath } : {},
      },
    },
    { name: "firefox", use: { ...devices["Desktop Firefox"], viewport } },
    { name: "webkit", use: { ...devices["Desktop Safari"], viewport } },
  ],
});
