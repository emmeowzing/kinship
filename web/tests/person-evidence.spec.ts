import { expect, test } from '@playwright/test';

test('Oliver’s grouped places, inline source chip and external follow-up locators are usable', async ({ page }) => {
  await page.goto('/#view=tree&person=oliver-graves-allis&scope=all&details=1');
  const details = page.getByRole('complementary', { name: 'Person details' });
  const ny = details.getByRole('region', { name: 'Places in the records' }).getByRole('group', { name: 'New York' });
  await expect(ny.getByRole('listitem')).toHaveText(['Gorham, Ontario County', 'Hopewell, Ontario County', 'Hartland', 'Kendall']);
  const inline = details.getByRole('paragraph').filter({ hasText: 'lists Oliver among' }).getByRole('link', { name: 'View source S22', exact: true }).first();
  const standalone = details.locator('.source-chips').getByRole('link', { name: /^View source (?!S22$)/ }).first();
  await expect(inline).toHaveClass('source-chip');
  await expect(inline).toHaveAttribute('href', /anchor=source-S22$/);
  await expect(details.locator('.source-chips').getByRole('link', { name: 'View source S22', exact: true })).toHaveCount(0);
  await expect(standalone).toBeVisible();
  for (const property of ['font-size', 'background-color', 'border-radius']) {
    await expect(inline).toHaveCSS(property, await standalone.evaluate((el, p) => getComputedStyle(el).getPropertyValue(p), property));
  }
  await expect(details.getByRole('link', { name: /Ontario County partition index/ })).toHaveAttribute('href', /ontariocountyny\.gov.*#page=18$/);
  await expect(details.getByRole('link', { name: 'DAR Bible index' })).toHaveAttribute('href', 'https://www.dar.org/grs/bibleindex');
  await inline.click();
  await expect(page).toHaveURL(/anchor=source-S22/);
});

test('another profile keeps its state and literal overseas place in distinct groups', async ({ page }) => {
  await page.goto('/#view=tree&person=sarah-collier&scope=all&details=1');
  const places = page.getByRole('region', { name: 'Places in the records' });
  await expect(places.getByRole('group', { name: 'New York' }).getByRole('listitem')).toHaveText(['Carlton, Orleans County']);
  await expect(places.getByRole('group', { name: 'Other recorded places' }).getByRole('listitem')).toHaveText(['Wroughton, Wiltshire, England']);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(await page.evaluate(() => innerWidth));
});
