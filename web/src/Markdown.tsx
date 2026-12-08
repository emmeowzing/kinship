import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeSlug from 'rehype-slug';
import type { WebArchive } from './archive.generated';
import { resolveLink, sourceDocument } from './model';
import { sourceHref, sourceParts, sourceReferences } from './sourceReferences';

/** Link citations inside plain profile text without interpreting that text as Markdown. */
export function SourceText({ text, archive }: { text: string; archive: WebArchive }) {
  const ids = new Set(archive.sources.map(source => source.id));
  return sourceParts(text, ids).map((part, index) => part.id
    ? <a key={index} className="source-chip" aria-label={`View source ${part.id}`} href={sourceHref(part.id)}>{part.text}</a> : part.text);
}

/** Render source Markdown without raw HTML, scripts or automatic external image requests. */
export function Markdown({ text, from, archive }: { text: string; from: string; archive: WebArchive }) {
  const ids = new Set(archive.sources.map(source => source.id));
  return <ReactMarkdown skipHtml remarkPlugins={[remarkGfm]}
    rehypePlugins={[rehypeSlug, [sourceReferences, { ids, register: from === sourceDocument }]]}
    urlTransform={(url) => resolveLink(url, from, archive) ?? ''}
    components={{
      a: ({ href, children, className, 'aria-label': label }) => href ? <a className={className} aria-label={label} href={href} target={href.startsWith('#') ? undefined : '_blank'} rel="noopener noreferrer">{children}</a> : <span>{children}</span>,
      img: ({ src, alt }) => typeof src === 'string' && src ? <a href={src} target="_blank" rel="noopener noreferrer">{alt || 'Open source image'}</a> : <span>{alt}</span>,
    }}>{text}</ReactMarkdown>;
}
