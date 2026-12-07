import { expect, test } from '@playwright/test';

test('Sarah’s death has one card, its old permalink still works, and the conflicting birth range remains', async ({ page }) => {
  await page.goto('/#view=timeline&person=sarah-collier&scope=all&q=Sarah+Collier&event=lifespan%3Asarah-collier%3Adeath_year');
  const card = page.locator('.history-event.selected-event');
  await expect(card).toHaveCount(1);
  await expect(card).toContainText('Death at Carlton, New York');
  await expect(page.locator('.history-event').filter({ hasText: 'Death at Carlton, New York' })).toHaveCount(1);
  await card.getByText('Additional source observations (1)').click();
  await expect(card).toContainText('Death year in the lifespan register.');
  await expect(card.locator('.event-evidence').getByRole('link', { name: 'S75', exact: true }).first()).toBeVisible();
  await expect(page.getByText('Birth year range in the lifespan register.', { exact: true })).toBeVisible();
  await expect(page.getByText('This observation is not available in the current timeline view.')).toHaveCount(0);
});
