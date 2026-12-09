import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { expect, test } from '@playwright/test';
import { Ajv2020 } from 'ajv/dist/2020.js';
import { archive, assets, buildDirectory, publicRoutes, unplaced } from './inventory';

const chunks = <T,>(values: T[], size: number) =>
  Array.from({ length: Math.ceil(values.length / size) }, (_, index) => values.slice(index * size, (index + 1) * size));
const quote = (value: string) => JSON.stringify(value);
const digest = (bytes: Buffer) => createHash('sha256').update(bytes).digest('hex');

test('the production archive response validates against the served JSON schema', async ({ request }) => {
  const [data, schema] = await Promise.all([request.get('/data/archive.json'), request.get('/data/schema.json')]);
  for (const [response, name] of [[data, 'archive'], [schema, 'schema']] as const) {
    expect(response.status(), name).toBe(200);
    expect(response.headers()['content-type'], name).toMatch(/^application\/json\b/);
  }
  const validate = new Ajv2020({ strict: false }).compile(await schema.json());
  expect(validate(await data.json()), JSON.stringify(validate.errors)).toBe(true);
  expect((await data.json()).revision).toBe(archive.revision);
});

for (const [index, batch] of chunks(assets, 30).entries()) {
  test(`emitted static assets ${index * 30 + 1}–${index * 30 + batch.length}`, async ({ request }) => {
    for (const asset of batch) {
      await test.step(asset, async () => {
        const response = await request.get(`/${asset.split('/').map(encodeURIComponent).join('/')}`);
        expect(response.status()).toBe(200);
        const sha = digest(await response.body());
        expect(sha).toBe(digest(await readFile(join(buildDirectory, asset))));
        const document = archive.documents.find(item => item.url === asset);
        if (document) expect(sha).toBe(document.sha256);
        await response.dispose();
      });
    }
  });
}

for (const [index, batch] of chunks(publicRoutes, 36).entries()) {
  test(`public deep links ${index * 36 + 1}–${index * 36 + batch.length}`, async ({ page }) => {
    for (const entry of batch) {
      await test.step(entry.href, async () => {
        await page.goto(entry.href, { waitUntil: 'domcontentloaded' });
        const details = page.getByRole('complementary', { name: 'Person details' });
        const reader = page.locator('article.document-reader');
        switch (entry.kind) {
          case 'tree':
            await expect(page.getByTestId('tree-map')).toHaveAttribute('aria-label', /showing/);
            await expect(page.getByRole('link', { name: entry.expected, exact: true })).toHaveAttribute('aria-current', 'true');
            break;
          case 'person': {
            await expect(details.getByRole('heading', { name: entry.expected, exact: true })).toBeVisible();
            const personId = new URLSearchParams(entry.href.split('#')[1]).get('person');
            if (personId && unplaced.has(personId)) {
              await expect(page.getByText('Unplaced research lead.', { exact: false })).toBeVisible();
              break;
            }
            await expect.poll(() => page.getByTestId('tree-map').evaluate(element => {
              const plot = element as HTMLElement & { data?: { customdata?: unknown[] }[] };
              return plot.data?.flatMap(trace => trace.customdata ?? []) ?? [];
            })).toContain(personId);
            break;
          }
          case 'detail':
            await expect(details.getByRole('tab', { name: entry.expected, exact: true })).toHaveAttribute('aria-selected', 'true');
            break;
          case 'timeline':
            await expect(page.getByRole('heading', { name: entry.expected, exact: true })).toBeVisible();
            await expect(page.locator('.history-reader .history-event').first()).toBeAttached();
            break;
          case 'event':
            await expect(page.locator(`.history-event.selected-event[id=${quote(entry.expected)}]`)).toBeAttached();
            break;
          case 'year': {
            const year = page.locator(`.history-reader [id=${quote(entry.expected)}]`);
            await expect(year).toBeAttached();
            await expect(year).toBeInViewport();
            break;
          }
          case 'library':
            await expect(page.getByRole('heading', { name: entry.expected, exact: true })).toBeVisible();
            break;
          case 'document':
            await expect.poll(async () => decodeURI(
              await reader.getByRole('link', { name: 'View source', exact: true }).getAttribute('href') ?? '',
            ).endsWith(`/${entry.expected}`)).toBe(true);
            await expect(reader.getByRole('status')).toHaveCount(0);
            await expect(reader.getByRole('alert')).toHaveCount(0);
            await expect(reader.locator(':scope > :not(.document-meta)').first()).toBeAttached();
            break;
          case 'source':
            await expect(reader.locator(`[id=${quote(entry.expected)}]`)).toBeAttached();
            break;
        }
      });
    }
  });
}

test('unknown paths are not successful shell responses; invalid fragments have explicit or safe fallbacks', async ({ page, request }) => {
  for (const path of ['/not-a-real-kinship-endpoint', '/data/not-a-real-file.json', '/assets/not-a-real-asset.js']) {
    expect((await request.get(path)).status(), path).toBe(404);
  }
  await page.goto('/#view=not-a-kinship-view');
  await expect(page.getByTestId('tree-map')).toHaveAttribute('aria-label', /showing/);
  await page.goto('/#view=tree&person=not-a-public-person&scope=nearby&details=1');
  const defaultPerson = archive.people.find(row => row.person.id === 'tree-proband')!.person.name;
  await expect(page.getByRole('complementary', { name: 'Person details' }).getByRole('heading', { name: defaultPerson, exact: true })).toBeVisible();
  await page.goto('/#view=timeline&event=not-a-public-observation');
  await expect(page.getByText('This observation is not available in the current timeline view.', { exact: true })).toBeVisible();
  await page.goto('/#doc=not-a-public-document');
  await expect(page.getByRole('heading', { name: 'Choose a record', exact: true })).toBeVisible();
});
