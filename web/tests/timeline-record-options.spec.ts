import { expect, test } from '@playwright/test';

test('timeline display options are independent and original scans load only when opened', async ({ page }) => {
  const scan = /\/nara-1950-ny-orleans-37-6-john-doyle\.jpg$/;
  const requests: string[] = [];
  await page.route(scan, route => {
    requests.push(route.request().url());
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('/#view=timeline&scope=all&event=timeline%3Afrances-e-doyle%3A2');
  const card = page.locator('.history-event').filter({ hasText: '147 McKinstry' }).first();
  await expect(card).toBeVisible();
  await expect(card.locator('.timeline-originals')).toHaveCount(0);
  const toolbar = page.getByRole('group', { name: 'Show on timeline' });
  await toolbar.getByRole('checkbox', { name: 'Related people' }).uncheck();
  await expect(card.locator('.history-related')).toHaveCount(0);
  await toolbar.getByRole('checkbox', { name: 'Detailed view' }).check();
  await expect(card.locator('.timeline-originals img')).toHaveCount(0);
  expect(requests).toEqual([]);
  await card.getByText('Original records', { exact: true }).click();
  await expect(card.locator('.timeline-originals img').first()).toHaveAttribute('src',
    /https:\/\/raw\.githubusercontent\.com\/lavenvale\/kinship\/[a-f0-9]{40}\//);
  await expect(card.getByRole('link', { name: 'Source notes (S06)', exact: true })).toBeVisible();
  await expect.poll(() => requests.length).toBe(1);
});
