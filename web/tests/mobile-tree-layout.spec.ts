import { expect, test } from '@playwright/test';
import type { Locator } from '@playwright/test';

async function bounds(locator: Locator) {
  await expect(locator).toBeVisible();
  const box = await locator.boundingBox();
  if (!box) throw new Error('Visible layout region has no bounds.');
  return box;
}

for (const [width, height] of [[375, 667], [390, 664], [390, 844], [430, 932]]) {
  test(`whole tree controls, legend, footer and trays fit at ${width}×${height}`, async ({ page, isMobile }) => {
    await page.setViewportSize({ width, height });
    await page.goto('/');
    await expect(page.getByRole('link', { name: 'Whole tree' })).toHaveAttribute('aria-current', 'true');
    const plot = page.getByTestId('tree-map');
    await expect(plot).toHaveClass(/js-plotly-plot/);
    const workspace = page.locator('.workspace.shared-trays');
    const footer = page.locator('.lavenvale-footer');
    const controls = page.locator('.camera-controls');
    const frame = page.locator('.map-frame');
    const tip = page.locator('.map-tip');
    const legend = page.locator('.map-legend');
    const footnote = page.locator('.map-footnote');
    const toolbar = page.locator('.map-toolbar');
    await page.evaluate(() => document.fonts.ready);
    const plotBox = await bounds(frame);
    const rail = await bounds(controls);
    const tipBox = await bounds(tip);
    const legendBox = await bounds(legend);
    const noteBox = await bounds(footnote);
    const footerBox = await bounds(footer);
    const toolbarBox = await bounds(toolbar);
    expect(toolbarBox.y + toolbarBox.height).toBeLessThanOrEqual(plotBox.y + 1);
    expect(rail.y).toBeGreaterThanOrEqual(plotBox.y);
    expect(rail.y + rail.height).toBeLessThanOrEqual(plotBox.y + plotBox.height);
    expect(rail.y + rail.height).toBeLessThanOrEqual(tipBox.y);
    expect(plotBox.y + plotBox.height).toBeLessThanOrEqual(legendBox.y + 1);
    expect(legendBox.y + legendBox.height).toBeLessThanOrEqual(noteBox.y + 1);
    expect(noteBox.y + noteBox.height).toBeLessThanOrEqual(footerBox.y + 1);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);

    const xRange = () => plot.evaluate(element => {
      const chart = element as HTMLElement & { _fullLayout: { xaxis: { range: number[] } } };
      return chart._fullLayout.xaxis.range.slice();
    });
    const before = await xRange();
    await controls.getByRole('button', { name: 'Zoom in' }).click();
    await expect.poll(xRange).not.toEqual(before);

    const directory = page.getByRole('complementary', { name: 'People directory' });
    const details = page.getByRole('complementary', { name: 'Person details' });
    await expect(directory).toBeHidden();
    await expect(details).toBeHidden();
    const directoryTrigger = page.getByRole('button', { name: 'Open people directory' });
    if (isMobile) {
      await page.clock.install();
      await directoryTrigger.dispatchEvent('pointerover', { pointerType: 'mouse' });
      await page.clock.fastForward(300);
      await expect(directory).toBeHidden(); // A compatibility mouse event is not a tap.
    }
    await directoryTrigger.click();
    const panel = await bounds(directory);
    const workBox = await bounds(workspace);
    expect(panel.x).toBeGreaterThanOrEqual(0);
    expect(panel.x + panel.width).toBeLessThanOrEqual(width);
    expect(panel.y + panel.height).toBeLessThanOrEqual(workBox.y + workBox.height + 1);
    await page.getByRole('button', { name: 'Open person details' }).click();
    await expect(directory).toBeHidden();
    await expect(details).toBeVisible();
    await details.getByRole('tab', { name: 'Overview' }).press('Escape');
    await expect(details).toBeHidden();

    await page.goto('/#view=tree&person=oliver-graves-allis&scope=all&details=1');
    await expect(details.getByRole('heading', { name: 'Oliver Graves Allis' })).toBeVisible();
    const longDetails = await bounds(details);
    expect(longDetails.x).toBeGreaterThanOrEqual(0);
    expect(longDetails.x + longDetails.width).toBeLessThanOrEqual(width);
    const followed = details.getByRole('link', { name: /Ontario County partition index/ });
    await followed.scrollIntoViewIfNeeded();
    await expect(followed).toBeInViewport();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  });
}
