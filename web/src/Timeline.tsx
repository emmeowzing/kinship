import { branchColor } from './theme';
import { useEffect, useRef } from 'react';
import { Link as LinkIcon } from 'lucide-react';
import type { CSSProperties } from 'react';
import type { WebArchive } from './archive.generated';
import { resolveLink } from './model';
import type { Index } from './model';
import type { HistoryGroup } from './history';
import { SourceText } from './Markdown';
import { sourceHref } from './sourceReferences';
import { routeHref } from './routes';
import type { Route } from './routes';

type Props = { archive: WebArchive; index: Index; groups: HistoryGroup[]; route: Route };

/** Render all permitted source observations as a scrollable, addressable chronological reading view. */
export function Timeline({ archive, index, groups, route }: Props) {
  const reader = useRef<HTMLDivElement>(null);
  const count = groups.reduce((sum, group) => sum + group.events.length, 0);
  const selected = route.event ? groups.flatMap(group => group.events)
    .find(event => event.id === route.event || event.references?.some(reference => reference.id === route.event)) : undefined;
  const found = !route.event || !!selected;
  useEffect(() => {
    const id = selected ? `event-${selected.id}` : route.year ? `year-${route.year}` : '';
    if (id) document.getElementById(id)?.scrollIntoView({ block: 'start' });
    else reader.current?.scrollTo({ top: 0 });
  }, [selected, route.year, groups]);
  const study = resolveLink('studies/event-history/family-event-history.svg', 'README.md', archive);
  return <div className="history-reader" ref={reader} tabIndex={0} aria-label="Complete family timeline">
    <div className="history-intro">
      <p className="eyebrow">ONE FAMILY HISTORY</p>
      <h2>Lives across generations</h2>
      <p>{count} timeline entries across {new Set(groups.flatMap(group => group.events.map(event => event.person_id))).size} people.</p>
      <p className="quiet-note">Newest first, with undated records below. Dates and evidence limits retain their original wording.
        Spacing follows the text, not elapsed time. Open date bounds are grouped by their stated limit.</p>
      {study && <a href={study} target="_blank" rel="noopener noreferrer">Open the full-size linear calendar study</a>}
    </div>
    {!found && <p role="status" className="scope-note">This observation is not available in the current timeline view.</p>}
    {!count && <p className="empty-search">No matching observations. Try another name, date or source ID.</p>}
    {groups.map(group => <section className="history-year" key={group.key} aria-labelledby={`year-${group.key}`}>
      <h3 id={`year-${group.key}`} className="history-year-label"><a href={routeHref(route, { year: group.key, event: '' })}>{group.key === 'undated' ? 'Undated records' : group.key}</a></h3>
      <ol className="history-events">{group.events.map(event => {
        const row = index.people.get(event.person_id)!;
        const kind = event.id.startsWith('lifespan:') ? 'Lifespan register' : event.id.startsWith('travel:') ? 'Travel record'
          : event.id.startsWith('profile:') ? 'Profile summary' : 'Timeline record';
        return <li key={event.id} id={`event-${event.id}`} className={`history-event ${selected?.id === event.id ? 'selected-event' : ''}`}
          style={{ '--event-color': branchColor(row.person.branch) } as CSSProperties}>
          <article>
            <div className="history-event-meta"><span>{event.record.date}</span><a className="event-permalink" href={routeHref(route, { event: event.id, year: '' })} aria-label={`Link to ${row.person.name}: ${event.record.date}`} title="Link to this observation"><LinkIcon size={16} /></a></div>
            <h4><a href={routeHref(route, { view: 'tree', person: row.person.id, tab: row.profile.search_allowed ? 'timeline' : 'overview', details: true, query: '', branch: '' })}>{row.person.name}</a></h4>
            <p><SourceText text={event.record.event} archive={archive} /></p>
            <div className="history-status"><span className={`evidence-tag ${event.record.status === 'recorded' ? '' : 'uncertain'}`}>{event.record.status.replaceAll('-', ' ')}</span><small>{kind}</small></div>
            {event.record.basis && <p className="event-basis"><SourceText text={event.record.basis} archive={archive} /></p>}
            {!!event.record.sources?.length && <div className="source-chips">{event.record.sources.map(id => <a key={id} href={sourceHref(id)} aria-label={`View source ${id}`}>{id}</a>)}</div>}
            {!!event.references?.length && <details className="event-evidence">
              <summary>Additional source observations ({event.references.length})</summary>
              <ul>{event.references.map(reference => <li key={reference.id}>
                <strong>{reference.record.context_for ? 'Source note, not a life event' : reference.record.date}</strong> · {reference.record.status.replaceAll('-', ' ')}
                <p><SourceText text={reference.record.event} archive={archive} /></p>
                {reference.record.basis && <p className="event-basis"><SourceText text={reference.record.basis} archive={archive} /></p>}
                <div className="source-chips">{(reference.record.sources ?? []).map(id => <a key={id} href={sourceHref(id)}>{id}</a>)}</div>
              </li>)}</ul>
            </details>}
            {!!event.record.related?.length && <p className="history-related">Related: {event.record.related.map((id, i) => <span key={id}>{i ? '; ' : ''}<a href={routeHref(route, { view: 'tree', person: id, tab: 'overview', details: true, query: '', branch: '' })}>{index.people.get(id)?.person.name ?? id}</a></span>)}</p>}
          </article>
        </li>;
      })}</ol>
    </section>)}
  </div>;
}
