import { expect, test } from '@playwright/test';
import type { Locator } from '@playwright/test';

async function noHorizontalOverflow(locator: Locator) {
  expect(await locator.evaluate(element => element.scrollWidth - element.clientWidth)).toBeLessThanOrEqual(1);
}

async function visibleControl(control: Locator) {
  await expect(control).toBeVisible();
  expect(await control.evaluate(element => {
    const bounds = element.getBoundingClientRect();
    return bounds.left >= 0 && bounds.right <= innerWidth + 1 && bounds.height >= 24 && bounds.width >= 24;
  })).toBe(true);
}

test('tree, timeline and records expose readable controls without horizontal overflow', async ({ page }) => {
  const document = page.locator('html');
  await page.goto('/#view=tree&person=tree-proband&scope=ancestors&details=0');
  await visibleControl(page.getByRole('combobox', { name: 'Ancestor root' }).locator('..'));
  await visibleControl(page.getByRole('link', { name: 'Whole tree', exact: true }));
  const relationships = page.locator('.relationship-display summary');
  await visibleControl(relationships);
  await relationships.click();
  const menu = page.getByRole('group', { name: 'Show relationship types' });
  await expect(menu).toBeVisible();
  expect(await menu.evaluate(element => {
    const bounds = element.getBoundingClientRect();
    return bounds.left >= -1 && bounds.right <= innerWidth + 1;
  })).toBe(true);
  await noHorizontalOverflow(document);
  await page.goto('/#view=timeline&person=tree-proband&scope=all');
  const timelineMenu = page.locator('.timeline-category-filter summary');
  await visibleControl(timelineMenu);
  await timelineMenu.click();
  await expect(page.getByRole('checkbox', { name: 'Birth and baptism' })).toBeVisible();
  await noHorizontalOverflow(document);
  await page.goto('/#view=library&person=tree-proband&scope=all&details=0');
  await expect(page.getByRole('heading', { name: 'Choose a record' })).toBeVisible();
  await noHorizontalOverflow(document);
});

test('the plot can zoom and pan at this viewport', async ({ page, isMobile }) => {
  await page.goto('/#view=tree&person=tree-proband&scope=all&details=0');
  const plot = page.getByTestId('tree-map');
  const range = () => plot.evaluate(element => {
    const chart = element as HTMLElement & { layout?: { xaxis?: { range?: [number, number] } } };
    return chart.layout?.xaxis?.range;
  });
  const width = ([left, right]: [number, number]) => right - left;
  await expect.poll(range).toBeDefined();
  const initial = (await range())!;
  const zoom = page.getByRole('button', { name: 'Zoom in', exact: true });
  if (isMobile) await zoom.tap();
  else await zoom.click();
  await expect.poll(async () => width((await range())!)).toBeLessThan(width(initial));
  const beforePan = (await range())!;
  const surface = plot.locator('.nsewdrag');
  await surface.scrollIntoViewIfNeeded();
  const box = (await surface.boundingBox())!;
  const x = Math.floor(box.x + box.width * 0.58);
  const y = Math.floor(Math.min(box.y + box.height / 2, (page.viewportSize()?.height ?? Infinity) - 40));
  if (isMobile) {
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
    for (let delta = 10; delta <= 70; delta += 10) {
      await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: x - delta, y }] });
    }
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    await cdp.detach();
  } else {
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x - 70, y, { steps: 7 });
    await page.mouse.up();
  }
  await expect.poll(range).not.toEqual(beforePan);
  await page.getByRole('button', { name: 'Fit tree', exact: true }).click();
  await expect.poll(async () => width((await range())!)).toBeGreaterThan(width(initial) * .8);
});
