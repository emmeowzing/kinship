import { expect, test } from '@playwright/test';

test('plot configuration appears above every Kinship tree view', async ({ page }) => {
  const toolbar = page.locator('.map-toolbar');
  const names = page.getByRole('checkbox', { name: 'Names', exact: true });
  const plot = page.getByTestId('tree-map');
  for (const scope of ['ancestors', 'nearby', 'all']) {
    await page.goto(`/#view=tree&person=tree-proband&scope=${scope}&details=0`);
    await expect(plot).toBeVisible();
    await expect(names).toHaveCount(1);
    await expect(toolbar.getByRole('checkbox', { name: 'Names', exact: true })).toBeVisible();
    await expect(page.locator('.map-legend').getByRole('checkbox')).toHaveCount(0);
    const controlsBounds = await toolbar.boundingBox();
    const plotBounds = await plot.boundingBox();
    expect(controlsBounds!.y + controlsBounds!.height).toBeLessThanOrEqual(plotBounds!.y);
  }

  const axisRange = () => plot.evaluate(element => {
    const chart = element as HTMLElement & { _fullLayout: { xaxis: { range: number[] } } };
    return chart._fullLayout.xaxis.range.slice();
  });
  await expect(plot).toHaveClass(/js-plotly-plot/);
  const initialRange = await axisRange();
  await page.getByRole('button', { name: 'Zoom in', exact: true }).click();
  await expect.poll(axisRange).not.toEqual(initialRange);
  const zoomed = await axisRange();

  await names.uncheck();
  await expect(page).toHaveURL(/scope=all&labels=0&details=0/);
  await expect.poll(() => plot.locator('.textpoint text').evaluateAll(nodes => nodes.every(node => !node.textContent?.trim()))).toBe(true);
  await expect.poll(axisRange).toEqual(zoomed);
  await page.reload();
  await expect(names).not.toBeChecked();
});

test('timeline display controls stay above records and the library has no plot controls', async ({ page }) => {
  await page.goto('/#view=timeline');
  const timeline = page.locator('.history-reader');
  const recordOptions = page.locator('.timeline-record-options');
  await expect(recordOptions).toBeVisible();
  const optionsBounds = await recordOptions.boundingBox();
  const readerBounds = await timeline.boundingBox();
  expect(optionsBounds!.y + optionsBounds!.height).toBeLessThanOrEqual(readerBounds!.y);
  await expect(page.getByRole('checkbox', { name: 'Names', exact: true })).toHaveCount(0);

  await page.getByRole('link', { name: 'Records library', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'The records library', exact: true })).toBeVisible();
  await expect(page.locator('.map-toolbar')).toHaveCount(0);
  await expect(page.getByRole('checkbox', { name: 'Names', exact: true })).toHaveCount(0);
});
