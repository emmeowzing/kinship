import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { indexArchive, lifeLabel, personEdges, plotText, resolveLink, searchPeople, selectView, traverse } from '../src/model.ts';
import type { WebArchive } from '../src/archive.generated';
import { readableLabels } from '../src/labels.ts';
import { sourceHref, sourceParts } from '../src/sourceReferences.ts';
import { readRoute, routeHref } from '../src/routes.ts';
import { historyGroups, selectHistory } from '../src/history.ts';

const archive: WebArchive = JSON.parse(readFileSync(new URL('../public/data/archive.json', import.meta.url), 'utf8'));
const index = indexArchive(archive);

test('citation tokens keep exact IDs, surrounding punctuation and unknown text', () => {
  const text = '(S06), S12/S06; L01. XS06 S06a S999 S06_suffix';
  const parts = sourceParts(text, new Set(['S06', 'S12', 'L01']));
  assert.equal(parts.map(part => part.text).join(''), text);
  assert.deepEqual(parts.filter(part => part.id).map(part => part.id), ['S06', 'S12', 'S06', 'L01']);
  const route = new URLSearchParams(sourceHref('S06').slice(1));
  assert.equal(route.get('doc'), 'pkg/kinship-data/src/kinship_data/sources/README.md');
  assert.equal(route.get('anchor'), 'source-S06');
  assert.deepEqual(sourceParts('', new Set()), []);
});

test('whole-tree navigation retains every identity, disconnected leads and parallel source edges', () => {
  const view = selectView(archive, index, 'tree-proband', 'all', '', 2);
  assert.deepEqual(view.people.map(row => row.person.id), archive.people.map(row => row.person.id));
  assert.deepEqual(view.edges, archive.edges);
  assert.equal(new Set(view.people.map(row => row.person.id)).size, archive.people.length);
});

test('bounded traversal terminates on cycles and preserves isolated people', () => {
  const adjacency = new Map([['a', new Set(['b'])], ['b', new Set(['a', 'c'])], ['c', new Set(['b'])], ['alone', new Set<string>()]]);
  assert.deepEqual([...traverse(adjacency, 'a', 1)], ['a', 'b']);
  assert.deepEqual([...traverse(adjacency, 'a', Infinity)], ['a', 'b', 'c']);
  assert.deepEqual([...traverse(adjacency, 'alone', 2)], ['alone']);
  assert.equal(traverse(adjacency, 'missing', 2).size, 0);
});

test('search distinguishes independent namesakes and accepts name/place terms', () => {
  const results = searchPeople(archive.people, 'John Fackler');
  assert.ok(results.length > 1);
  assert.equal(new Set(results.map(row => row.person.id)).size, results.length);
  assert.ok(searchPeople(archive.people, 'impossible nonexistent name').length === 0);
});

test('restricted profiles export no life details and provisional relationships stay provisional', () => {
  for (const row of archive.people.filter(row => !row.profile.search_allowed)) {
    assert.deepEqual(row.events, []);
    assert.equal(row.lifespan, null);
    assert.deepEqual(row.profile.places, []);
    assert.equal(lifeLabel(row), 'Name & relationships');
  }
  assert.ok(personEdges(archive, index, 'elijah-allis').some(edge => edge.status === 'unresolved'));
});

test('source links route documents locally, retain pinned original links and reject unsafe schemes', () => {
  const source = 'pkg/kinship-data/src/kinship_data/sources/README.md';
  assert.match(resolveLink('photos.md', source, archive) ?? '', /^#doc=/);
  const original = archive.files.find(path => path.startsWith('pkg/kinship-data/src/kinship_data/sources/') && path.endsWith('.jpg'))!;
  assert.equal(resolveLink(original.split('/').at(-1)!, source, archive), `https://raw.githubusercontent.com/${archive.repository}/${archive.revision}/${original}`);
  for (const unsafe of ['javascript:alert(1)', 'data:text/html,x', '//other.invalid/x', '../../../../../../../etc/passwd', 'missing.pdf']) {
    assert.equal(resolveLink(unsafe, source, archive), undefined);
  }
  assert.equal(resolveLink('https://example.org/record', source, archive), 'https://example.org/record');
  assert.equal(plotText('<script>&'), '&lt;script&gt;&amp;');
});

test('deep links round-trip navigation state and retain original person/document URLs', () => {
  assert.equal(readRoute('#person=roger').person, 'roger');
  assert.equal(readRoute('#doc=README.md&anchor=people').view, 'library');
  const state = { ...readRoute('#person=roger'), tab: 'sources' as const, scope: 'all' as const,
    branch: 'maternal-misso-paolini', depth: 3, labels: false, details: false, query: 'John & Mary' };
  assert.deepEqual(readRoute(routeHref(state)), state);
  const timeline = { ...readRoute('#view=timeline'), event: 'timeline:roger:2', year: '1918' };
  assert.deepEqual(readRoute(routeHref(timeline)), timeline);
  for (const value of ['0', '-1', '4', 'NaN', '2.5']) assert.equal(readRoute(`#depth=${value}`).depth, 1);
  assert.equal(readRoute('#tab=invalid&scope=invalid').tab, 'overview');
  assert.equal(readRoute('#tab=invalid&scope=invalid').scope, 'nearby');
});

test('all navigation scopes keep each visible couple on opposite sides of its connector', () => {
  for (const scope of ['nearby', 'ancestors', 'all'] as const) {
    for (const row of archive.people) {
      const view = selectView(archive, index, row.person.id, scope, '', 2);
      const points = new Map(view.people.map(person => [person.person.id, person.position]));
      for (const group of view.households) {
        const members = group.members.map(id => points.get(id));
        if (members.some(point => !point) || members.length !== 2) continue;
        const [left, right] = members;
        assert.ok(group.position.x > Math.min(left!.x, right!.x));
        assert.ok(group.position.x < Math.max(left!.x, right!.x));
        assert.equal(group.position.x, (left!.x + right!.x) / 2);
        assert.equal(group.position.y, left!.y);
        assert.equal(left!.y, right!.y);
      }
    }
  }
});

test('complete history groups retain every observation, privacy boundary and date qualification', () => {
  const selected = selectHistory(archive.history, index.people, '', '');
  const groups = historyGroups(selected);
  assert.deepEqual(groups.flatMap(group => group.events), archive.history);
  assert.equal(groups.at(-1)?.key, 'undated');
  assert.equal(new Set(selected.map(event => event.person_id)).size, archive.people.length);
  assert.ok(selected.some(event => event.id.startsWith('travel:')));
  assert.ok(selected.some(event => event.id.startsWith('lifespan:')));
  assert.ok(selected.some(event => event.window.kind === 'before'));
  const before = JSON.stringify(archive.history);
  const filtered = selectHistory(archive.history, index.people, 'Roger', 'maternal-misso-paolini');
  assert.ok(filtered.length > 0 && filtered.length < selected.length);
  assert.equal(JSON.stringify(archive.history), before);
  for (const event of selected.filter(event => !index.people.get(event.person_id)!.profile.search_allowed)) {
    assert.equal(event.window.start, null);
    assert.equal(event.window.end, null);
    assert.equal(event.record.date, 'Undated');
    assert.deepEqual(event.record.sources ?? [], []);
  }
});

test('person selection, scope and branch filters never mutate the full archive', () => {
  const before = JSON.stringify(archive);
  for (const row of archive.people) {
    const focused = selectView(archive, index, row.person.id, 'nearby', '', 1);
    assert.ok(focused.people.some(person => person.person.id === row.person.id));
  }
  const maternal = selectView(archive, index, 'tree-proband', 'all', 'maternal-misso-paolini', 2);
  assert.ok(maternal.people.length < archive.people.length);
  assert.ok(maternal.people.every(row => row.person.branch === 'maternal-misso-paolini'));
  assert.equal(JSON.stringify(archive), before);
});

test('crowded map labels remain contained and nonoverlapping at different zoom scales', () => {
  const candidates = [
    { id: 'a', name: 'A long family name', x: 100, y: 40 },
    { id: 'b', name: 'Another family name', x: 110, y: 40 },
    { id: 'c', name: 'Third person', x: 230, y: 120 },
  ];
  const before = JSON.stringify(candidates);
  const compact = readableLabels(candidates, 'b', 400, 220, text => text.length * 7);
  assert.ok(compact.some(label => label.id === 'b'));
  assert.ok(!compact.some(label => label.id === 'a'));
  const expanded = readableLabels(candidates.map((row, i) => ({ ...row, x: 100 + i * 220 })), 'b', 700, 220, text => text.length * 7);
  assert.equal(expanded.length, 3);
  for (const labels of [compact, expanded]) {
    for (const a of labels) {
      assert.ok(a.x >= 0 && a.y >= 0);
      for (const b of labels.filter(other => other.id !== a.id)) {
        assert.ok(a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y);
      }
    }
  }
  assert.equal(JSON.stringify(candidates), before);
});
