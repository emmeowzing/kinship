import { useState } from 'react';
import { X } from 'lucide-react';
import type { WebEdge } from './archive.generated';
import { sourceHref } from './sourceReferences';
import './tree-relationships.css';
import { isProvisional, relationshipLabel, relationshipStyle, relationshipStyles } from './treeRelationships';

export type RelationshipEntry = { edge: WebEdge; from: string; to: string };

export function RelationshipLegend() {
  return <>{Object.entries(relationshipStyles).map(([kind, style]) =>
    <span key={kind}><i className="relationship-swatch" style={{ borderColor: style.color }} />{style.label}</span>)}</>;
}

export function TreeRelationshipCard({ entries, selectedId, pinned, browsing, left, top, onChoose, onHold, onLeave, onClose }:
  { entries: RelationshipEntry[]; selectedId?: string; pinned: boolean; browsing: boolean; left: number; top: number;
    onChoose: (id: string) => void; onHold: () => void; onLeave: () => void; onClose: () => void }) {
  const [expanded, setExpanded] = useState(false);
  const first = entries.find(entry => entry.edge.id === selectedId);
  const edge = first?.edge;
  const color = edge && relationshipStyles[relationshipStyle(edge)].color;
  const options = browsing ? [...entries].sort((a, b) => a.from.localeCompare(b.from) || a.to.localeCompare(b.to)) : entries;
  return <section className="tree-relationship-card" style={{ left: `max(8px, min(${left}px, 100% - 288px))`,
      top: `max(8px, min(${top}px, 100% - 230px))` }} aria-label="Relationship details"
    onPointerEnter={onHold} onPointerLeave={onLeave} onFocus={onHold}
    onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) onLeave(); }}
    onKeyDown={event => { if (event.key === 'Escape') { event.stopPropagation(); onClose(); } }}>
    <button type="button" className="close-relationship-card" onClick={onClose} aria-label="Close relationship details"><X size={16} /></button>
    {(browsing || entries.length > 1) && <label className="relationship-picker">
      {browsing ? 'Choose a relationship' : 'Links at this location'}
      <select value={edge?.id ?? ''} onChange={event => { onChoose(event.target.value); setExpanded(false); }}>
        {!edge && <option value="">Select…</option>}
        {options.map(({ edge: link, from, to }) => <option key={link.id} value={link.id}>
          {from} · {to}: {relationshipLabel(link)} ({link.status.replaceAll('-', ' ')})
        </option>)}
      </select>
    </label>}
    {edge && first && <><div className="relationship-eyebrow" style={{ color }}>
      <i className={isProvisional(edge) ? 'relationship-swatch provisional' : 'relationship-swatch'} style={{ borderColor: color }} />
      {relationshipLabel(edge)}
    </div>
    <strong>{first.from} <span aria-hidden="true">·</span> {first.to}</strong>
    <p><span className={`evidence-tag ${isProvisional(edge) ? 'uncertain' : ''}`}>{edge.status.replaceAll('-', ' ')}</span></p>
    <button type="button" className="relationship-more" aria-expanded={expanded}
      onClick={() => { onChoose(edge.id); setExpanded(!expanded); }}>{expanded ? 'Show less' : 'Read more'}</button>
    {expanded && <div className="relationship-evidence">
      {edge.label && <p>{edge.label}{edge.date ? ` · ${edge.date}` : ''}</p>}
      {edge.basis && <p>{edge.basis}</p>}
      {!!edge.sources.length && <div className="source-chips">{edge.sources.map(id =>
        <a key={id} href={sourceHref(id)} aria-label={`View source ${id}`}>{id}</a>)}</div>}
      {!edge.sources.length && edge.kind !== 'membership' && <p>No source citation is attached.</p>}
    </div>}</>}
    {!pinned && <small>Click the line to keep this open</small>}
  </section>;
}
