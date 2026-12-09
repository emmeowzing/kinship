import { expect, test } from '@playwright/test';

const expectedOperations: Record<string, string> = {
  '/': 'kinshipGetArchiveShell',
  '/about/': 'kinshipGetPublicOverview',
  '/robots.txt': 'kinshipGetRobots',
  '/sitemap.xml': 'kinshipGetSitemap',
  '/openapi.json': 'kinshipGetOpenApi',
};

type PublicDescription = {
  openapi: string;
  servers: { url: string }[];
  paths: Record<string, { get: {
    operationId: string;
    parameters?: unknown[];
    'x-browser-navigation'?: { location: string; parameters: { name: string; schema: { enum: string[] } }[] };
    responses: Record<string, { content: Record<string, unknown> }>;
  } }>;
  components: { schemas: Record<string, unknown> };
};

test('public OpenAPI describes only intentional static GETs and resolves against the built site', async ({ request }) => {
  const descriptor = await request.get('/openapi.json');
  expect(descriptor.ok()).toBe(true);
  const spec = await descriptor.json() as PublicDescription;
  expect(spec.openapi).toBe('3.1.0');
  expect(spec.servers).toEqual([{ url: 'https://kinship.lavenvale.com' }]);
  expect(Object.keys(spec.paths).sort()).toEqual(Object.keys(expectedOperations).sort());
  for (const [path, operationId] of Object.entries(expectedOperations)) {
    expect(Object.keys(spec.paths[path])).toEqual(['get']);
    const operation = spec.paths[path].get;
    expect(operation.operationId).toBe(operationId);
    expect(operation.parameters).toBeUndefined();
    const response = await request.get(path);
    expect(response.status()).toBe(200);
    const mime = response.headers()['content-type']?.split(';')[0] ?? '';
    expect(Object.keys(operation.responses['200'].content)).toContain(mime);
  }

  expect(spec.paths['/'].get['x-browser-navigation']).toMatchObject({
    location: 'url-fragment', parameters: [{ name: 'view', schema: { enum: ['tree', 'timeline', 'library'] } }],
  });
  const serialization = JSON.stringify(spec);
  expect(serialization).not.toMatch(/\/data\/|[?&#](person|event|doc)=/);
  for (const [, target] of serialization.matchAll(/"\$ref":"([^"]+)"/g)) {
    expect(target).toMatch(/^#\/components\/schemas\//);
    expect(spec.components.schemas[target.split('/').at(-1)!]).toBeDefined();
  }
});

test('OpenAPI is discoverable in the no-script public overview and the interactive footer', async ({ page }) => {
  await page.goto('/about/');
  await expect(page.getByRole('link', { name: 'OpenAPI', exact: true })).toHaveAttribute('href', '../openapi.json');
  await expect(page.locator('link[rel="service-desc"]')).toHaveAttribute('href', '../openapi.json');
  await page.goto('/');
  await expect(page.locator('link[rel="service-desc"]')).toHaveAttribute('href', './openapi.json');
  await expect(page.getByRole('contentinfo').getByRole('link', { name: 'OpenAPI', exact: true }))
    .toHaveAttribute('href', 'openapi.json');
});
