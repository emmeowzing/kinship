import type { WebPerson } from './archive.generated';

export const sortNames = {
  name: 'Name A–Z', 'longest': 'Longest lived first', 'shortest': 'Shortest lived first',
  earliest: 'Earliest birth first', latest: 'Most recent birth first',
} as const;
export type PeopleSort = keyof typeof sortNames;
export type LifeFilter = '' | 'birth' | 'complete' | 'unknown';
export type Window = { low: number; high: number; approximate: boolean };

export function birthWindow(row: WebPerson): Window | undefined {
  return endpoint(row, 'birth');
}

/** Use published endpoints only; a missing death is never treated as an age today. */
export function lifespanWindow(row: WebPerson): Window | undefined {
  const birth = endpoint(row, 'birth');
  const death = endpoint(row, 'death');
  if (!birth || !death || death.high < birth.low) return undefined;
  return {
    low: Math.max(0, death.low - birth.high),
    high: death.high - birth.low,
    approximate: birth.approximate || death.approximate,
  };
}

function endpoint(row: WebPerson, side: 'birth' | 'death'): Window | undefined {
  if (!row.profile.search_allowed || !row.lifespan) return undefined;
  const range = row.lifespan[`${side}_year_range`];
  const year = row.lifespan[`${side}_year`];
  if (range) return { low: range[0], high: range[1], approximate: true };
  if (year == null) return undefined;
  return { low: year, high: year, approximate: row.lifespan[`estimated_${side}`] ?? false };
}

export function filterLifeDates(row: WebPerson, filter: LifeFilter): boolean {
  if (filter === 'birth') return !!birthWindow(row);
  if (filter === 'complete') return !!lifespanWindow(row);
  if (filter === 'unknown') return !birthWindow(row);
  return true;
}

export function lifespanSortLabel(row: WebPerson): string {
  const span = lifespanWindow(row);
  if (!span) return 'Recorded lifespan not established';
  return `${span.low === span.high ? `${span.approximate ? 'c. ' : ''}${span.low}` : `${span.low}–${span.high}`} years between recorded endpoints`;
}

/** Unknown dates stay last in either direction; overlapping bounds are not resolved to a guessed year. */
export function sortDirectory(rows: WebPerson[], sort: PeopleSort): WebPerson[] {
  const byName = (a: WebPerson, b: WebPerson) => a.person.name.localeCompare(b.person.name) || a.person.id.localeCompare(b.person.id);
  if (sort === 'name') return [...rows].sort(byName);
  const endpointForSort = sort === 'longest' || sort === 'shortest' ? lifespanWindow : birthWindow;
  const direction = sort === 'earliest' || sort === 'shortest' ? 1 : -1;
  return [...rows].sort((a, b) => {
    const first = endpointForSort(a);
    const second = endpointForSort(b);
    if (!first || !second) return first ? -1 : second ? 1 : byName(a, b);
    const order = direction === 1
      ? first.low - second.low || first.high - second.high
      : second.high - first.high || second.low - first.low;
    return order || Number(first.approximate) - Number(second.approximate) || byName(a, b);
  });
}
