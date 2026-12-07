import { useMemo, useState } from 'react';
import type { WebArchive, WebEdge } from './archive.generated';
import type { Index } from './model';
import type { Route } from './routes';
import { routeHref } from './routes';
import { cousinLabel, cousinOptions, cousinsOf, matchesCousin } from './kinship';
import { sourceHref } from './sourceReferences';

type PanelProps = { archive: WebArchive; index: Index; person: string; route: Route; compact?: boolean };

/** Reveal the exact parent statements behind a calculated degree, without adding invented graph edges. */
export function CousinPanel({ archive, index, person, route, compact = false }: PanelProps) {
  const proband = index.people.get('tree-proband');
  const [filter, setFilter] = useState('');
  const kin = useMemo(() => cousinsOf(archive, person, route.reported), [archive, person, route.reported]);
  const personLabel = (id: string) => index.people.get(id)?.person.name ?? id;
  const rows = [...kin.values()].filter(relation => matchesCousin(relation, filter))
    .sort((a, b) => Number(a.kind !== 'calculated') - Number(b.kind !== 'calculated')
      || personLabel(a.id).localeCompare(personLabel(b.id)) || a.id.localeCompare(b.id));
  const pathsFor = (edges: WebEdge[]) => {
    const parents = edges.map(edge => personLabel(edge.a));
    return [personLabel(edges[0]?.b ?? person), ...parents].join(' → ');
  };
  const relativeToProband = useMemo(() => proband && proband.person.id !== person
    ? cousinsOf(archive, proband.person.id, route.reported).get(person) : undefined,
  [archive, person, proband, route.reported]);
  const notes = (edges: WebEdge[]) => [...new Set(edges.flatMap(edge => edge.sources))];
  const sources = (ids: string[]) => <span className="source-chips">{ids.map(id =>
    <a key={id} href={sourceHref(id)} aria-label={`View source ${id}`}>{id}</a>)}</span>;

  if (compact) return <details className="cousin-panel">
    <summary>How are we related?</summary>
    {relativeToProband ? <>
      <p>{cousinLabel(relativeToProband)} relative to {proband?.person.name}.
        {relativeToProband.kind === 'calculated' && (relativeToProband.basis === 'family-reported'
          ? ' At least one family-reported parent link is needed.' : ' Calculated from source-supported parent links.')}</p>
      {relativeToProband.kind === 'recorded' && sources(notes(relativeToProband.statements))}
      {relativeToProband.kind === 'calculated' && <ol className="kinship-ancestry">{relativeToProband.paths.map(path => <li key={path.ancestor}>
        {pathsFor(path.from)}<br />{pathsFor(path.to)}<br />
        {sources(notes([...path.from, ...path.to]))}
      </li>)}</ol>}
    </> : proband?.person.id === person ? <p>This is the starting person for the tree.</p>
      : <p>A cousin degree to the starting person is not established. This does not mean they are unrelated.</p>}
    <a href={routeHref(route, { tab: 'family', details: true })}>Explore recorded and calculated cousins</a>
  </details>;
  return <section className="cousin-panel" aria-label="Cousin relationships">
    <h3>How are these cousins related?</h3>
    <p className="quiet-note">The closest shared ancestor determines cousin degree; the difference in generations determines removal.
      {route.reported ? ' Family-reported parent links are included and marked.' : ' Only cited parent links are used to calculate degrees.'}
      {' '}Incomplete paths do not establish a degree.</p>
    <p><a className="text-link" onClick={() => setFilter('')} href={routeHref(route, { reported: !route.reported, cousins: '' })}>
      {route.reported ? 'Use cited parent links only' : 'Include family-reported parent paths'}
    </a></p>
    <label className="cousin-filter">Filter cousins<select value={filter} onChange={event => setFilter(event.target.value)}>
      <option value="">All recorded and calculated cousins</option>
      {cousinOptions(kin).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
    </select></label>
    <p aria-live="polite">{rows.length} {rows.length === 1 ? 'cousin' : 'cousins'} shown</p>
    {!rows.length && <p>No cousin relationship is established in the available evidence for this filter.</p>}
    {rows.map(row => <article key={row.id} className="relationship">
      <a className="text-link" href={routeHref(route, { person: row.id, tab: 'overview', details: true, query: '', branch: '' })}>{personLabel(row.id)}</a>
      <p>{cousinLabel(row)}</p>
      {row.kind === 'recorded' ? <>
        <p className="quiet-note">Kept as recorded ({[...new Set(row.statements.map(edge => edge.status.replaceAll('-', ' ')))].join(', ')}); exact degree and removal are not established.</p>
        {sources(notes(row.statements))}
      </> : <details><summary>{row.basis === 'family-reported' ? 'Family-reported path' : 'Show evidence path'}</summary>
        <ol className="kinship-ancestry">{row.paths.map(path => <li key={path.ancestor}>
          {pathsFor(path.from)}<br />{pathsFor(path.to)}<br />
          {sources(notes([...path.from, ...path.to]))}
        </li>)}</ol>
        {row.basis === 'family-reported' && <p className="quiet-note">At least one parent link is family-reported; sources are shown where available.</p>}
      </details>}
    </article>)}
  </section>;
}
