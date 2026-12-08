import type { LifeEvent, WebArchive, WebHistoryEvent } from './archive.generated';
import { originalRecordAssets } from './originalRecords';

export type SourceGroup = { id: string; role?: 'Family context only' };

/** Each source gets one disclosure per card, in its first observation's order. */
export function projectTimelineSources(personId: string, record: LifeEvent, references: NonNullable<WebHistoryEvent['references']> = []) {
  const seen = new Set<string>();
  return [{ id: '', record }, ...references].map(observation =>
    (observation.record.sources ?? []).flatMap((id): SourceGroup[] => {
      if (seen.has(id)) return [];
      seen.add(id);
      // S11 is Pearl's death notice: useful family context, not proof of Bonnie's death date.
      return personId === 'bonnie' && observation.id === 'lifespan:bonnie:death_year' && id === 'S11'
        ? [{ id, role: 'Family context only' }] : [{ id }];
    }));
}

/** Deduplicate the actual original-document destinations, even across different source IDs. */
export function projectOriginalDestinations(groups: readonly SourceGroup[][], archive: WebArchive) {
  const seen = new Set<string>();
  return groups.map(group => {
    const originals = new Map<string, ReturnType<typeof originalRecordAssets>>();
    for (const { id } of group) {
      const source = archive.sources.find(candidate => candidate.id === id);
      if (!source) continue;
      const assets = originalRecordAssets(source, archive).filter(asset => {
        if (seen.has(asset.href)) return false;
        seen.add(asset.href);
        return true;
      });
      originals.set(id, assets);
    }
    return originals;
  });
}
