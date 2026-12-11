import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { WebArchive } from '../../src/archive.generated';
import { historyGroups } from '../../src/history.ts';
import { sourceHref } from '../../src/sourceReferences.ts';
import { unplacedResearchLeads } from '../../src/treeGeometry.ts';
import { detailTabs, readRoute, routeHref, treeScopes, viewNames } from '../../src/routes.ts';
import type { Route } from '../../src/routes.ts';

type RouteProbe =
  | { kind: 'tree'; href: string; expected: string }
  | { kind: 'person'; href: string; expected: string }
  | { kind: 'detail'; href: string; expected: string }
  | { kind: 'timeline'; href: string; expected: string }
  | { kind: 'event'; href: string; expected: string }
  | { kind: 'year'; href: string; expected: string }
  | { kind: 'library'; href: string; expected: string }
  | { kind: 'document'; href: string; expected: string }
  | { kind: 'source'; href: string; expected: string };

export const buildDirectory = join(import.meta.dirname, '../../dist');
export const archive = JSON.parse(readFileSync(join(buildDirectory, 'data/archive.json'), 'utf8')) as WebArchive;
const base = readRoute('');
const view = (changes: Partial<Route>) => `/${routeHref(base, changes)}`;

// The HTML shell is checked both as a page and as a static response. The rest is
// the emitted resource manifest, not a handwritten or potentially stale file list.
export const assets = readdirSync(buildDirectory, { recursive: true, withFileTypes: true })
  .filter(entry => entry.isFile())
  .map(entry => join(entry.parentPath, entry.name).slice(buildDirectory.length + 1))
  .filter(path => !path.split('/').some(part => part.startsWith('.')))
  .sort();

export const unplaced = new Set(unplacedResearchLeads(archive.people, archive.edges).map(({ person }) => person.id));
const routes: RouteProbe[] = [{ kind: 'tree', href: '/', expected: 'Whole tree' }];
for (const name of viewNames) {
  switch (name) {
    case 'tree':
      for (const scope of treeScopes) {
        routes.push({ kind: 'tree', href: view({ view: name, scope }), expected: { all: 'Whole tree', nearby: 'Close family', ancestors: 'Ancestors', extended: 'Extended tree' }[scope] });
      }
      for (const { person } of archive.people) {
        routes.push({ kind: 'person', href: view({ view: name, person: person.id, scope: 'nearby', details: true }), expected: person.name });
      }
      for (const tab of detailTabs) {
        routes.push({ kind: 'detail', href: view({ view: name, details: true, tab }), expected: tab[0].toUpperCase() + tab.slice(1) });
      }
      break;
    case 'timeline': {
      routes.push({ kind: 'timeline', href: view({ view: name }), expected: 'The family timeline' });
      for (const group of historyGroups(archive.history)) {
        routes.push({ kind: 'year', href: view({ view: name, year: group.key }), expected: `year-${group.key}` });
      }
      const events = new Map<string, string>();
      for (const event of archive.history) {
        if (!events.has(event.id)) events.set(event.id, event.id);
        for (const reference of event.references ?? []) if (!events.has(reference.id)) events.set(reference.id, event.id);
      }
      for (const [id, canonical] of events) {
        routes.push({ kind: 'event', href: view({ view: name, event: id }), expected: `event-${canonical}` });
      }
      break;
    }
    case 'library':
      routes.push({ kind: 'library', href: view({ view: name }), expected: 'Choose a record' });
      for (const document of archive.documents) {
        routes.push({ kind: 'document', href: view({ view: name, doc: document.path }), expected: document.path });
      }
      for (const source of archive.sources) {
        routes.push({ kind: 'source', href: `/${sourceHref(source.id)}`, expected: `source-${source.id}` });
      }
      break;
  }
}
export const publicRoutes = routes;
