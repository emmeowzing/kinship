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

test('Pearl’s former recollection permalink opens evidence on the 1950 census card', async ({ page }) => {
  await page.goto('/#view=timeline&person=pearl-allis&scope=all&q=Pearl+Allis&event=timeline%3Apearl-allis%3A4');
  const card = page.locator('.history-event.selected-event');
  await expect(card).toHaveCount(1);
  await expect(card).toContainText('Recorded in the 1950 Albion farm household');
  await card.getByText('Additional source observations (1)').click();
  await expect(card.locator('.event-evidence').filter({ has: page.getByText('Additional source observations (1)', { exact: true }) })).toContainText('Source note, not a life event');
  await expect(card.locator('.event-evidence').filter({ has: page.getByText('Additional source observations (1)', { exact: true }) })).toContainText('Recollection documented December 5, 2026');
  await expect(page.locator('.history-event').filter({ hasText: 'Family testimony corroborates' })).toHaveCount(1);
});
