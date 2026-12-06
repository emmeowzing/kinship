import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react';
import { BookOpen, Check, ChevronDown, FileJson, GitBranch, Library, List, Search, SlidersHorizontal, TreePine, Users, X } from 'lucide-react';
import type { WebArchive } from './archive.generated';
import { archiveDirectory, branchColors, branchNames, indexArchive, lifeLabel, searchPeople, selectView } from './model';
import type { Scope } from './model';
import { Details } from './Details';
import { Markdown } from './Markdown';

const TreeMap = lazy(() => import('./TreeMap').then(module => ({ default: module.TreeMap })));

function readRoute() {
  const params = new URLSearchParams(window.location.hash.slice(1));
  return { person: params.get('person') ?? 'tree-proband', doc: params.get('doc') ?? '', anchor: params.get('anchor') ?? '' };
}

/** Fetch one allowlisted document on demand; changing documents cancels the old request. */
function DocumentReader({ path, archive, anchor }: { path: string; archive: WebArchive; anchor: string }) {
  const [text, setText] = useState<string>();
  const [error, setError] = useState('');
  const record = archive.documents.find(item => item.path === path);
  useEffect(() => {
    if (!record) return;
    const controller = new AbortController();
    void fetch(new URL(record.url, document.baseURI), { signal: controller.signal }).then(async response => {
      if (!response.ok) throw new Error('Document unavailable');
      const content = await response.text();
      if (!controller.signal.aborted) setText(content);
    }).catch(error => { if (error.name !== 'AbortError') setError('This record could not be loaded. Try again or open its source below.'); });
    return () => controller.abort();
  }, [record]);
  useEffect(() => {
    if (text && anchor) document.getElementById(anchor)?.scrollIntoView({ block: 'start' });
  }, [text, anchor]);
  if (!record) return <div className="document-empty"><BookOpen size={40} /><h2>Choose a record</h2><p>Browse research, family pages, studies and the original source register.</p></div>;
  const source = `https://github.com/${archive.repository}/blob/${archive.revision}/${path}`;
  return <article className="document-reader">
    <div className="document-meta"><span>ARCHIVE RECORD</span><a href={source} target="_blank" rel="noreferrer">View source</a></div>
    {error ? <p role="alert">{error}</p> : text === undefined ? <p role="status">Opening the record...</p> : <Markdown text={text} from={path} archive={archive} />}
  </article>;
}

/** Compose independent search, graph navigation and source-document reading views. */
export function App({ archive }: { archive: WebArchive }) {
  const [route, setRoute] = useState(readRoute);
  const [query, setQuery] = useState('');
  const [documentQuery, setDocumentQuery] = useState('');
  const [scope, setScope] = useState<Scope>('nearby');
  const [branch, setBranch] = useState('');
  const [depth, setDepth] = useState(1);
  const [labels, setLabels] = useState(true);
  const [detailsOpen, setDetailsOpen] = useState(() => window.matchMedia('(min-width: 1001px)').matches || window.location.hash.includes('person='));
  const [directoryOpen, setDirectoryOpen] = useState(false);
  const [focus, setFocus] = useState(0);
  const [copied, setCopied] = useState(false);
  const index = useMemo(() => indexArchive(archive), [archive]);
  const selected = index.people.get(route.person) ?? index.people.get('tree-proband') ?? archive.people[0];
  const selectedId = selected.person.id;
  const view = useMemo(() => selectView(archive, index, selectedId, scope, branch, depth), [archive, index, selectedId, scope, branch, depth]);
  const results = useMemo(() => searchPeople(archive.people, query), [archive.people, query]);
  const isLibrary = Boolean(route.doc);
  const documents = archive.documents.filter(doc => `${doc.title} ${doc.path}`.toLowerCase().includes(documentQuery.toLowerCase()));
  const branches = [...new Set(archive.people.map(row => row.person.branch))];

  useEffect(() => {
    const changed = () => setRoute(readRoute());
    const shortcut = (event: KeyboardEvent) => {
      if (event.key === '/' && !(event.target instanceof HTMLInputElement) && !(event.target instanceof HTMLTextAreaElement)) {
        event.preventDefault(); setDirectoryOpen(true);
        requestAnimationFrame(() => document.querySelector<HTMLInputElement>('.search-box input')?.focus());
      }
    };
    window.addEventListener('hashchange', changed);
    window.addEventListener('keydown', shortcut);
    return () => { window.removeEventListener('hashchange', changed); window.removeEventListener('keydown', shortcut); };
  }, []);

  const selectPerson = useCallback((id: string) => {
    window.location.hash = new URLSearchParams({ person: id }).toString();
    setDetailsOpen(true); setDirectoryOpen(false); setBranch('');
  }, []);
  const locatePerson = (id: string) => { selectPerson(id); setFocus(value => value + 1); };
  const share = async () => {
    const url = new URL(window.location.href);
    url.hash = new URLSearchParams({ person: selectedId }).toString();
    try { await navigator.clipboard.writeText(url.href); setCopied(true); window.setTimeout(() => setCopied(false), 1800); }
    catch { window.location.hash = url.hash; }
  };

  return <div className="app-shell">
    <a className="skip-link" href="#main-content">Skip to family explorer</a>
    <header className="app-header">
      <a className="brand" href="#person=tree-proband" aria-label="Kinship home"><span className="brand-mark"><TreePine size={24} strokeWidth={1.5} /></span><span>Kinship<small>THE FAMILY ARCHIVE</small></span></a>
      <nav aria-label="Main navigation"><button className={!isLibrary ? 'active' : ''} onClick={() => selectPerson(selectedId)}><GitBranch size={17} />Family tree</button>
        <button className={isLibrary ? 'active' : ''} onClick={() => { window.location.hash = new URLSearchParams({ doc: `${archiveDirectory}/research/README.md`, person: selectedId }).toString(); }}><Library size={17} />Records library</button></nav>
      <div className="archive-label"><span className="archive-status" />A growing, sourced history</div>
    </header>
    <div className={`workspace ${detailsOpen && !isLibrary ? 'with-details' : ''} ${directoryOpen ? 'directory-open' : ''}`}>
      <aside className="directory" aria-label={isLibrary ? 'Document directory' : 'People directory'}>
        <div className="directory-heading"><span className="eyebrow">{isLibrary ? 'THE COLLECTION' : 'FIND YOUR FAMILY'}</span><button className="mobile-close" onClick={() => setDirectoryOpen(false)} aria-label="Close directory"><X size={18} /></button>
          <h2>{isLibrary ? 'Records & research' : 'People'}</h2><p>{isLibrary ? `${archive.documents.length} linked documents` : `${archive.people.length} lives, one shared story`}</p></div>
        <label className="search-box"><Search size={18} /><input type="search" value={isLibrary ? documentQuery : query}
          onChange={event => isLibrary ? setDocumentQuery(event.target.value) : setQuery(event.target.value)}
          placeholder={isLibrary ? 'Find a record...' : 'Name, place or family...'} aria-label={isLibrary ? 'Search documents' : 'Search all people'} /><kbd>/</kbd></label>
        <div className="directory-count" aria-live="polite">{isLibrary ? documents.length : results.length} {isLibrary ? 'records' : 'people'}<span>{query && !isLibrary ? 'MATCHING SEARCH' : 'A-Z'}</span></div>
        <div className="directory-list">
          {isLibrary ? documents.map(doc => <button key={doc.path} className={`document-row ${route.doc === doc.path ? 'selected' : ''}`} onClick={() => {
            window.location.hash = new URLSearchParams({ doc: doc.path, person: selectedId }).toString(); setDirectoryOpen(false);
          }}><FileJson size={17} /><span>{doc.title}<small>{doc.path.startsWith('studies/') ? 'Study' : doc.path.includes('/sources/') ? 'Source document' : doc.path.includes('/trees/') ? 'Family record' : 'Research & guides'}</small></span></button>)
            : results.map(row => <button key={row.person.id} className={`person-row ${selectedId === row.person.id ? 'selected' : ''}`} onClick={() => locatePerson(row.person.id)} aria-label={`View ${row.person.name}`}>
              <span className="person-monogram" style={{ borderColor: branchColors[row.person.branch] ?? '#986623' }}>{row.person.name.split(' ').filter(Boolean).slice(0, 2).map(part => part[0]).join('')}</span>
              <span>{row.person.name}<small>{lifeLabel(row)}</small></span>{selectedId === row.person.id && <span className="selected-bar" />}</button>)}
          {!(isLibrary ? documents.length : results.length) && <p className="empty-search">No matches. Try a surname, another spelling or a historical place.</p>}
        </div>
        <footer className="directory-footer"><BookOpen size={16} /><span>Every connection has a story.<br /><strong>Explore the evidence behind it.</strong></span></footer>
      </aside>
      <main id="main-content" className={isLibrary ? 'library-main' : 'explorer-main'}>
        <div className="view-heading"><div><span className="eyebrow">{isLibrary ? 'FOLLOW THE EVIDENCE' : 'CONNECTED ACROSS GENERATIONS'}</span><h1>{isLibrary ? 'The records library' : 'The family tree'}</h1></div>
          <button className="directory-toggle" onClick={() => setDirectoryOpen(true)}><List size={18} />{isLibrary ? 'Records' : 'People'}</button>
          {!isLibrary && <button className="quiet-button share-button" onClick={() => void share()}>{copied ? <Check size={16} /> : <GitBranch size={16} />}{copied ? 'Link copied' : 'Share this person'}</button>}</div>
        {isLibrary ? <DocumentReader key={route.doc} path={route.doc} archive={archive} anchor={route.anchor} /> : <>
          <div className="map-toolbar">
            <div className="scope-control" role="group" aria-label="Tree view">{([['nearby', 'Close family'], ['ancestors', 'Ancestors'], ['all', 'Whole tree']] as const).map(([id, label]) =>
              <button key={id} aria-pressed={scope === id} onClick={() => { setScope(id); setFocus(0); }}>{label}</button>)}</div>
            <label className="branch-select"><SlidersHorizontal size={15} /><select aria-label="Family branch" value={branch} onChange={event => setBranch(event.target.value)}><option value="">All branches</option>{branches.map(id => <option key={id} value={id}>{branchNames[id] ?? id}</option>)}</select><ChevronDown size={14} /></label>
            {scope === 'nearby' && <label className="depth-select">Reach<select aria-label="Relationship steps" value={depth} onChange={event => setDepth(Number(event.target.value))}><option value={1}>1 step</option><option value={2}>2 steps</option><option value={3}>3 steps</option></select></label>}
          </div>
          <div className="selection-strip"><span><Users size={15} /><strong>{selected.person.name}</strong>{scope === 'nearby' ? ' and nearby connections' : scope === 'ancestors' ? ' and recorded ancestry' : ' in the complete archive'}</span><button onClick={() => setDetailsOpen(value => !value)}>{detailsOpen ? 'Hide details' : 'Show details'}</button></div>
          <Suspense fallback={<div className="map-frame map-loading" role="status">Opening the family map...</div>}><TreeMap view={view} selected={selectedId} onSelect={selectPerson} focus={focus} labels={labels} viewKey={`${scope}:${branch}:${depth}:${scope === 'all' ? '' : selectedId}`} /></Suspense>
          <div className="map-legend"><span><i style={{ background: '#227D6A' }} />Misso & Paolini</span><span><i style={{ background: '#4668A2' }} />Doyle & Barry</span><span><i className="uncertain-line" />Provisional / family reported</span><label><input type="checkbox" checked={labels} onChange={event => setLabels(event.target.checked)} /> Names</label></div>
          <div className="map-footnote">Names appear where space permits; zoom in or hover to read more. Layout is for navigation; source details explain each relationship.</div>
        </>}
      </main>
      {detailsOpen && !isLibrary && <Details key={selectedId} row={selected} archive={archive} index={index} onSelect={locatePerson} onClose={() => setDetailsOpen(false)} />}
    </div>
    <footer className="app-footer"><span>Kinship · Names, connections, evidence</span><div><a href="data/archive.json" download>Download tree data</a><a href="THIRD_PARTY_NOTICES.txt" target="_blank" rel="noreferrer">Licenses</a><a href={`https://github.com/${archive.repository}/tree/${archive.revision}`} target="_blank" rel="noreferrer">Source {archive.revision.slice(0, 7)}{archive.dirty ? ' · local preview' : ''}</a>
      <a className="github-link" href={`https://github.com/${archive.repository}`} target="_blank" rel="noopener noreferrer" aria-label="View project on GitHub" title="View project on GitHub"><img src="github-mark.svg" width="22" height="22" alt="" /></a>
    </div></footer>
  </div>;
}
