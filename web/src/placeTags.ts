const states = new Map([
  ['AL', 'Alabama'], ['AK', 'Alaska'], ['AZ', 'Arizona'], ['AR', 'Arkansas'],
  ['CA', 'California'], ['CO', 'Colorado'], ['CT', 'Connecticut'], ['DE', 'Delaware'],
  ['FL', 'Florida'], ['GA', 'Georgia'], ['HI', 'Hawaii'], ['ID', 'Idaho'],
  ['IL', 'Illinois'], ['IN', 'Indiana'], ['IA', 'Iowa'], ['KS', 'Kansas'],
  ['KY', 'Kentucky'], ['LA', 'Louisiana'], ['ME', 'Maine'], ['MD', 'Maryland'],
  ['MA', 'Massachusetts'], ['MI', 'Michigan'], ['MN', 'Minnesota'], ['MS', 'Mississippi'],
  ['MO', 'Missouri'], ['MT', 'Montana'], ['NE', 'Nebraska'], ['NV', 'Nevada'],
  ['NH', 'New Hampshire'], ['NJ', 'New Jersey'], ['NM', 'New Mexico'], ['NY', 'New York'],
  ['NC', 'North Carolina'], ['ND', 'North Dakota'], ['OH', 'Ohio'], ['OK', 'Oklahoma'],
  ['OR', 'Oregon'], ['PA', 'Pennsylvania'], ['RI', 'Rhode Island'], ['SC', 'South Carolina'],
  ['SD', 'South Dakota'], ['TN', 'Tennessee'], ['TX', 'Texas'], ['UT', 'Utah'],
  ['VT', 'Vermont'], ['VA', 'Virginia'], ['WA', 'Washington'], ['WV', 'West Virginia'],
  ['WI', 'Wisconsin'], ['WY', 'Wyoming'], ['DC', 'District of Columbia'],
]);
const keyOf = (text: string) => text.normalize('NFC').trim().replace(/\s+/gu, ' ').toLowerCase();
const stateNames = new Map([...states.values()].map(state => [keyOf(state), state]));
const countySuffix = /\s+(?:County|Parish|Borough|Census Area)$/iu;
type PlaceTag = { label: string; exact: string; locality: string; qualified: boolean };
export type PlaceGroup = { state: string | null; labels: string[] };

/** Group only explicit U.S. states. Preserve source wording and distinct county homonyms. */
export function groupPlaceTags(places: readonly string[]): PlaceGroup[] {
  const byState = new Map<string | null, Map<string, PlaceTag>>();
  for (const place of places) {
    const literal = place.trim();
    if (!literal) continue;
    const tokens = literal.split(',').map(token => token.trim());
    const last = tokens.at(-1) ?? '';
    const state = tokens.length > 1 ? stateNames.get(keyOf(last)) ?? states.get(last.replaceAll('.', '')) ?? null : null;
    const parts = state ? tokens.slice(0, -1) : [literal];
    const label = parts.join(', ');
    if (!label.trim()) continue;
    const locality = keyOf(parts[0]);
    const exact = parts.map(keyOf).join(', ');
    const qualified = state !== null && parts.length === 2 && countySuffix.test(parts[1]);
    let group = byState.get(state);
    if (!group) {
      group = new Map();
      byState.set(state, group);
    }
    if (!group.has(exact)) group.set(exact, { label, exact, locality, qualified });
  }

  return [...byState].map(([state, tags]) => {
    const entries = [...tags.values()];
    const countyCounts = new Map<string, number>();
    for (const tag of entries) {
      if (tag.qualified) countyCounts.set(tag.locality, (countyCounts.get(tag.locality) ?? 0) + 1);
    }
    const labels = entries
      .filter(tag => tag.exact !== tag.locality || countyCounts.get(tag.locality) !== 1)
      .map(tag => tag.label);
    return { state, labels };
  });
}
