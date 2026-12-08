import type { Element, ElementContent, Root } from 'hast';
import { sourceDocument } from './model.ts';

export type SourcePart = { text: string; id?: string };

/** Split registered citation tokens, preserving unknown IDs and surrounding prose verbatim. */
export function sourceParts(text: string, ids: ReadonlySet<string>): SourcePart[] {
  const parts: SourcePart[] = [];
  let cursor = 0;
  for (const match of text.matchAll(/(?<![\p{L}\p{N}_])[SL]\d+(?![\p{L}\p{N}_])/gu)) {
    if (!ids.has(match[0])) continue;
    if (match.index > cursor) parts.push({ text: text.slice(cursor, match.index) });
    parts.push({ text: match[0], id: match[0] });
    cursor = match.index + match[0].length;
  }
  if (cursor < text.length) parts.push({ text: text.slice(cursor) });
  return parts;
}

/** Address one source-register row through the site's shareable document route. */
export function sourceHref(id: string): string {
  return `#${new URLSearchParams({ doc: sourceDocument, anchor: `source-${id}` })}`;
}

/** Link prose citations and anchor source rows without modifying links or code examples. */
export function sourceReferences({ ids, register }: { ids: ReadonlySet<string>; register: boolean }) {
  return (tree: Root): void => {
    const visit = (parent: Element): void => {
      // Existing links own their destinations; code remains literal, even when it resembles a citation.
      if (['a', 'code', 'pre'].includes(parent.tagName)) return;
      if (register && parent.tagName === 'tr') {
        const first = parent.children.find(child => child.type === 'element' && child.tagName === 'td');
        const label = first?.type === 'element' && first.children.length === 1 ? first.children[0] : undefined;
        if (label?.type === 'text' && ids.has(label.value.trim())) parent.properties.id = `source-${label.value.trim()}`;
      }

      parent.children = parent.children.flatMap((child): ElementContent[] => {
        if (child.type === 'element') visit(child);
        if (child.type !== 'text') return [child];
        return sourceParts(child.value, ids).map(part => part.id ? {
          type: 'element', tagName: 'a', properties: { href: `/${sourceDocument}#source-${part.id}`, className: ['source-chip'], ariaLabel: `View source ${part.id}` },
          children: [{ type: 'text', value: part.text }],
        } : { type: 'text', value: part.text });
      });
    };
    for (const child of tree.children) if (child.type === 'element') visit(child);
  };
}
