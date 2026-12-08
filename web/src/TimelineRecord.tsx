import { useState } from 'react';
import { TimelineEvidenceMarks } from './TimelineEvidenceMarks';
import type { TimelineRecordKind } from './TimelineEvidenceMarks';
import type { LifeEvent, WebArchive } from './archive.generated';
import { Markdown, SourceText } from './Markdown';
import { sourceDocument } from './model';
import type { Index } from './model';
import { routeHref } from './routes';
import type { Route } from './routes';
import { sourceHref } from './sourceReferences';
import { defaultTimelineRecordPreferences, OriginalRecords } from './TimelineRecordOptions';
import type { TimelineRecordPreferences } from './TimelineRecordOptions';

type Props = {
  record: LifeEvent;
  personId: string;
  archive: WebArchive;
  index: Index;
  route: Route;
  kind?: TimelineRecordKind;
  options?: TimelineRecordPreferences;
  compactCitations?: boolean;
};

/** Render the same reviewed evidence on the family timeline and the person's timeline tab. */
export function TimelineRecord({ record, personId, archive, index, route, kind = 'Timeline record', options = defaultTimelineRecordPreferences, compactCitations = false }: Props) {
  const [citationDetailsOpen, setCitationDetailsOpen] = useState(false);
  const details = archive.timeline_details.filter(detail => detail.person_id === personId &&
    detail.date === record.date && detail.claim === record.event && record.sources?.includes(detail.source_id));
  const primary = details[0];
  const related = [...new Set([...(record.related ?? []), ...details.flatMap(detail => detail.related)])]
    .flatMap(id => id !== personId && index.people.has(id) ? [{ id, name: index.people.get(id)!.person.name }] : []);
  const citations = [...new Set(record.sources ?? [])];
  return <>
    <p><SourceText text={primary?.summary ?? record.event} archive={archive} /></p>
    {options.details && details.map(detail => <p className="history-record-detail" key={detail.source_id}>
      <strong>Recorded place:</strong> {detail.place}<br />
      <strong>Record locator:</strong> {detail.locator}
    </p>)}
    {options.related && !!related.length && <p className="history-related">Related: {related.map(({ id, name }, i) =>
      <span key={id}>{i ? '; ' : ''}<a href={routeHref(route, { view: 'tree', person: id, tab: 'overview', details: true, query: '', branch: '' })}>{name}</a></span>)}</p>}
    <TimelineEvidenceMarks status={record.status} kind={kind} />
    {options.details && record.basis && <p className="event-basis"><SourceText text={record.basis} archive={archive} /></p>}
    {options.sources && !!citations.length && <div className="source-chips">{citations.map(id =>
      <a key={id} href={sourceHref(id)} aria-label={compactCitations ? undefined : `View source ${id}`}>{id}</a>)}</div>}
    {options.sources && !!citations.length && <details className="event-evidence" onToggle={event => setCitationDetailsOpen(event.currentTarget.open)}>
      <summary>{citations.length === 1 ? 'Source details' : `Source details (${citations.length})`}</summary>
      {citationDetailsOpen && citations.map(id => {
        const source = index.sources.get(id);
        return source && <div key={id}><Markdown text={source.record} from={sourceDocument} archive={archive} />
          <Markdown text={source.note} from={sourceDocument} archive={archive} /></div>;
      })}
    </details>}
    {options.originals && <OriginalRecords archive={archive} sourceIds={citations} />}
  </>;
}
