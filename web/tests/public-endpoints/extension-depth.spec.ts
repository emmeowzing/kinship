import { expect, test } from '@playwright/test';

test('Extended Tree depth is reachable and changes the displayed scope', async ({ page }) => {
  await page.goto('/#view=tree&person=tree-proband&scope=extended&details=0');
  const depth = page.getByRole('combobox', { name: 'Extension depth' });
  await expect(depth).toBeVisible();
  await expect(depth).toBeEnabled();
  await expect(depth).toHaveValue('all');
  await depth.click({ trial: true });

  const plot = page.getByTestId('tree-map');
  await expect(plot).toBeVisible();
  const unlimited = await plot.getAttribute('aria-label');
  expect(unlimited).toBeTruthy();
  await depth.selectOption('1');
  await expect(page).toHaveURL(/extended-depth=1/);
  await expect(depth).toHaveValue('1');
  await expect(plot).not.toHaveAttribute('aria-label', unlimited!);

  await depth.selectOption('all');
  await expect(page).not.toHaveURL(/extended-depth=/);
  await expect(plot).toHaveAttribute('aria-label', unlimited!);
});
