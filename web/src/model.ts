import type { WebArchive, WebEdge, WebPerson } from './archive.generated';

export type Scope = 'nearby' | 'ancestors' | 'all';
export type Index = ReturnType<typeof indexArchive>;
export const archiveDirectory = 'pkg/kinship-data/src/kinship_data';
export const sourceDocument = `${archiveDirectory}/sources/README.md`;
export const branchNames: Record<string, string> = {
  'maternal-misso-paolini': 'Misso & Paolini',
  'paternal-doyle': 'Doyle & Barry',
  both: 'Shared family',
  'fackler-leads': 'Fackler research',
};
export const branchColors: Record<string, string> = {
  'maternal-misso-paolini': '#227D6A',
  'paternal-doyle': '#4668A2',
  both: '#665987',
  'fackler-leads': '#986623',
};
const parentKinds = new Set(['parent-child', 'biological-parent-child', 'adoptive-parent-child',
  'grandparent-grandchild', 'great-grandparent-great-grandchild', 'lineage']);

/** Index independent identities; expanding a household supplies navigation only. */
export function indexArchive(archive: WebArchive) {
  const people = new Map(archive.people.map(row => [row.person.id, row]));
  const households = new Map(archive.households.map(row => [row.id, row]));
  const documents = new Map(archive.documents.map(row => [row.path, row]));
  const sources = new Map(archive.sources.map(row => [row.id, row]));
  const adjacent = new Map(archive.people.map(row => [row.person.id, new Set<string>()]));
  const parents = new Map(archive.people.map(row => [row.person.id, new Set<string>()]));
  const expand = (id: string): string[] => households.get(id)?.members ?? [id];
  for (const edge of archive.edges) {
    for (const a of expand(edge.a)) {
      for (const b of expand(edge.b)) {
        if (a === b) continue;
        adjacent.get(a)?.add(b);
        adjacent.get(b)?.add(a);
        if (parentKinds.has(edge.kind)) parents.get(b)?.add(a);
      }
    }
  }
  return { people, households, documents, sources, adjacent, parents };
}

/** Traverse bounded research links without treating a path as proved kinship. */
export function traverse(adjacency: Map<string, Set<string>>, start: string, depth: number): Set<string> {
  const found = new Set<string>();
  if (!adjacency.has(start)) return found;
  const queue: [string, number][] = [[start, 0]];
  for (let cursor = 0; cursor < queue.length; cursor++) {
    const [id, distance] = queue[cursor];
    if (found.has(id)) continue;
    found.add(id);
    if (distance < depth) {
      for (const neighbor of adjacency.get(id) ?? []) queue.push([neighbor, distance + 1]);
    }
  }
  return found;
}

/** Select a view while retaining the full source archive and parallel edge statements. */
export function selectView(archive: WebArchive, index: Index, selected: string, scope: Scope, branch: string, depth: number) {
  const ids = scope === 'all' ? new Set(index.people.keys())
    : traverse(scope === 'ancestors' ? index.parents : index.adjacent, selected, scope === 'ancestors' ? Infinity : depth);
  const people = archive.people.filter(row => ids.has(row.person.id) && (!branch || row.person.branch === branch));
  const visible = new Set(people.map(row => row.person.id));
  const households = archive.households.filter(group => group.members.some(id => visible.has(id)));
  for (const group of households) visible.add(group.id);
  const edges = archive.edges.filter(edge => visible.has(edge.a) && visible.has(edge.b));
  if (scope === 'all') return { people, households, edges };

  // Compact an induced neighborhood without changing its generation order or source claims.
  const rows = new Map<number, { id: string; x: number }[]>();
  for (const node of [...people.map(row => ({ id: row.person.id, ...row.position })), ...households.map(row => ({ id: row.id, ...row.position }))]) {
    const row = rows.get(node.y) ?? [];
    row.push(node); rows.set(node.y, row);
  }
  const positions = new Map<string, { x: number; y: number }>();
  [...rows.keys()].sort((a, b) => a - b).forEach((level, rowIndex) => {
    const row = rows.get(level)!.sort((a, b) => a.x - b.x || a.id.localeCompare(b.id));
    row.forEach((node, column) => positions.set(node.id, { x: (column - (row.length - 1) / 2) * 240, y: rowIndex * 160 }));
  });
  // Compaction may change spacing, but a complete couple still owns the connector midpoint.
  for (const group of households) {
    const members = group.members.map(id => positions.get(id)).filter(point => point !== undefined);
    if (members.length !== group.members.length || members.length < 2) continue;
    positions.set(group.id, {
      x: members.reduce((sum, point) => sum + point.x, 0) / members.length,
      y: members.reduce((sum, point) => sum + point.y, 0) / members.length,
    });
  }
  return {
    people: people.map(row => ({ ...row, position: positions.get(row.person.id)! })),
    households: households.map(row => ({ ...row, position: positions.get(row.id)! })), edges,
  };
}

/** Keep direct statements and the selected person's household ancestry in their own layer. */
export function personEdges(archive: WebArchive, index: Index, id: string): WebEdge[] {
  const groups = new Set(archive.households.filter(group => group.members.includes(id)).map(group => group.id));
  return archive.edges.filter(edge => edge.a === id || edge.b === id
    || (groups.has(edge.a) && index.people.has(edge.b))
    || (groups.has(edge.b) && index.people.has(edge.a)));
}

/** Preserve approximate, conflicting and missing endpoints in compact life labels. */
export function lifeLabel(row: WebPerson): string {
  if (!row.profile.search_allowed) return 'Name & relationships';
  if (!row.lifespan) return 'Dates not established';
  const endpoint = (kind: 'birth' | 'death') => {
    const range = row.lifespan?.[`${kind}_year_range`];
    const value = row.lifespan?.[`${kind}_year`];
    if (range) return `${range[0]}-${range[1]}`;
    return value == null ? '?' : `${row.lifespan?.[`estimated_${kind}`] ? 'c. ' : ''}${value}`;
  };
  return `${endpoint('birth')} / ${endpoint('death')}`;
}

/** Match names, permitted aliases and historical places across accent variants. */
export function searchPeople(people: WebPerson[], query: string): WebPerson[] {
  const normalize = (value: string) => value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const terms = normalize(query).trim().split(/\s+/).filter(Boolean);
  return people.filter(row => {
    const haystack = normalize([row.person.name, ...(row.profile.aliases ?? []), ...(row.profile.places ?? [])].join(' '));
    return terms.every(term => haystack.includes(term));
  }).sort((a, b) => a.person.name.localeCompare(b.person.name));
}

/** Resolve source-relative links without permitting scripts or escaping the repository. */
export function resolveLink(href: string, from: string, archive: WebArchive): string | undefined {
  if (/^https?:\/\//i.test(href)) return href;
  if (/^[a-z][a-z0-9+.-]*:/i.test(href) || href.startsWith('//')) return undefined;
  const base = new URL(from, 'https://archive.invalid/');
  const resolved = new URL(href, base);
  const path = decodeURIComponent(resolved.pathname.slice(1));
  if (resolved.origin !== base.origin || !archive.files.includes(path)) return undefined;
  if (archive.documents.some(document => document.path === path)) {
    const params = new URLSearchParams({ doc: path });
    if (resolved.hash) params.set('anchor', resolved.hash.slice(1));
    return `#${params}`;
  }
  const parts = path.split('/').map(encodeURIComponent).join('/');
  return `https://raw.githubusercontent.com/${archive.repository}/${archive.revision}/${parts}${resolved.hash}`;
}

/** Escape Plotly's supported HTML text syntax while preserving names literally. */
export function plotText(value: string): string {
  return value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}
