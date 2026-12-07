import type { WebHistoryEvent, WebPerson } from './archive.generated';

export type HistoryGroup = { key: string; events: WebHistoryEvent[] };

/** Match permitted people, date wording, narratives and citations without changing source order. */
export function selectHistory(events: WebHistoryEvent[], people: ReadonlyMap<string, WebPerson>, query: string, branch: string): WebHistoryEvent[] {
  const normalize = (value: string) => value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const terms = normalize(query).trim().split(/\s+/).filter(Boolean);
  return events.filter(event => {
    const person = people.get(event.person_id);
    if (!person || (branch && person.person.branch !== branch)) return false;
    const text = normalize([person.person.name, event.record.date, event.record.event, event.record.basis,
      ...(event.record.sources ?? []), ...(event.references ?? []).flatMap(({ record }) =>
        [record.date, record.event, record.basis, ...(record.sources ?? [])])].join(' '));
    return terms.every(term => text.includes(term));
  });
}

/** Group chronological anchors for navigation while leaving open bounds and undated observations explicit. */
export function historyGroups(events: WebHistoryEvent[]): HistoryGroup[] {
  const groups = new Map<string, WebHistoryEvent[]>();
  for (const event of events) {
    const { start, end } = event.window;
    const anchor = start == null ? end : end == null ? start : (start + end) / 2;
    const key = anchor == null ? 'undated' : String(Math.floor(anchor));
    const entries = groups.get(key) ?? [];
    entries.push(event);
    groups.set(key, entries);
  }
  return [...groups].map(([key, entries]) => ({ key, events: entries }));
}
