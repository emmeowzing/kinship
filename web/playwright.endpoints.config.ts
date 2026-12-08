import { defineConfig } from '@playwright/test';

const environment = { ...process.env };
const localChromium = environment.PUPPETEER_EXECUTABLE_PATH;
export default defineConfig({
  testDir: './tests/public-endpoints',
  testMatch: '*.spec.ts',
  workers: 2,
  timeout: 120_000,
  retries: 0,
  reporter: [['list']],
  outputDir: 'test-results/endpoints',
  use: {
    baseURL: 'http://127.0.0.1:4174',
    viewport: { width: 1440, height: 950 },
    screenshot: "only-on-failure",
  },
  projects: localChromium ? [
    { name: 'local-chromium-smoke', use: { browserName: 'chromium', launchOptions: { executablePath: localChromium } } },
  ] : [
    { name: 'chrome', use: { browserName: 'chromium', channel: 'chrome' } },
    { name: 'firefox', use: { browserName: 'firefox' } },
  ],
  // A plain static server returns a real 404 for unknown paths instead of Vite's SPA fallback.
  webServer: {
    command: 'python -m http.server 4174 --bind 127.0.0.1 --directory dist',
    url: 'http://127.0.0.1:4174/',
    reuseExistingServer: false,
  },
});
