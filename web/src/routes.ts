import type { Scope } from './model';

export type DetailTab = 'overview' | 'family' | 'timeline' | 'sources';
export type ViewName = 'tree' | 'library' | 'timeline';
export type Route = {
  view: ViewName; person: string; doc: string; anchor: string; tab: DetailTab;
  scope: Scope; branch: string; depth: number; labels: boolean; details: boolean;
  query: string; event: string; year: string;
};

/** Decode shareable view state, accepting the original person/doc links and bounded control values. */
export function readRoute(hash: string, defaultDetails = false): Route {
  const params = new URLSearchParams(hash.replace(/^#/, ''));
  const doc = params.get('doc') ?? '';
  const view = params.get('view');
  const tab = params.get('tab');
  const scope = params.get('scope');
  const depth = Number(params.get('depth') ?? 1);
  const year = params.get('year') ?? '';
  return {
    view: view === 'timeline' ? 'timeline' : view === 'library' || (doc && view !== 'tree') ? 'library' : 'tree',
    person: params.get('person') || 'tree-proband', doc, anchor: params.get('anchor') ?? '',
    tab: tab === 'family' || tab === 'timeline' || tab === 'sources' ? tab : 'overview',
    scope: scope === 'all' || scope === 'ancestors' ? scope : 'nearby', branch: params.get('branch') ?? '',
    depth: Number.isInteger(depth) && depth >= 1 && depth <= 3 ? depth : 1,
    labels: params.get('labels') !== '0',
    details: params.has('details') ? params.get('details') !== '0' : params.has('person') || defaultDetails,
    query: params.get('q') ?? '', event: params.get('event') ?? '',
    year: /^(\d{4}|undated)$/.test(year) ? year : '',
  };
}

/** Encode navigable state in a static-host-safe URL; DOM IDs are carried inside the fragment route. */
export function routeHref(route: Route, changes: Partial<Route> = {}): string {
  const next = { ...route, ...changes };
  const params = new URLSearchParams({ view: next.view, person: next.person });
  if (next.tab !== 'overview') params.set('tab', next.tab);
  if (next.scope !== 'nearby') params.set('scope', next.scope);
  if (next.branch) params.set('branch', next.branch);
  if (next.depth !== 1) params.set('depth', String(next.depth));
  if (!next.labels) params.set('labels', '0');
  if (!next.details) params.set('details', '0');
  if (next.query) params.set('q', next.query);
  if (next.view === 'library') {
    if (next.doc) params.set('doc', next.doc);
    if (next.anchor) params.set('anchor', next.anchor);
  }
  if (next.view === 'timeline') {
    if (next.event) params.set('event', next.event);
    if (next.year) params.set('year', next.year);
  }
  return `#${params}`;
}
