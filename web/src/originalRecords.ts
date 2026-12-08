import type { WebArchive } from './archive.generated';
import { resolveLink, sourceDocument } from './model.ts';

export type OriginalAsset = { href: string; label: string; kind: 'image' | 'pdf' };

/** Only preview inventoried, immutable raster images or PDFs from the public records directory. */
export function originalRecordAssets(
  source: WebArchive['sources'][number], archive: WebArchive,
): OriginalAsset[] {
  if (archive.repository !== 'lavenvale/kinship' || !/^[a-f0-9]{40}$/.test(archive.revision)) return [];
  const directory = sourceDocument.slice(0, sourceDocument.lastIndexOf('/') + 1);
  const prefix = `https://raw.githubusercontent.com/${archive.repository}/${archive.revision}/${directory}`;
  const assets = new Map<string, OriginalAsset>();
  for (const match of `${source.record}\n${source.note}`.matchAll(/\[([^\]\n]+)\]\(<?([^\s<>)]+)>?\)/g)) {
    const [, label, target] = match;
    // Prefer a verifiable pinned repository copy. All other URLs remain links in the Records Library.
    if (/[:?#\\]/.test(target) || target.startsWith('/')) continue;
    const type = /\.(png|jpe?g|webp|gif|pdf)$/i.exec(target)?.[1]?.toLowerCase();
    if (!type) continue;
    let href: string | undefined;
    try {
      href = resolveLink(target, sourceDocument, archive);
    } catch {
      continue; // Malformed percent-encoding does not prevent rendering the source link.
    }
    if (!href?.startsWith(prefix) || assets.has(href)) continue;
    assets.set(href, { href, label, kind: type === 'pdf' ? 'pdf' : 'image' });
  }
  return [...assets.values()];
}
