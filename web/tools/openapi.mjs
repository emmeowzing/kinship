// This explicit allowlist is independent of the archive exporter and its data.
import { readFile, writeFile } from 'node:fs/promises';

const OPENAPI_VERSION = "3.1.0";
const SERVER = "https://kinship.lavenvale.com";
const STATIC_READS = [
  [
    "/",
    "kinshipGetArchiveShell",
    "Read the Kinship archive shell",
    "The static HTML shell. Interactive redirections and view choices are handled by the browser.",
    [
      "text/html"
    ]
  ],
  [
    "/about/",
    "kinshipGetPublicOverview",
    "Read the public Kinship overview",
    "A standalone project description and source-method overview, readable without JavaScript.",
    [
      "text/html"
    ]
  ],
  [
    "/robots.txt",
    "kinshipGetRobots",
    "Read the crawler directives",
    "Crawler guidance, including the public sitemap URL.",
    [
      "text/plain"
    ]
  ],
  [
    "/sitemap.xml",
    "kinshipGetSitemap",
    "Read the public sitemap",
    "Static sitemap for the generic project overview.",
    [
      "application/xml",
      "text/xml"
    ]
  ],
  [
    "/openapi.json",
    "kinshipGetOpenApi",
    "Read the public OpenAPI description",
    "Stable read-only contract for the generic static public surfaces.",
    [
      "application/json"
    ]
  ]
];
const BROWSER_NAVIGATION = {
  "location": "url-fragment",
  "description": "Browser only. Fragments are not sent to the server and cannot query archive records over HTTP.",
  "parameters": [
    {
      "name": "view",
      "schema": {
        "type": "string",
        "enum": [
          "tree",
          "timeline",
          "library"
        ]
      }
    }
  ]
};

const documentation = {
  openapi: OPENAPI_VERSION,
  info: {
    title: 'Kinship public site',
    version: '1.0.0',
    description: 'Static public documentation and browser entry points. This contract does not serve family data, records or search results.',
  },
  servers: [{ url: SERVER }],
  paths: Object.fromEntries(STATIC_READS.map(([path, operationId, summary, description, mediaTypes]) => [path, {
    get: {
      operationId, summary, description,
      ...(path === '/' ? { 'x-browser-navigation': BROWSER_NAVIGATION } : {}),
      responses: { 200: {
        description: 'Static response.',
        content: Object.fromEntries(mediaTypes.map(mediaType => [mediaType, {
          schema: mediaType === 'application/json'
            ? { $ref: '#/components/schemas/KinshipOpenApiDescription' } : { type: 'string' },
        }])),
      } },
    },
  }])),
  components: {
    schemas: { KinshipOpenApiDescription: {
      type: 'object',
      required: ['openapi', 'info', 'paths'],
      properties: {
        openapi: { type: 'string', const: OPENAPI_VERSION },
        info: { type: 'object' },
        paths: { type: 'object' },
      },
    } },
  },
};

const output = new URL('../public/openapi.json', import.meta.url);
const expected = JSON.stringify(documentation, null, 2) + '\n';
const option = process.argv[2] ?? '--check';
if (process.argv.length > 3 || !['--check', '--write'].includes(option)) {
  throw new Error('Usage: npm run openapi -- --check|--write');
}
if (option === '--write') {
  await writeFile(output, expected);
} else if (await readFile(output, 'utf8') !== expected) {
  throw new Error('The OpenAPI description is stale. Run npm run openapi -- --write.');
}
