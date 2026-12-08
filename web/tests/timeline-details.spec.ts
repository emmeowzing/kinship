import { expect, test } from '@playwright/test';

test('historical census details are cited on both timeline views', async ({ page }) => {
  const timeline = new URLSearchParams({ view: 'timeline', scope: 'all', event: 'timeline:frances-e-doyle:2' });
  await page.goto(`/#${timeline}`);
  const event = page.locator('[id="event-timeline:frances-e-doyle:2"]');
  await expect(event).toHaveClass(/selected-event/);
  await expect(event).toContainText('147 McKinstry, Albion, Orleans County, New York');
  await expect(event).toContainText('sheet 10, line 7; dwelling 84');
  await expect(event.getByRole('link', { name: 'Jay B. Doyle', exact: true })).toHaveAttribute('href', /person=jay-doyle/);
  await expect(event.getByRole('link', { name: 'John Martin Doyle', exact: true })).toHaveAttribute('href', /person=john-m-doyle/);
  const citationDetails = event.locator('.event-evidence');
  const scanLink = citationDetails.locator('a[href$="nara-1950-ny-orleans-37-6-john-doyle.jpg"]');
  await expect(scanLink).toHaveCount(0);
  await event.getByText('Source details', { exact: true }).click();
  await expect(event.getByRole('link', { name: 'Original scan' })).toHaveAttribute('href', /nara-1950-ny-orleans-37-6-john-doyle\.jpg$/);
  await event.getByRole('link', { name: 'View source S06', exact: true }).click();
  await expect(page.locator('#source-S06')).toContainText('John and Frances household');

  const person = new URLSearchParams({ view: 'tree', person: 'frances-e-doyle', tab: 'timeline', scope: 'all', details: '1' });
  await page.goto(`/#${person}`);
  const detail = page.getByRole('tabpanel', { name: 'Timeline' });
  await expect(detail).toContainText('147 McKinstry, Albion, Orleans County, New York');
  await expect(detail).toContainText('sheet 10, line 7; dwelling 84');
  await expect(detail.getByRole('link', { name: 'Jay B. Doyle', exact: true })).toBeVisible();
});
