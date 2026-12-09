# Website endpoint checks

Build the production Pages archive and website first:

```sh
poetry run python -m scripts.website
npm run build --prefix web
cd web
node tools/endpoint-inventory.ts
npx --no-install playwright test --config playwright.endpoints.config.ts
```

The inventory is generated from the production route definitions and the build's
public archive and static files. It includes the entry views, every tree scope and
detail tab, every published person ID, each timeline year and event (including
historical aliases), each public document and source anchor, and all emitted
assets. Filter combinations are not treated as independent resources. The inventory
prints URLs and route categories, not records, and never reads unreleased source
data. The browser suite visits all inventory entries with two workers at most,
checking the selected content or anchor, not just the shell's status. A strict
static file server also verifies genuine missing-file 404s, validates the served
JSON against its served schema, and compares resource hashes with the build.

CI runs the same inventory in four independent cells using the exact built
Pages artifact: Google Chrome and pinned Firefox, each at desktop and at 390px
phone width. Chrome phone emulates a touch device; Firefox phone tests the narrow
viewport with Firefox's supported pointer semantics, not synthetic mobile or touch.
Two cells run at most in parallel, one worker per cell. Responsive controls,
overflow and plot movement are tested in each cell. If only
Chromium is available for development, an explicit `PUPPETEER_EXECUTABLE_PATH`
enables a local Chromium smoke project. That is not a substitute for the CI gate.
