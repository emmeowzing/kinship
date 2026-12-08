import { expect, test } from '@playwright/test';

const sourceRegister = 'pkg/kinship-data/src/kinship_data/sources/README.md';

test('the old repository README URL exposes only the family Records Library', async ({ page }) => {
  await page.goto('/#view=library&person=tree-proband&scope=all&doc=README.md');
  await expect(page.getByRole('heading', { name: 'Choose a record' })).toBeVisible();
  await expect(page.locator('.document-reader')).toHaveCount(0);
  const payload = await page.evaluate(async () => (await fetch('/data/archive.json')).json());
  expect(payload.files).not.toContain('README.md');
  expect(payload.files).not.toContain('docs/development.md');
  expect(payload.documents.map((doc: { path: string }) => doc.path)).not.toContain('README.md');
  expect(payload.documents.map((doc: { path: string }) => doc.path)).toContain(sourceRegister);
  await page.goto('/#' + new URLSearchParams({ view: 'library', doc: sourceRegister, anchor: 'source-S06' }));
  const reader = page.locator('.document-reader');
  await expect(reader.locator('#source-S06')).toBeAttached();
  await expect(reader.getByRole('link', { name: 'View source', exact: true }))
    .toHaveAttribute('href', /\/sources\/README\.md/);
});
