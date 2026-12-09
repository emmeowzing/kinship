import { expect, test } from '@playwright/test';
import type { WebArchive } from '../src/archive.generated';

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
  await page.locator('#source-S08').getByRole('link', { name: 'View source S06', exact: true }).click();
  await expect(page).toHaveURL(/anchor=source-S06$/);
  const source = page.locator('#source-S06');
  await expect(source).toContainText('John and Frances household');
  await expect(source).toBeInViewport();
  await expect(source.getByRole('link', { name: 'Original scan', exact: true })).toHaveAttribute('href', /^https:\/\/raw\.githubusercontent\.com\/.+\/nara-1950-ny-orleans-37-6-john-doyle\.jpg$/);
  await page.reload();
  await expect(source).toBeInViewport();
  await expect(page.locator('#source-L01')).toContainText('Ancestry member tree');

  const github = page.getByRole('link', { name: 'View project on GitHub', exact: true });
  await expect(github).toHaveAttribute('href', `https://github.com/${archive.repository}`);
  await expect(github).toBeInViewport();
  expect(await github.locator('img').evaluate(image => image instanceof HTMLImageElement && image.complete && image.naturalWidth > 0)).toBe(true);
  const bounds = await github.boundingBox();
  const viewport = page.viewportSize()!;
  const footerContent = await page.locator('.lavenvale-footer__inner').boundingBox();
  expect(bounds!.x + bounds!.width).toBeCloseTo(footerContent!.x + footerContent!.width, 0);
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
    await expect(page.getByRole('separator', { name: 'Resize person details' })).not.toBeVisible();
    await page.getByRole('button', { name: 'Open people directory', exact: true }).click();
  }
  await page.getByRole('searchbox', { name: 'Search all people' }).fill('Roger L. Misso');
  await page.getByRole('link', { name: 'View Roger L. Misso', exact: true }).click();
  await expect(page.locator('.person-heading h2')).toHaveText('Roger L. Misso');
  await expect(page).toHaveURL(/person=roger/);
  await page.getByRole('tab', { name: 'Timeline' }).click();
  await expect(page.getByRole('tabpanel')).toContainText('Marine Corps');
  await page.getByRole('tab', { name: 'Sources' }).click();
  await expect(page.locator('#citation-S03')).toContainText('obituary');
  await expect(page.locator('#citation-S03 a').first()).toHaveAttribute('href', /^https:\/\//);
  await page.getByRole('separator', { name: 'Resize person details' }).click();
  await page.getByRole('link', { name: 'Whole tree', exact: true }).click();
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
  await page.getByRole('link', { name: 'Records library' }).click();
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
  await page.getByRole('separator', { name: 'Resize person details' }).click();
  await page.getByRole('link', { name: 'Ancestors', exact: true }).click();
  await expect(page.getByRole('link', { name: 'Ancestors', exact: true })).toHaveAttribute('aria-current', 'true');
});

test('detail tabs and tree controls survive reload and browser history', async ({ page }) => {
  await page.goto('/#view=tree&person=roger&tab=sources&scope=all&branch=maternal-misso-paolini&depth=3&labels=0');
  await expect(page.locator('.person-heading h2')).toHaveText('Roger L. Misso');
  await expect(page.getByRole('tab', { name: 'Sources', exact: true })).toHaveAttribute('aria-selected', 'true');
  await expect(page.getByRole('link', { name: 'Whole tree', exact: true })).toHaveAttribute('aria-current', 'true');
  await expect(page.getByRole('combobox', { name: 'Family branch', exact: true })).toHaveValue('maternal-misso-paolini');
  await expect(page.getByRole('checkbox', { name: 'Names' })).not.toBeChecked();
  await page.reload();
  await expect(page.getByRole('tab', { name: 'Sources', exact: true })).toHaveAttribute('aria-selected', 'true');
  const timeline = page.getByRole('tab', { name: 'Timeline', exact: true });
  await expect(timeline).toHaveAttribute('href', /tab=timeline/);
  await timeline.click();
  await expect(page).toHaveURL(/tab=timeline/);
  await expect(page.getByRole('tabpanel')).toContainText('Marine Corps');
  await page.goBack();
  await expect(page.getByRole('tab', { name: 'Sources', exact: true })).toHaveAttribute('aria-selected', 'true');
  await page.goForward();
  await expect(timeline).toHaveAttribute('aria-selected', 'true');
  await page.getByRole('separator', { name: 'Resize person details', exact: true }).click();
  await expect(page).toHaveURL(/details=0/);
  await page.getByRole('link', { name: 'Close family', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Relationship steps', exact: true })).toHaveCount(0);
  await expect(page).not.toHaveURL(/depth=/);
  await page.reload();
  await expect(page.getByRole('link', { name: 'Close family', exact: true })).toHaveAttribute('aria-current', 'true');
  await expect(page.getByRole('separator', { name: 'Resize person details', exact: true })).not.toBeVisible();
});

test('complete history scrolls and exact observations have shareable URLs', async ({ page, request }, testInfo) => {
  const archive: WebArchive = await (await request.get('/data/archive.json')).json();
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/#view=timeline');
  await expect(page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Timeline', exact: true })).toHaveAttribute('aria-current', 'page');
  await expect(page.getByRole('heading', { name: 'The family timeline' })).toBeVisible();
  await expect(page.locator('.history-event')).toHaveCount(archive.history.length);
  await expect(page.locator('.history-reader')).toContainText('Undated records');
  await page.screenshot({ path: testInfo.outputPath('complete-timeline.png'), fullPage: true });
  await page.locator('.history-reader').hover();
  await page.mouse.wheel(0, 650);
  await expect.poll(() => page.locator('.history-reader').evaluate(element => element.scrollTop)).toBeGreaterThan(0);

  const event = archive.history.find(item => item.person_id === 'roger' && item.window.start !== null)!;
  const href = `/#${new URLSearchParams({ view: 'timeline', event: event.id })}`;
  await page.goto(href);
  const record = page.locator(`[id=${JSON.stringify(`event-${event.id}`)}]`);
  await expect(record).toBeInViewport();
  await expect(record).toHaveClass(/selected-event/);
  await expect(record).toContainText(event.record.event);
  await page.reload();
  await expect(record).toBeInViewport();
  await record.getByRole('heading', { level: 4 }).getByRole('link').click();
  await expect(page.locator('.person-heading h2')).toHaveText('Roger L. Misso');
  await expect(page.getByRole('tab', { name: 'Timeline', exact: true })).toHaveAttribute('aria-selected', 'true');
  await page.goBack();
  await expect(record).toBeInViewport();

  if (testInfo.project.name === 'mobile') await page.getByRole('button', { name: 'Open timeline index', exact: true }).click();
  await page.getByRole('searchbox', { name: 'Search timeline', exact: true }).fill('S03');
  await expect(page).toHaveURL(/q=S03/);
  await expect.poll(() => page.locator('.history-event').count()).toBeLessThan(archive.history.length);
  await page.reload();
  await expect.poll(() => page.locator('.history-event').count()).toBeGreaterThan(0);
  await expect.poll(() => page.locator('.history-event').count()).toBeLessThan(archive.history.length);
  expect(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)).toBe(false);
  expect(errors).toEqual([]);
});

test('whole tree starts at the shareable default, directory orders and filters people and both trays collapse', async ({ page, isMobile }) => {
  await page.goto('/');
  await expect(page).toHaveURL(/#view=tree&person=tree-proband&scope=all$/);
  await expect(page.getByRole('link', { name: 'Whole tree', exact: true })).toHaveAttribute('aria-current', 'true');
  const peopleToggle = page.getByRole('button', { name: 'Open people directory', exact: true });
  if (isMobile) await peopleToggle.tap();
  const search = page.getByRole('searchbox', { name: 'Search all people' });
  await expect(search).toBeVisible();
  const sorts = page.getByRole('combobox', { name: 'Order people', exact: true });
  await sorts.selectOption('longest');
  const longest = await page.locator('.person-row').first().getAttribute('aria-label');
  await sorts.selectOption('shortest');
  await expect(page.locator('.person-row').first()).not.toHaveAttribute('aria-label', longest!);
  await sorts.selectOption('earliest');
  const earliest = await page.locator('.person-row').first().getAttribute('aria-label');
  await sorts.selectOption('latest');
  await expect(page.locator('.person-row').first()).not.toHaveAttribute('aria-label', earliest!);
  await expect(page).toHaveURL(/sort=latest/);
  await page.getByRole('separator', { name: 'Resize people directory' }).press('Enter');
  await expect(search).not.toBeVisible();
  await expect(peopleToggle).toBeFocused();
  await page.keyboard.press('/');
  await expect(search).toBeFocused();
  await page.getByText('Filter people', { exact: true }).click();
  await page.getByRole('combobox', { name: 'Life dates' }).selectOption('complete');
  await expect(page).toHaveURL(/life=complete/);
  await page.getByRole('combobox', { name: 'Life dates' }).selectOption('');
  await page.getByRole('combobox', { name: /^Cousins of/ }).selectOption('recorded');
  await expect(page.locator('.person-row')).not.toHaveCount(0);
  await expect(page.locator('.person-row').first()).toContainText('degree not established');
  await page.locator('.person-row').first().click();
  await expect(page.getByRole('heading', { name: 'The recorded story' })).toBeVisible();
  await page.getByText('How are we related?', { exact: true }).click();
  await expect(page.locator('.cousin-panel')).toContainText('degree not established');
  await page.getByRole('separator', { name: 'Resize person details', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Open person details', exact: true })).toBeFocused();
});

test('Close family displays only the immediate family, even on old depth links', async ({ page, isMobile }) => {
  await page.goto('/#view=tree&person=tree-proband&scope=all');
  await page.getByRole('link', { name: 'Close family', exact: true }).click();
  const chart = page.locator('.tree-plot.js-plotly-plot');
  const plottedPeople = () => chart.evaluate(el => {
    const plot = el as Element & { data?: { customdata?: string[] }[] };
    return plot.data?.find(trace => trace.customdata?.includes('tree-proband'))?.customdata?.slice().sort();
  });
  const expected = ['tree-proband', 'maternal-link', 'doyle-start', 'lindsey-doyle', 'serena-doyle', 'jillian-doyle'].sort();
  await expect.poll(plottedPeople).toEqual(expected);
  await page.goto('/#view=tree&person=tree-proband&scope=nearby&depth=3');
  await expect.poll(plottedPeople).toEqual(expected);
  // Old person links open details; dismiss the overlay before tapping the toolbar on mobile.
  if (isMobile) await page.getByRole('separator', { name: 'Resize person details' }).tap();
  await page.getByRole('link', { name: 'Whole tree', exact: true }).click();
  await expect.poll(async () => (await plottedPeople())?.length ?? 0).toBeGreaterThan(expected.length);
});
