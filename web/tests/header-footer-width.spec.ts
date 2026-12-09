import { expect, test } from '@playwright/test';

test('the header and footer content share edges without clipping across all Kinship views', async ({ page }) => {
  const assertAligned = async () => {
    await expect(page.locator('.app-header__inner')).toBeVisible();
    await expect(page.locator('.lavenvale-footer__inner')).toBeAttached();
    const layout = await page.evaluate(() => {
      const header = document.querySelector('.app-header__inner')!.getBoundingClientRect();
      const footer = document.querySelector('.lavenvale-footer__inner')!.getBoundingClientRect();
      const brand = document.querySelector('.app-header .brand')!.getBoundingClientRect();
      const nav = document.querySelector('.app-header nav')!.getBoundingClientRect();
      return {
        edges: [Math.abs(header.left - footer.left), Math.abs(header.right - footer.right)],
        safe: brand.right <= nav.left && nav.right <= header.right + 1 && brand.left >= header.left - 1,
        noPageOverflow: document.documentElement.scrollWidth <= innerWidth + 1,
      };
    });
    expect(layout.edges.every(edge => edge < 1)).toBe(true);
    expect(layout.safe).toBe(true);
    expect(layout.noPageOverflow).toBe(true);
    await expect(page.locator('.app-header a[href*="enterprise.lavenvale.com"]')).toHaveCount(0);
  };
  for (const [width, height] of [[1440, 950], [375, 812]]) {
    await page.setViewportSize({ width, height });
    for (const route of ['/', '/#view=tree&person=tree-proband&scope=all&details=1', '/#view=timeline', '/#view=library']) {
      await page.goto(route);
      await assertAligned();
    }
  }
  await page.setViewportSize({ width: 1024, height: 800 });
  await assertAligned();
});
