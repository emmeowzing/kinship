import type { WebArchive, WebEdge } from './archive.generated';

type ParentMap = Map<string, WebEdge[]>;
type Ancestry = Map<string, WebEdge[]>;
type CousinBasis = 'source-supported' | 'family-reported';
export type CousinRelation = {
  kind: 'calculated'; id: string; degree: number; removed: number; basis: CousinBasis;
  paths: { ancestor: string; from: WebEdge[]; to: WebEdge[] }[];
} | { kind: 'recorded'; id: string; statements: WebEdge[] };
export type CousinFilter = string;

const supported = new Set(['documented', 'transcription-supported']);
const parentKinds = new Set(['parent-child', 'biological-parent-child', 'adoptive-parent-child']);

/** A cited assertion names non-adjacent ancestors without asserting an intermediate parent. */
export function isCitedAncestorGap(edge: WebEdge): boolean {
  return (edge.kind === 'grandparent-grandchild' || edge.kind === 'great-grandparent-great-grandchild')
    && supported.has(edge.status) && edge.sources.length > 0;
}

// Limit ancestry inference to the compiler's explicitly reviewed parent rules.
export function isInferredParent(edge: WebEdge): boolean {
  return edge.status === 'inferred' && edge.sources.length > 0
    && (edge.id.startsWith('derived/birth-during-recorded-marriage/')
      || edge.id.startsWith('derived/reviewed-sibling-ancestry/'));
}

function indexParents(archive: Pick<WebArchive, 'people' | 'edges'>, includeReported: boolean, biologicalOnly = false, includeInferred = false): ParentMap {
  const ids = new Set(archive.people.map(row => row.person.id));
  const parents: ParentMap = new Map();
  for (const edge of archive.edges) {
    if (!parentKinds.has(edge.kind) || (biologicalOnly && edge.kind === 'adoptive-parent-child') || edge.a === edge.b || !ids.has(edge.a) || !ids.has(edge.b)) continue;
    const cited = edge.sources.length > 0 && supported.has(edge.status);
    if (!cited && !(includeReported && edge.status === 'family-reported')
      && !(includeInferred && isInferredParent(edge))) continue;
    parents.set(edge.b, [...parents.get(edge.b) ?? [], edge]);
  }
  for (const edges of parents.values()) {
    edges.sort((a, b) => Number(a.status === 'family-reported') - Number(b.status === 'family-reported')
      || a.a.localeCompare(b.a) || a.id.localeCompare(b.id));
  }
  return parents;
}

/** Keep a plot shortcut only until the visible, cited parent steps support that same degree. */
export function impliedAncestryEdges(people: WebArchive['people'], edges: WebEdge[]): Set<string> {
  const gaps = edges.filter(edge => edge.a !== edge.b && (isCitedAncestorGap(edge)
    || (edge.status === 'family-reported'
      && (edge.kind === 'grandparent-grandchild' || edge.kind === 'great-grandparent-great-grandchild'))));
  if (!gaps.length) return new Set();
  const identified = people.filter(row => row.person.status !== 'unresolved');
  const ids = new Set(identified.map(row => row.person.id));
  // Neither a household nor a social, reported, inferred or uncited link proves a blood chain.
  const parents = indexParents({ people: identified, edges }, false, true);
  const reaches = (current: string, ancestor: string, steps: number, visited: ReadonlySet<string>): boolean => {
    if (current === ancestor) return steps === 0;
    if (steps === 0) return false;
    const next = new Set([...visited, current]);
    return (parents.get(current) ?? []).some(edge => !next.has(edge.a) && reaches(edge.a, ancestor, steps - 1, next));
  };
  return new Set(gaps.filter(edge => ids.has(edge.a) && ids.has(edge.b) && reaches(
    edge.b, edge.a, edge.kind === 'grandparent-grandchild' ? 2 : 3, new Set(),
  )).map(edge => edge.id));
}

function ancestry(parents: ParentMap, start: string): Ancestry {
  const paths: Ancestry = new Map([[start, []]]);
  const queue = [start];
  for (let i = 0; i < queue.length; i++) {
    const id = queue[i];
    for (const edge of parents.get(id) ?? []) {
      if (paths.has(edge.a)) continue;
      paths.set(edge.a, [...paths.get(id)!, edge]);
      queue.push(edge.a);
    }
  }
  return paths;
}

/** Trace display evidence without fabricating a parent between cited generations. */
export function traceAncestry(archive: WebArchive, root: string, includeReported = false, includeInferred = false) {
  // Cousin degrees and removals still use only one individual parent assertion per step.
  const links = indexParents(archive, includeReported, true, includeInferred);
  const peopleIds = new Set(archive.people.map(row => row.person.id));
  for (const edge of archive.edges) {
    if (!isCitedAncestorGap(edge) || edge.a === edge.b || !peopleIds.has(edge.a) || !peopleIds.has(edge.b)) continue;
    links.set(edge.b, [...links.get(edge.b) ?? [], edge]);
  }
  const people = new Set(ancestry(links, root).keys());
  const edges = new Set([...people].flatMap(id => (links.get(id) ?? []).map(edge => edge.id)));
  return { people, edges };
}

function matchCousin(left: Ancestry, right: Ancestry, id: string): CousinRelation | undefined {
  const shared = [...left].flatMap(([ancestor, from]) => {
    const to = right.get(ancestor);
    return to ? [{ ancestor, from, to }] : [];
  });
  if (!shared.length) return undefined;
  // Direct lines, siblings, and aunt/uncle relationships are not reclassified as cousins through older ancestors.
  if (shared.some(path => path.from.length === 0 || path.to.length === 0)) return undefined;
  const distances = (a: typeof shared[number]) => [Math.min(a.from.length, a.to.length), Math.abs(a.from.length - a.to.length)];
  shared.sort((a, b) => a.from.length + a.to.length - b.from.length - b.to.length
    || distances(a)[1] - distances(b)[1] || a.ancestor.localeCompare(b.ancestor));
  const best = shared[0];
  const [steps, removed] = distances(best);
  if (steps < 2) return undefined;
  const paths = shared.filter(path => {
    const [otherSteps, otherRemoved] = distances(path);
    return otherSteps === steps && otherRemoved === removed;
  });
  const basis = paths.some(path => [...path.from, ...path.to].every(edge => supported.has(edge.status)))
    ? 'source-supported' : 'family-reported';
  return { kind: 'calculated', id, degree: steps - 1, removed, paths, basis };
}

/** Derive ordinary cousin degree/removal only from actual, directed parent statements. */
export function cousinsOf(archive: WebArchive, focus: string, includeReported = false): Map<string, CousinRelation> {
  const strict = indexParents(archive, false);
  const permissive = includeReported ? indexParents(archive, true) : strict;
  const strictFocus = ancestry(strict, focus);
  const permissiveFocus = includeReported ? ancestry(permissive, focus) : strictFocus;
  const statements = new Map<string, WebEdge[]>();
  for (const edge of archive.edges) {
    if (edge.kind !== 'cousin') continue;
    const id = edge.a === focus ? edge.b : edge.b === focus ? edge.a : '';
    if (id && id !== focus) statements.set(id, [...statements.get(id) ?? [], edge]);
  }
  const result = new Map<string, CousinRelation>();
  for (const row of archive.people) {
    const id = row.person.id;
    if (id === focus) continue;
    const relation = matchCousin(strictFocus, ancestry(strict, id), id)
      ?? (includeReported ? matchCousin(permissiveFocus, ancestry(permissive, id), id) : undefined);
    if (relation) result.set(id, relation);
    else if (statements.has(id)) result.set(id, { kind: 'recorded', id, statements: statements.get(id)! });
  }
  return result;
}

function ordinal(value: number): string {
  if (value === 1) return 'First';
  if (value === 2) return 'Second';
  if (value === 3) return 'Third';
  const last = value % 10;
  const suffix = value % 100 >= 11 && value % 100 <= 13 ? 'th' : last === 1 ? 'st' : last === 2 ? 'nd' : last === 3 ? 'rd' : 'th';
  return `${value}${suffix}`;
}

export function cousinLabel(relation: CousinRelation): string {
  if (relation.kind === 'recorded') return 'Cousin · degree not established';
  return `${ordinal(relation.degree)} cousin${relation.removed === 0 ? '' : relation.removed === 1
    ? ' once removed' : relation.removed === 2 ? ' twice removed' : ` ${relation.removed} times removed`}`;
}

export function cousinKey(relation: CousinRelation): string {
  return relation.kind === 'recorded' ? 'recorded' : `${relation.degree}:${relation.removed}`;
}

export function matchesCousin(relation: CousinRelation | undefined, filter: CousinFilter): boolean {
  return !filter || (!!relation && (filter === 'any' || cousinKey(relation) === filter));
}

export function cousinOptions(relations: Map<string, CousinRelation>): [string, string][] {
  const ranked = [...relations.values()].filter(relation => relation.kind === 'calculated')
    .sort((a, b) => a.degree - b.degree || a.removed - b.removed);
  const options = new Map(ranked.map(relation => [cousinKey(relation), cousinLabel(relation)]));
  if ([...relations.values()].some(relation => relation.kind === 'recorded')) options.set('recorded', 'Degree not established');
  return [...options];
}
