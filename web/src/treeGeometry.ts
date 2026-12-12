import type { WebEdge, WebPerson } from './archive.generated';
import { impliedAncestryEdges } from './kinship.ts';

export type PlotPoint = { x: number; y: number };
type PlotHousehold = { id: string; position: PlotPoint; members: string[] };
const structuralPeers = new Set(['spouse', 'partner', 'sibling', 'half-sibling', 'membership']);

// A document observation is not a generational anchor. Keep isolated research
// leads in directory, details and timeline without plotting an inferred lineage.
export function unplacedResearchLeads(people: WebPerson[], edges: WebEdge[]): WebPerson[] {
  const attached = new Set(edges.flatMap(edge => edge.kind === 'possible-same-person' ? [] : [edge.a, edge.b]));
  return people.filter(row => row.person.status === 'unresolved' && !attached.has(row.person.id)
    && row.lifespan?.birth_year == null && !row.lifespan?.birth_year_range);
}

export function treeGeometry(people: WebPerson[], households: PlotHousehold[], edges: WebEdge[], showAncestorShortcuts = false) {
  const points = new Map([
    ...people.map(row => [row.person.id, row.position] as const),
    ...households.map(row => [row.id, row.position] as const),
  ]);
  const rows = new Map<number, { id: string; x: number }[]>();
  for (const [id, { x, y }] of points) {
    const row = rows.get(y) ?? [];
    row.push({ id, x });
    rows.set(y, row);
  }
  const levels = [...rows.keys()].sort((a, b) => a - b);
  const clearances = new Map(levels.map((y, i) => [y, (levels[i + 1] ?? y + 129) - y]));
  const paths = new Map<string, PlotPoint[]>();
  const implied = showAncestorShortcuts ? new Set<string>() : impliedAncestryEdges(people, edges);
  for (const edge of edges) {
    if (implied.has(edge.id)) continue;
    const a = points.get(edge.a), b = points.get(edge.b);
    if (!a || !b) continue;
    const lo = Math.min(a.x, b.x), hi = Math.max(a.x, b.x);
    // Drawing a same-row line through intermediate people falsely joins their
    // nodes. Reserve straight row segments for local structural relationships.
    const connector = ['spouse', 'partner'].includes(edge.kind)
      ? households.find(group => group.members.includes(edge.a) && group.members.includes(edge.b))?.id : undefined;
    const intervening = (rows.get(a.y) ?? []).filter(point => point.id !== connector && point.x > lo && point.x < hi).length;
    if (a.y !== b.y || hi === lo || (intervening === 0 && structuralPeers.has(edge.kind))) {
      paths.set(edge.id, [a, b]);
      continue;
    }
    const gap = clearances.get(a.y) ?? 129;
    const rise = gap * (0.31 + 0.29 * intervening / (intervening + 7));
    const arc = Array.from({ length: 15 }, (_, i) => {
      const t = (i + 1) / 16;
      const horizontal = t * t * (3 - 2 * t);
      return { x: a.x + (b.x - a.x) * horizontal, y: a.y + rise * Math.sin(t * Math.PI) };
    });
    paths.set(edge.id, [a, ...arc, b]);
  }
  return { paths, points, implied };
}
