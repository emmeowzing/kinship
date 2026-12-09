import { expect, test } from '@playwright/test';

test('Lucius Allis shows the repeated narrative once, including its original qualifier and S22', async ({ page }) => {
  await page.goto('/#view=tree&person=lucius-allis-1737&tab=overview&scope=all&details=1');
  const overview = page.getByRole('tabpanel', { name: 'Overview' });
  await expect(overview.getByText(/Compiled father of Elijah Allis/)).toHaveCount(1);
  await expect(overview.getByText(/the family link to Thomas remains provisional/)).toBeVisible();
  await expect(overview.getByRole('heading', { name: 'About these dates' })).toHaveCount(0);
  await expect(overview.getByRole('link', { name: 'View source S22', exact: true })).toHaveCount(1);
});

test('a distinct date explanation stays visible with its uncertainties and citations', async ({ page }) => {
  await page.goto('/#view=tree&person=sarah-collier&tab=overview&scope=all&details=1');
  const overview = page.getByRole('tabpanel', { name: 'Overview' });
  await expect(overview.getByRole('heading', { name: 'The recorded story' })).toBeVisible();
  await expect(overview.getByRole('heading', { name: 'About these dates' })).toBeVisible();
  await expect(overview.getByText(/Cemetery gives April 3, 1847; 1900 census transcription gives April 1846/)).toBeVisible();
  await expect(overview.getByRole('link', { name: 'View source S74', exact: true }).last()).toBeVisible();
});
