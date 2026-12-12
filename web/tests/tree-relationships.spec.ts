import { expect, test } from '@playwright/test';

test('marriage line opens a stable, cited card by pointer and touch', async ({ page, isMobile }) => {
  await page.goto('/#view=tree&person=frederick-francis-blissett&scope=nearby&details=0');
  const plot = page.getByTestId('tree-map');
  await expect(plot).toHaveClass(/js-plotly-plot/);
  await expect(page.locator('.map-legend')).toContainText('Spouses / partners');
  await plot.scrollIntoViewIfNeeded();
  const xy = await plot.evaluate(element => {
    type Axis = { _offset: number; d2p: (v: number) => number };
    const chart = element as HTMLElement & { _fullLayout: { xaxis: Axis; yaxis: Axis };
      data: { customdata?: string[]; x: number[]; y: number[] }[] };
    const { xaxis, yaxis } = chart._fullLayout;
    const bounds = chart.getBoundingClientRect();
    const trace = chart.data.find(entry => entry.customdata?.includes('frederick-francis-blissett'))!;
    const a = trace.customdata!.indexOf('frederick-francis-blissett'), b = trace.customdata!.indexOf('sarah-collier');
    return { x: bounds.left + xaxis._offset + xaxis.d2p(0.68 * trace.x[a] + 0.32 * trace.x[b]),
      y: bounds.top + yaxis._offset + yaxis.d2p(trace.y[a]) };
  });
  const card = page.getByRole('region', { name: 'Relationship details' });
  if (isMobile) await page.touchscreen.tap(xy.x, xy.y);
  else {
    await page.clock.install();
    await page.clock.pauseAt(new Date(Date.now() + 1000));
    await page.mouse.move(xy.x, xy.y);
    await page.clock.runFor(45);
    await expect(card).toHaveCount(0);
    await page.mouse.move(2, 2);
    await page.clock.runFor(220);
    await expect(card).toHaveCount(0);
    await page.mouse.move(xy.x, xy.y);
    await page.clock.runFor(220);
    await page.clock.resume();
  }
  await expect(card).toContainText('Spouses');
  await expect(card).toContainText('Frederick Francis Blissett');
  await expect(card).toContainText('Sarah Collier Blissett');
  await expect(card).toContainText('transcription supported');
  if (!isMobile) {
    const more = card.getByRole('button', { name: 'Read more' });
    const initial = await card.boundingBox();
    await page.mouse.move(xy.x + 3, xy.y);
    await expect.poll(() => card.boundingBox()).toEqual(initial);
    await more.hover();
    // The pointer can leave the line and rest on the card without losing it.
    await expect(card).toBeVisible();
  }
  await card.getByRole('button', { name: 'Read more' }).click();
  await expect(card.getByRole('link', { name: 'View source S75' })).toHaveAttribute('href', /anchor=source-S75/);
  await card.getByRole('button', { name: 'Close relationship details' }).click();
  await expect(card).toHaveCount(0);
});

test('keyboard can browse and inspect a provisional relationship without hovering', async ({ page }) => {
  await page.goto('/#view=tree&person=tree-proband&scope=all');
  const trigger = page.getByRole('button', { name: 'Browse relationships' });
  await trigger.focus();
  await page.keyboard.press('Enter');
  const card = page.getByRole('region', { name: 'Relationship details' });
  const picker = card.getByRole('combobox', { name: 'Choose a relationship' });
  await expect(picker).toBeVisible();
  await expect(picker).toHaveValue('');
  await page.keyboard.press('Tab');
  await expect(card.getByRole('button', { name: 'Close relationship details' })).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(picker).toBeFocused();
  await picker.selectOption({ label: (await picker.locator('option').filter({ hasText: /Possible same person \(unresolved\)/ }).first().textContent())!.trim() });
  await expect(card).toContainText('Possible same person');
  await expect(card).toContainText('unresolved');
  await expect(picker).toBeFocused();
  await picker.press('Escape');
  await expect(card).toHaveCount(0);
  await expect(trigger).toBeFocused();
});

test('Ancestors has no floating People button and keeps a keyboard-accessible left tray control', async ({ page, isMobile }) => {
  await page.goto('/#view=tree&person=tree-proband&scope=ancestors');
  await expect(page.locator('.view-heading').getByRole('button', { name: 'People', exact: true })).toHaveCount(0);
  await expect(page.locator('.map-toolbar').getByRole('button', { name: 'People', exact: true })).toHaveCount(0);
  if (!isMobile) await page.getByRole('separator', { name: 'Resize people directory' }).press('Enter');
  const closed = page.getByRole('button', { name: 'Open people directory', exact: true });
  await expect(closed).toHaveAttribute('aria-controls', 'directory-tray');
  await expect(closed).toHaveAttribute('aria-expanded', 'false');
  await closed.press('Enter');
  await expect(page.getByRole('searchbox', { name: 'Search all people' })).toBeFocused();
  await expect(page.getByRole('separator', { name: 'Resize people directory' })).toBeVisible();
});

test('Timeline and Records keep directory access at the edge, not in the center heading', async ({ page, isMobile }) => {
  await page.goto('/#view=timeline');
  await expect(page.locator('.view-heading').getByRole('button', { name: 'People', exact: true })).toHaveCount(0);
  await expect(page.locator('.timeline-tools')).toHaveCount(0);
  if (!isMobile) await page.getByRole('separator', { name: 'Resize timeline index' }).press('Enter');
  await page.getByRole('button', { name: 'Open timeline index' }).press('Enter');
  await expect(page.getByRole('searchbox', { name: 'Search timeline' })).toBeFocused();
  await page.getByRole('link', { name: 'Records library', exact: true }).click();
  await expect(page.locator('.view-heading').getByRole('button', { name: 'Records', exact: true })).toHaveCount(0);
  await expect(page.getByRole('separator', { name: 'Resize records directory' })).toBeVisible();
  await expect(page.locator('.workspace > .workspace-tray-handle')).toHaveCount(1);
  await page.getByRole('separator', { name: 'Resize records directory' }).press('Enter');
  const records = page.getByRole('button', { name: 'Open records directory' });
  if (isMobile) await records.tap();
  else await records.hover();
  await expect(page.getByRole('searchbox', { name: 'Search documents' })).toBeVisible();
});

test('relationship evidence checkboxes and redundant links are independently shareable', async ({ page }) => {
  await page.goto('/#view=tree&person=tree-proband&scope=all');
  const filters = page.locator('.relationship-display');
  await filters.locator('summary').click();
  const sourced = filters.getByRole('checkbox', { name: 'Sourced connections' });
  const inferred = filters.getByRole('checkbox', { name: 'Inferred connections' });
  const redundant = filters.getByRole('checkbox', { name: 'Show redundant grandparent links' });
  await expect(sourced).toBeChecked();
  await expect(inferred).toBeChecked();
  await expect(redundant).not.toBeChecked();
  await inferred.uncheck();
  await expect(page).toHaveURL(/hide-evidence=inferred/);
  await redundant.check();
  await expect(page).toHaveURL(/ancestor-shortcuts=1/);
  await page.reload();
  await filters.locator('summary').click();
  await expect(sourced).toBeChecked();
  await expect(inferred).not.toBeChecked();
  await expect(redundant).toBeChecked();
  await sourced.uncheck();
  await inferred.check();
  await expect(page).toHaveURL(/hide-evidence=sourced/);
});
