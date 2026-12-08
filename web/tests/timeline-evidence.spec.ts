import { expect, test } from '@playwright/test';

test('Bonnie’s exact death card lists the obituary once and labels Pearl’s notice as context only', async ({ page }) => {
  await page.goto('/#view=timeline&person=bonnie&scope=all&event=timeline%3Abonnie%3A1');
  const card = page.locator('.history-event.selected-event');
  await expect(card).toContainText('Died at age 75.');
  await card.getByText('Additional source observations (1)').click();
  await expect(card.locator('.source-chips a').filter({ hasText: 'S09' })).toHaveCount(1);
  await expect(card.locator('.source-chips a').filter({ hasText: 'S11' })).toHaveCount(1);
  await expect(card.getByRole('link', { name: 'S11: Family context only' })).toBeVisible();
  await page.getByRole('checkbox', { name: 'Detailed view' }).check();
  for (const disclosure of await card.getByText('Original records', { exact: true }).all()) await disclosure.click();
  await expect(card.getByRole('region', { name: 'Original record S09' })).toHaveCount(1);
  await expect(card.getByRole('region', { name: 'Original record S11' })).toHaveCount(1);
});

test('the individual timeline shares citation deduplication and keeps distinct additional evidence', async ({ page }) => {
  await page.goto('/#view=tree&person=sarah-collier&tab=timeline&scope=all&details=1');
  const card = page.locator('.timeline > li').filter({ hasText: 'Death at Carlton, New York' });
  await card.getByText('Additional source observations (1)').click();
  await expect(card.locator('.source-chips a').filter({ hasText: 'S75' })).toHaveCount(1);
  await expect(card.locator('.source-chips a').filter({ hasText: 'S74' })).toHaveCount(1);
});
