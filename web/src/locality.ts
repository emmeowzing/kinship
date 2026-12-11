import type { WebArchive, WebHistoryEvent } from './archive.generated';

export const localityModes = [
  ['birth', 'Birth location'],
  ['death', 'Death location'],
  ['residence', 'Places lived'],
] as const;
export type LocalityMode = '' | typeof localityModes[number][0];
type Observation = NonNullable<WebArchive['localities']>[number];

export function readLocalityMode(value: string | null): LocalityMode {
  return value === 'birth' || value === 'death' || value === 'residence' ? value : '';
}

export function readLocalityPlace(value: string | null): string {
  return value && /^[a-z0-9][a-z0-9-]{0,99}$/.test(value) ? value : '';
}

export function localityIndex(observations: readonly Observation[], mode: LocalityMode) {
  const byPerson = new Map<string, Observation[]>();
  const places = new Map<string, string>();
  for (const observation of observations) {
    if (observation.kind !== mode) continue;
    const entries = byPerson.get(observation.person_id) ?? [];
    entries.push(observation);
    byPerson.set(observation.person_id, entries);
    places.set(observation.place_id, observation.name);
  }
  return {
    byPerson,
    places: [...places].sort((a, b) => a[1].localeCompare(b[1]) || a[0].localeCompare(b[0])),
  };
}

export function personLocalities(observations: readonly Observation[]) {
  return [...new Map(observations.map(row => [row.place_id, row.name])).entries()];
}

export const unknownLocalityColor = '#8b8490';
export const multipleLocalitiesColor = '#6a5572';

export function localityColor(place: string): string {
  let hash = 2166136261;
  for (const character of place) hash = Math.imul(hash ^ character.charCodeAt(0), 16777619);
  return `hsl(${(hash >>> 0) % 360} 57% 38%)`;
}

/** Never infer event location from a person's birthplace or an unrelated residence. */
export function matchesLocalityEvent(event: WebHistoryEvent, observations: readonly Observation[], place: string): boolean {
  const citations = new Set([...(event.record.sources ?? []),
    ...(event.references ?? []).flatMap(reference => reference.record.sources ?? [])]);
  return observations.some(observation => {
    if (observation.place_id !== place || !observation.sources.some(source => citations.has(source))) return false;
    // A date and citation both need to match. Unknown/open intervals cannot establish a card's locality.
    const { start, end } = observation.window;
    const eventsStart = event.window.start, eventsEnd = event.window.end;
    if (start == null || end == null || eventsStart == null || eventsEnd == null) return false;
    if (start === end && eventsStart === eventsEnd) return start === eventsStart;
    return (start === end ? start >= eventsStart && start < eventsEnd
      : eventsStart === eventsEnd ? eventsStart >= start && eventsStart < end
        : start < eventsEnd && eventsStart < end);
  });
}
