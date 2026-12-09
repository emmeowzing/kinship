import { defineConfig, devices } from '@playwright/test';

const environment = { ...process.env };
const localChromium = environment.PUPPETEER_EXECUTABLE_PATH;
const phone = { width: 390, height: 844 };
const desktop = { width: 1440, height: 950 };
const chromePhone = { ...devices['Pixel 7'], defaultBrowserType: 'chromium' as const, viewport: phone };
export default defineConfig({
  testDir: './tests/public-endpoints',
  testMatch: '*.spec.ts',
  workers: localChromium ? 1 : 2,
  timeout: 120_000,
  retries: 0,
  reporter: [['list']],
  outputDir: 'test-results/endpoints',
  use: {
    baseURL: 'http://127.0.0.1:4174',
    screenshot: "only-on-failure",
  },
  projects: localChromium ? [
    { name: 'local-chromium-desktop', use: { browserName: 'chromium', viewport: desktop, launchOptions: { executablePath: localChromium } } },
    { name: 'local-chromium-phone', use: { ...chromePhone, browserName: 'chromium', launchOptions: { executablePath: localChromium } } },
  ] : [
    { name: 'chrome-desktop', use: { browserName: 'chromium', channel: 'chrome', viewport: desktop } },
    { name: 'chrome-phone', use: { ...chromePhone, browserName: 'chromium', channel: 'chrome' } },
    { name: 'firefox-desktop', use: { browserName: 'firefox', viewport: desktop } },
    { name: 'firefox-phone', use: { browserName: 'firefox', viewport: phone } },
  ],
  // A plain static server returns a real 404 for unknown paths instead of Vite's SPA fallback.
  webServer: {
    command: 'python -m http.server 4174 --bind 127.0.0.1 --directory dist',
    url: 'http://127.0.0.1:4174/',
    reuseExistingServer: false,
  },
});
