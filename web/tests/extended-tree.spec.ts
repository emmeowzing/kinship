import { expect, test } from '@playwright/test';

test('Extended tree is shareable and does not change the default core graph', async ({ page }) => {
  await page.goto('/');
  const views = page.getByRole('group', { name: 'Tree view' });
  const core = views.getByRole('link', { name: 'Whole tree' });
  const extended = views.getByRole('link', { name: 'Extended tree' });
  await expect(core).toHaveAttribute('aria-current', 'true');
  const title = page.getByTestId('tree-map');
  const count = Number((await title.getAttribute('aria-label'))?.match(/showing (\d+) people/)?.[1]);
  expect(count).toBeGreaterThan(0);
  await extended.click();
  await expect(page).toHaveURL(/scope=extended/);
  await expect(extended).toHaveAttribute('aria-current', 'true');
  await expect(title).toHaveAttribute('aria-label', new RegExp(`showing ${count + 2} people`));
  await page.reload();
  await expect(extended).toHaveAttribute('aria-current', 'true');
  await core.click();
  await expect(title).toHaveAttribute('aria-label', new RegExp(`showing ${count} people`));
});
