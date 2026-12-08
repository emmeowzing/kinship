import { expect, test } from '@playwright/test';

test('the Lynde deep link opens an unplaced lead without a generation marker', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/#view=tree&person=lynde-ellis-1815&scope=all');
  const tree = page.getByTestId('tree-map');
  await expect(tree).toHaveClass(/js-plotly-plot/);
  const close = page.getByRole('separator', { name: 'Resize person details' });
  if (await close.isVisible()) await close.click();
  await expect(page.locator('.selection-strip')).toContainText('Unplaced research lead. No family relationship has been established.');
  await expect(page.getByRole('button', { name: 'Center selected person' })).toBeDisabled();
  const pins = await tree.evaluate(plot => {
    const traces = (plot as HTMLElement & { data?: { customdata?: string[] }[] }).data ?? [];
    return traces.flatMap(trace => trace.customdata ?? []);
  });
  expect(pins).not.toContain('lynde-ellis-1815');
  expect(pins).toContain('tree-proband');
  await page.getByRole('button', { name: 'Open person details' }).click();
  await expect(page.getByRole('heading', { name: 'Lynde Ellis (1815 petitioner)' })).toBeVisible();
  expect(errors).toEqual([]);
});
