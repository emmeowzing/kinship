import { expect, test } from '@playwright/test';

test('Sarah’s death has one card, its old permalink still works, and the conflicting birth range remains', async ({ page }) => {
  await page.goto('/#view=timeline&person=sarah-collier&scope=all&q=Sarah+Collier&event=lifespan%3Asarah-collier%3Adeath_year');
  const card = page.locator('.history-event.selected-event');
  await expect(card).toHaveCount(1);
  await expect(card).toContainText('Death at Carlton, New York');
  await expect(page.locator('.history-event').filter({ hasText: 'Death at Carlton, New York' })).toHaveCount(1);
  await card.getByText('Additional source observations (1)').click();
  await expect(card).toContainText('Death year in the lifespan register.');
  await expect(card.locator('.source-chips a').filter({ hasText: 'S75' })).toHaveCount(1);
  await expect(card.locator('.source-chips a').filter({ hasText: 'S74' })).toHaveCount(1);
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

test('Bonnie’s dated death keeps its older lifespan permalink and year summary as evidence', async ({ page }) => {
  await page.goto('/#view=timeline&person=bonnie&scope=all&q=Bonnie+Fackler+Stremich&event=lifespan%3Abonnie%3Adeath_year');
  const card = page.locator('.history-event.selected-event');
  await expect(card).toHaveCount(1);
  await expect(card).toContainText('Died at age 75.');
  await expect(card).toContainText('2026-10-15');
  await expect(page.locator('[id="event-lifespan:bonnie:death_year"]')).toHaveCount(0);
  await card.getByText('Additional source observations (1)').click();
  await expect(card).toContainText('Death year in the lifespan register.');
});

test('relationship-only obituary notes are absent from the family and individual timelines', async ({ page }) => {
  await page.goto('/#view=timeline&person=ivan-barry&scope=all&q=Ivan+Hugh+Barry');
  await expect(page.locator('.history-event').filter({ hasText: 'Yates Center Cemetery' })).toHaveCount(1);
  await expect(page.getByText('Predeceased daughter Janet.', { exact: true })).toHaveCount(0);
  await page.goto('/#view=tree&person=ivan-barry&tab=timeline&scope=all&details=1');
  await expect(page.locator('.timeline').getByText(/Cemetery transcription lists burial/)).toBeVisible();
  await expect(page.getByText('Predeceased daughter Janet.', { exact: true })).toHaveCount(0);
});

test('individual timeline orders oldest to newest with undated last, but family history stays newest first', async ({ page }) => {
  await page.goto('/#view=tree&person=bonnie&tab=timeline&scope=all&details=1');
  await expect(page.locator('.timeline > li > time')).toHaveText(['1950-12-28', '2026-10-15', 'Date not stated']);
  await page.goto('/#view=tree&person=john-fackler&tab=timeline&scope=all&details=1');
  await expect(page.locator('.timeline > li > time').first()).toHaveText('1915');
  await expect(page.locator('.timeline > li > time').last()).toHaveText('Date not stated');
  await page.goto('/#view=timeline&person=bonnie&scope=all&q=Bonnie+Fackler+Stremich');
  await expect(page.locator('.history-events .history-event-meta > span').first()).toHaveText('2026-10-15');
});

test('Janet’s obituary relationship note remains evidence under her dated death card', async ({ page }) => {
  await page.goto('/#view=timeline&person=janet-barry&scope=all&event=timeline%3Ajanet-barry%3A3');
  const card = page.locator('.history-event.selected-event');
  await expect(card).toHaveCount(1);
  await expect(card).toContainText('Died at age 86.');
  await expect(card).toContainText('2021-08-01');
  await expect(page.locator('[id="event-timeline:janet-barry:3"]')).toHaveCount(0);
  await card.getByText(/Additional source observations/).click();
  const evidence = card.locator('article > details.event-evidence').filter({ has: page.getByText(/Additional source observations/) });
  await expect(evidence.getByText('Her first husband Earl predeceased her; the obituary names their son Jim Doyle.', { exact: true })).toBeVisible();
  await expect(evidence).toContainText('Source note, not a life event');
});
