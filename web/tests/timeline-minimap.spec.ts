import { expect, test } from '@playwright/test';

test('the timeline minimap follows scrolling, pointer navigation, filters and resizing', async ({ page, hasTouch }) => {
  await page.goto('/#view=timeline');
  const reader = page.locator('.history-reader');
  const minimap = page.getByRole('slider', { name: 'Timeline scroll position' });
  if (hasTouch) await page.getByRole('button', { name: 'Open timeline details' }).click();
  const marks = minimap.locator('rect');
  const thumb = minimap.locator('.timeline-minimap-window');
  await expect(minimap).toBeVisible();
  await expect(minimap).toHaveAttribute('aria-disabled', 'false');
  const initialGroups = await marks.count();
  expect(initialGroups).toBeGreaterThan(20);
  await expect.poll(() => reader.locator('.history-year').count()).toBe(initialGroups);

  const progress = () => reader.evaluate(node => node.scrollTop / Math.max(1, node.scrollHeight - node.clientHeight));
  await reader.evaluate(node => { node.scrollTop = (node.scrollHeight - node.clientHeight) * .35; });
  await expect(minimap).toHaveAttribute('aria-valuenow', '35');

  const rail = (await minimap.boundingBox())!;
  const frame = (await thumb.boundingBox())!;
  if (hasTouch) {
    await page.touchscreen.tap(rail.x + rail.width / 2, rail.y + rail.height * .72);
    await expect.poll(progress).toBeGreaterThan(.58);
    const touchThumb = (await thumb.boundingBox())!;
    const touch = await page.context().newCDPSession(page);
    const x = touchThumb.x + touchThumb.width / 2;
    const y = touchThumb.y + touchThumb.height / 2;
    await touch.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
    await touch.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y: rail.y + rail.height * .86 }] });
    await touch.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    await touch.detach();
  } else {
    await page.mouse.move(frame.x + frame.width / 2, frame.y + frame.height / 2);
    await page.mouse.down();
    await page.mouse.move(rail.x + rail.width / 2, rail.y + rail.height * .72, { steps: 5 });
    await page.mouse.up();
  }
  await expect.poll(progress).toBeGreaterThan(hasTouch ? .72 : .58);
  await minimap.press('End');
  await expect(minimap).toHaveAttribute('aria-valuenow', '100');
  await expect.poll(progress).toBeGreaterThan(.99);
  await minimap.press('Home');
  await expect(minimap).toHaveAttribute('aria-valuenow', '0');

  const branch = page.getByRole('combobox', { name: 'Timeline family branch' });
  const selected = await branch.locator('option').nth(1).getAttribute('value');
  await branch.selectOption(selected!);
  await expect.poll(() => marks.count()).toBeLessThan(initialGroups);
  await expect.poll(async () => (await marks.count()) === (await reader.locator('.history-year').count())).toBe(true);

  const width = page.viewportSize()!.width;
  const height = page.viewportSize()!.height;
  await page.setViewportSize({ width, height: height + 100 });
  await minimap.press('End');
  await expect.poll(progress).toBeGreaterThan(.99);
  await expect(minimap).toHaveAttribute('aria-valuenow', '100');
});

test('there is no active minimap viewport when search filters out all timeline cards', async ({ page, hasTouch }) => {
  await page.goto('/#view=timeline&q=zzzzzz-no-record-matches');
  if (hasTouch) await page.getByRole('button', { name: 'Open timeline details' }).click();
  const minimap = page.getByRole('region', { name: 'Timeline minimap' });
  await expect(minimap.getByText('No observations to map.')).toBeVisible();
  await expect(minimap.getByRole('slider')).toBeDisabled();
  await expect(minimap.locator('.timeline-minimap-window')).toHaveCount(0);
});
