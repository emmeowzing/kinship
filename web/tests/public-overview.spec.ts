import { expect, test } from '@playwright/test';

const origin = 'https://kinship.lavenvale.com';

test.describe('public search overview without JavaScript', () => {
  test.use({ javaScriptEnabled: false });

  test('the overview is readable and advertises only its generic canonical URL', async ({ page }) => {
    const response = await page.goto('/about/');
    expect(response?.status()).toBe(200);
    await expect(page).toHaveTitle('About Kinship | Lavenvale');
    await expect(page.getByRole('heading', { name: 'About Kinship' })).toBeVisible();
    await expect(page.getByRole('main')).toContainText('original records and citations');
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', origin + '/about/');
    await expect(page.locator('meta[property="og:url"]')).toHaveAttribute('content', origin + '/about/');
    await expect(page.getByRole('link', { name: 'Open the interactive archive' })).toHaveAttribute('href', '../');
    await expect(page.locator('meta[name="robots"][content*="noindex"]')).toHaveCount(0);
    await expect(page.locator('a[href*="person="], a[href*="event="], a[href*="doc="], a[href^="/data/"]')).toHaveCount(0);
  });

  test('the archive has generic fallback content and is never an indexable profile entry', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Kinship', exact: true })).toBeVisible();
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'noindex, follow');
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', origin + '/');
    await expect(page.getByRole('link', { name: 'About the Kinship project' })).toHaveAttribute('href', './about/');
  });
});

test('search directives publish only the generic public overview and keep AI crawler exclusions', async ({ request }) => {
  const robots = await request.get('/robots.txt');
  const sitemap = await request.get('/sitemap.xml');
  expect(robots.ok()).toBe(true);
  expect(sitemap.ok()).toBe(true);
  const text = await robots.text();
  expect(text).toMatch(/User-agent: \*\nDisallow: \/data\//);
  expect(text).toContain(`Sitemap: ${origin}/sitemap.xml`);
  const botRules = text.split(/\r?\n\r?\n/).find(group => group.includes('User-agent: GPTBot'));
  expect(botRules).toContain('User-agent: OAI-SearchBot');
  expect(botRules).toContain('User-agent: ClaudeBot');
  expect(botRules).toContain('User-agent: Google-Extended');
  expect(botRules?.trim()).toMatch(/Disallow: \/$/);
  const locations = [...(await sitemap.text()).matchAll(/<loc>([^<]+)<\/loc>/g)].map(match => match[1]);
  expect(locations).toEqual([origin + '/about/']);
});
