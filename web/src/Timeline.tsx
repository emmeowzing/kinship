import { branchColor } from './theme';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link as LinkIcon } from 'lucide-react';
import type { CSSProperties } from 'react';
import type { WebArchive } from './archive.generated';
import type { Index } from './model';
import type { HistoryGroup } from './history';
import { TimelineCategoryFilter, TimelineCategoryLabel } from './TimelineCategoryFilter';
import { timelineCategory } from './timelineCategories';
import { TimelineRecord } from './TimelineRecord';
import { defaultTimelineRecordPreferences, TimelineRecordOptions } from './TimelineRecordOptions';
import { routeHref } from './routes';
import type { Route } from './routes';

type Props = { archive: WebArchive; index: Index; groups: HistoryGroup[]; route: Route };

/** Render all permitted source observations as a scrollable, addressable chronological reading view. */
export function Timeline({ archive, index, groups, route }: Props) {
  const [options, setOptions] = useState(defaultTimelineRecordPreferences);
  const reader = useRef<HTMLDivElement>(null);
  const preserveScroll = useRef(false);
  const hidden = route.hiddenTimelineCategories;
  const visibleGroups = useMemo(() => !hidden?.length ? groups : groups.flatMap(group => {
    const events = group.events.filter(event => !hidden.includes(timelineCategory(event.id, event.record.event)));
    return events.length ? [{ ...group, events }] : [];
  }), [groups, hidden]);
  const count = visibleGroups.reduce((sum, group) => sum + group.events.length, 0);
  const selected = route.event ? visibleGroups.flatMap(group => group.events)
    .find(event => event.id === route.event || event.references?.some(reference => reference.id === route.event)) : undefined;
  const found = !route.event || !!selected;
  useEffect(() => {
    if (preserveScroll.current && !route.event) {
      preserveScroll.current = false;
      return;
    }
    const id = selected ? `event-${selected.id}` : route.year ? `year-group-${route.year}` : '';
    if (id) document.getElementById(id)?.scrollIntoView({ block: 'start' });
    else reader.current?.scrollTo({ top: 0 });
  }, [selected, route.event, route.year, groups, visibleGroups]);
  return <>
    <TimelineRecordOptions options={options} onChange={setOptions} />
    <TimelineCategoryFilter hidden={hidden ?? []}
      onChange={hiddenTimelineCategories => { window.location.hash = routeHref(route, { hiddenTimelineCategories }); }} />
    <div className="history-reader" ref={reader} tabIndex={0} aria-label="Complete family timeline"
      onClick={event => {
        if (!route.event || !(event.target instanceof Element) ||
            event.target.closest('.history-year-label, .history-event, a, button, input, select, textarea, label, summary')) return;
        preserveScroll.current = true;
        const href = routeHref(route, { event: '' });
        window.history.replaceState(null, '', href);
        window.dispatchEvent(new HashChangeEvent('hashchange'));
      }}>
    <div className="history-intro">
      <p className="eyebrow">ONE FAMILY HISTORY</p>
      <h2>Lives across generations</h2>
      <p>{count} timeline entries across {new Set(visibleGroups.flatMap(group => group.events.map(event => event.person_id))).size} people.</p>
      <p className="quiet-note">Newest first, with undated records below. Dates and evidence limits retain their original wording.
        Spacing follows the text, not elapsed time. Open date bounds are grouped by their stated limit.</p>
    </div>
    {!found && <p role="status" className="scope-note">This observation is not available in the current timeline view.</p>}
    {!count && <p className="empty-search" role="status">{hidden?.length
      ? 'No observations match the selected event types. Show more types or adjust the other filters.'
      : 'No matching observations. Try another name, date or source ID.'}</p>}
    {visibleGroups.map(group => <section className="history-year" key={group.key} id={`year-group-${group.key}`} aria-labelledby={`year-${group.key}`}>
      <h3 id={`year-${group.key}`} className="history-year-label"><a href={routeHref(route, { year: group.key, event: '' })}>{group.key === 'undated' ? 'Undated records' : group.key}</a></h3>
      <ol className="history-events">{group.events.map(event => {
        const row = index.people.get(event.person_id)!;
        const kind = event.id.startsWith('lifespan:') ? 'Lifespan register' : event.id.startsWith('travel:') ? 'Travel record'
          : event.id.startsWith('profile:') ? 'Profile summary' : 'Timeline record';
        const category = timelineCategory(event.id, event.record.event);
        return <li data-event-category={category} key={event.id} id={`event-${event.id}`} className={`history-event ${selected?.id === event.id ? 'selected-event' : ''}`}
          style={{ '--event-color': branchColor(row.person.branch) } as CSSProperties}>
          <article>
            <div className="history-event-meta"><span>{event.record.date}</span><TimelineCategoryLabel category={category} /><a className="event-permalink" href={routeHref(route, { event: event.id, year: '' })} aria-label={`Link to ${row.person.name}: ${event.record.date}`} title="Link to this observation"><LinkIcon size={16} /></a></div>
            <h4><a href={routeHref(route, { view: 'tree', person: row.person.id, tab: row.profile.search_allowed ? 'timeline' : 'overview', details: true, query: '', branch: '' })}>{row.person.name}</a></h4>
            <TimelineRecord record={event.record} personId={row.person.id} archive={archive} index={index} route={route} kind={kind} options={options} />
            {options.additionalObservations && !!event.references?.length && <details className="event-evidence">
              <summary>Additional source observations ({event.references.length})</summary>
              <ul>{event.references.map(reference => <li key={reference.id}>
                <strong>{reference.record.context_for ? 'Source note, not a life event' : reference.record.date}</strong>
                <TimelineRecord record={reference.record} personId={row.person.id} archive={archive} index={index} route={route} options={options} compactCitations />
              </li>)}</ul>
            </details>}
          </article>
        </li>;
      })}</ol>
    </section>)}
    </div>
  </>;
}
