/** Presentation categories only; never infer new facts or change evidence status. */
export const timelineCategories = [
  { id: 'birth', label: 'Birth and baptism' },
  { id: 'marriage', label: 'Marriage and divorce' },
  { id: 'death', label: 'Death and burial' },
  { id: 'residence', label: 'Census and residence' },
  { id: 'travel', label: 'Travel and immigration' },
  { id: 'work', label: 'Work and education' },
  { id: 'service', label: 'Military service' },
  { id: 'property', label: 'Property and probate' },
  { id: 'other', label: 'Other / unknown' },
] as const;

export type TimelineCategory = typeof timelineCategories[number]['id'];

export function parseHiddenTimelineCategories(value: string | null): TimelineCategory[] {
  const ids = new Set(value?.split(','));
  return timelineCategories.flatMap(({ id }) => ids.has(id) ? [id] : []);
}

/** Classify the primary observation, not people, citations, or secondary facts in its text. */
export function timelineCategory(id: string, text: string): TimelineCategory {
  const claim = text.trim().toLowerCase();
  if (id.startsWith('travel:')) return 'travel';
  if (/^(?:born|birth|bapti[sz](?:ed|m)|christened)\b/.test(claim)) return 'birth';
  if (/^(?:(?:first |second |third )?marriage|married|remarried|divorc(?:ed|e)|wedding)\b/.test(claim)) return 'marriage';
  if (/^(?:died|death|buried|burial|interred|interment|obituary)\b/.test(claim) ||
      /^(?:cemetery|grave marker).{0,45}\b(?:burial|interment|grave|buried)\b/.test(claim)) return 'death';
  if (/^(?:\d{4}\s+)?(?:census|resid(?:ed|ence)|lived|household|enumerated|recorded in (?:the )?.{0,45}household)\b/.test(claim) ||
      /^[^.;]{1,45}\bcensus(?: transcription| return| schedule)\b/.test(claim)) return 'residence';
  if (/^(?:immigrat(?:ed|ion)|emigrat(?:ed|ion)|arrived|passenger|travel(?:led|ed)?|naturaliz(?:ed|ation)|citizenship)\b/.test(claim)) return 'travel';
  if (/^(?:military|enlisted|draft registration|army|navy|served in the (?:u\.s\. )?(?:army|navy|marines|air force)|discharged from)\b/.test(claim)) return 'service';
  if (/^(?:deed|land|property|probate|estate|purchased|patent|will recorded)\b/.test(claim)) return 'property';
  if (/^(?:worked|work|occupation|employment|employed|apprentice|attended school|graduated|education|retired)\b/.test(claim)) return 'work';
  return 'other';
}
