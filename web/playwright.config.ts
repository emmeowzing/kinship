import { defineConfig, devices } from '@playwright/test';

// Keep environment ownership here; tests receive explicit baseURL and browser settings.
const environment = { ...process.env };
export default defineConfig({
  testDir: './tests', testIgnore: '**/public-endpoints/**', testMatch: '**/*.spec.ts', workers: 1, retries: 0,
  reporter: [['list']],
  use: { baseURL: 'http://127.0.0.1:4173', trace: 'retain-on-failure', screenshot: 'only-on-failure',
    launchOptions: environment.PUPPETEER_EXECUTABLE_PATH ? { executablePath: environment.PUPPETEER_EXECUTABLE_PATH } : {} },
  projects: [{ name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1536, height: 960 } } },
    { name: 'mobile', use: { ...devices['iPhone 13'], defaultBrowserType: 'chromium' } }],
  webServer: { command: 'npm run preview -- --port 4173 --strictPort', url: 'http://127.0.0.1:4173', reuseExistingServer: !environment.CI },
});
