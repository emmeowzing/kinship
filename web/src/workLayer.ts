import type { WebWork } from './archive.generated';

export const workColors = {
  'Agriculture': '#47713a',
  'Trades & industry': '#9b4d24',
  'Care & household work': '#944a72',
  'Business & public services': '#35638f',
  'Civic contributions': '#13796f',
  'Military service': '#69509a',
  'Employer known, role unclear': '#746337',
  'Other recorded work': '#825356',
  'Several kinds of work or service': '#222c3c',
} as const;

type WorkGroup = Exclude<keyof typeof workColors, 'Several kinds of work or service'>;
type WorkDisplay = { color: string; roles: string[] };

function group(row: WebWork): WorkGroup {
  if (row.kind === 'military') return 'Military service';
  if (row.kind === 'civic') return 'Civic contributions';
  switch (row.category) {
    case 'Agriculture': return 'Agriculture';
    case 'Carpentry': case 'Cigar making': case 'Cold storage': case 'Manufacturing': case 'Mechanical work':
      return 'Trades & industry';
    case 'Care work': case 'Nursing': case 'Public health': case 'Household work':
      return 'Care & household work';
    case 'Banking': case 'Dispatch': return 'Business & public services';
    case 'Employer known / role unknown': return 'Employer known, role unclear';
    default: return 'Other recorded work';
  }
}

export function indexWork(rows: readonly WebWork[]): Map<string, WorkDisplay> {
  const records = new Map<string, { groups: Set<WorkGroup>; roles: Set<string> }>();
  for (const row of rows) {
    const entry = records.get(row.person_id) ?? { groups: new Set<WorkGroup>(), roles: new Set<string>() };
    entry.groups.add(group(row));
    entry.roles.add(`${row.role} (${row.sources.join(', ')})`);
    records.set(row.person_id, entry);
  }
  const index = new Map<string, WorkDisplay>();
  for (const [id, entry] of records) {
    const kind = entry.groups.size > 1 ? 'Several kinds of work or service' : Array.from(entry.groups)[0];
    index.set(id, { color: workColors[kind], roles: Array.from(entry.roles).sort() });
  }
  return index;
}
