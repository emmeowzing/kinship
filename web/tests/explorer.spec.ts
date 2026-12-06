import { expect, test } from '@playwright/test';

test('navigation comments stay hidden and citations open exact source entries', async ({ page, request }, testInfo) => {
  const archive = await (await request.get('/data/archive.json')).json();
  const research = 'pkg/kinship-data/src/kinship_data/research/README.md';
  const register = 'pkg/kinship-data/src/kinship_data/sources/README.md';
  await page.goto(`/#${new URLSearchParams({ doc: research })}`);
  const reader = page.locator('.document-reader');
  await expect(reader.getByRole('heading', { name: 'Research register', exact: true })).toBeVisible();
  await expect(reader).not.toContainText('<!--');
  await expect(reader).not.toContainText('toc:start');
  await reader.getByRole('link', { name: 'People', exact: true }).click();
  await expect(reader.getByRole('heading', { name: 'People', exact: true })).toBeInViewport();

  await page.goto(`/#${new URLSearchParams({ doc: register })}`);
  await page.locator('#source-S08').getByRole('link', { name: 'S06', exact: true }).click();
  await expect(page).toHaveURL(/anchor=source-S06$/);
  const source = page.locator('#source-S06');
  await expect(source).toContainText('John and Frances household');
  await expect(source).toBeInViewport();
  await expect(source.getByRole('link', { name: 'Original scan', exact: true })).toHaveAttribute('href', /nara-1950-ny-orleans-37-6-john-doyle\.jpg$/);
  await page.reload();
  await expect(source).toBeInViewport();
  await expect(page.locator('#source-L01')).toContainText('Ancestry member tree');

  const github = page.getByRole('link', { name: 'View project on GitHub', exact: true });
  await expect(github).toHaveAttribute('href', `https://github.com/${archive.repository}`);
  await expect(github).toBeInViewport();
  expect(await github.locator('img').evaluate(image => image instanceof HTMLImageElement && image.complete && image.naturalWidth > 0)).toBe(true);
  const bounds = await github.boundingBox();
  const viewport = page.viewportSize()!;
  expect(bounds!.x).toBeGreaterThan(viewport.width - 70);
  expect(bounds!.y).toBeGreaterThan(viewport.height - 45);
  await page.screenshot({ path: testInfo.outputPath('source-links-and-footer.png'), fullPage: true });
});

test('citation rendering preserves authored links, code and unknown identifiers', async ({ page, request }) => {
  const archive = await (await request.get('/data/archive.json')).json();
  const path = 'pkg/kinship-data/src/kinship_data/research/README.md';
  const document = archive.documents.find((item: { path: string }) => item.path === path);
  await page.route(`**/${document.url}`, route => route.fulfill({ contentType: 'text/markdown', body:
    '# Citation examples\n\n<!-- toc:start -->\n- [Examples](#examples)\n<!-- toc:end -->\n\n## Examples\n\n(S06), S06/S12. XS06 S06a S99999. [S06](https://example.org/existing)\n\n`S06`\n\n```text\nS06\n```\n\n<script>alert("unsafe")</script>\n',
  }));
  await page.goto(`/#${new URLSearchParams({ doc: path })}`);
  const reader = page.locator('.document-reader');
  await expect(reader.getByRole('heading', { name: 'Citation examples' })).toBeVisible();
  await expect(reader.locator('a[href*="anchor=source-S06"]')).toHaveCount(2);
  await expect(reader.locator('a[href*="anchor=source-S12"]')).toHaveCount(1);
  await expect(reader.locator('a[href="https://example.org/existing"]')).toHaveText('S06');
  await expect(reader.locator('code')).toHaveCount(2);
  await expect(reader.locator('code a, a code')).toHaveCount(0);
  await expect(reader).toContainText('XS06 S06a S99999');
  await expect(reader).not.toContainText('toc:start');
  await expect(reader).not.toContainText('<script>');
});

test('search, family records, citations and whole-tree zoom remain usable', async ({ page, request }, testInfo) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'The family tree' })).toBeVisible();
  await expect(page.locator('.tree-plot.js-plotly-plot')).toBeVisible();
  await expect.poll(() => page.locator('.textpoint text').evaluateAll(nodes => nodes.filter(node => node.textContent?.trim()).length)).toBeGreaterThan(1);
  const overlappingLabels = await page.locator('.textpoint text').evaluateAll(nodes => {
    const bounds = nodes.filter(node => node.textContent?.trim()).map(node => node.getBoundingClientRect());
    return bounds.some((a, i) => bounds.slice(i + 1).some(b => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top));
  });
  expect(overlappingLabels).toBe(false);
  await page.screenshot({ path: testInfo.outputPath('explorer.png'), fullPage: true });
  if (testInfo.project.name === 'mobile') {
    await expect(page.getByRole('button', { name: 'Close details' })).not.toBeVisible();
    await page.getByRole('button', { name: 'People', exact: true }).click();
  }
  await page.getByRole('searchbox', { name: 'Search all people' }).fill('Roger L. Misso');
  await page.getByRole('button', { name: 'View Roger L. Misso', exact: true }).click();
  await expect(page.locator('.person-heading h2')).toHaveText('Roger L. Misso');
  await expect(page).toHaveURL(/person=roger/);
  await page.getByRole('tab', { name: 'Timeline' }).click();
  await expect(page.getByRole('tabpanel')).toContainText('Marine Corps');
  await page.getByRole('tab', { name: 'Sources' }).click();
  await expect(page.locator('#citation-S03')).toContainText('obituary');
  await expect(page.locator('#citation-S03 a').first()).toHaveAttribute('href', /^https:\/\//);
  await page.getByRole('button', { name: 'Close details' }).click();
  await page.getByRole('button', { name: 'Whole tree', exact: true }).click();
  const archive = await (await request.get('/data/archive.json')).json();
  await expect(page.locator('.map-count')).toContainText(`${archive.people.length} people`);
  const mapRange = () => page.locator('.tree-plot').evaluate(element => {
    const range = (element as HTMLElement & { layout: { xaxis: { range: number[] } } }).layout.xaxis.range;
    return range[1] - range[0];
  });
  const fittedWidth = await mapRange();
  await page.getByRole('button', { name: 'Zoom in', exact: true }).click();
  await expect.poll(mapRange).toBeLessThan(fittedWidth);
  await page.getByRole('button', { name: 'Fit tree', exact: true }).click();
  await expect.poll(mapRange).toBeGreaterThan(fittedWidth * 0.8);
  if (testInfo.project.name === 'desktop') {
    const beforeScroll = await mapRange();
    await page.locator('.tree-plot').hover();
    await page.mouse.wheel(0, -300);
    await expect.poll(mapRange).toBeLessThan(beforeScroll);
  }
  await page.getByRole('button', { name: 'Records library' }).click();
  await expect(page.locator('.document-reader h1')).toBeVisible();
  await expect(page.locator('.document-reader')).toContainText('research');
  expect(errors).toEqual([]);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(overflow).toBe(false);
});

test('direct links and browser history preserve independently selected identities', async ({ page }) => {
  await page.goto('/#person=elijah-allis');
  await expect(page.locator('.person-heading h2')).toContainText('Elijah');
  await expect(page.locator('.person-heading .evidence-tag')).toHaveText('unresolved');
  await page.getByRole('tab', { name: 'Family', exact: true }).click();
  await expect(page.locator('.relationship')).not.toHaveCount(0);
  await page.getByRole('button', { name: 'Close details' }).click();
  await page.getByRole('button', { name: 'Ancestors', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Ancestors', exact: true })).toHaveAttribute('aria-pressed', 'true');
});
