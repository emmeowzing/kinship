import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react';
import { BookOpen, CalendarDays, Check, ChevronDown, FileJson, GitBranch, Library, List, Search, SlidersHorizontal, TreePine, Users, X } from 'lucide-react';
import type { WebArchive } from './archive.generated';
import { archiveDirectory, branchColors, branchNames, indexArchive, lifeLabel, searchPeople, selectView } from './model';
import { Details } from './Details';
import { Markdown } from './Markdown';
import { Timeline } from './Timeline';
import { historyGroups, selectHistory } from './history';
import { readRoute, routeHref } from './routes';
import type { Route } from './routes';

const TreeMap = lazy(() => import('./TreeMap').then(module => ({ default: module.TreeMap })));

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
  const [defaultDetails] = useState(() => window.matchMedia('(min-width: 1001px)').matches);
  const [route, setRoute] = useState(() => readRoute(window.location.hash, defaultDetails));
  const { scope, branch, depth, labels, query, details: detailsOpen } = route;
  const [directoryOpen, setDirectoryOpen] = useState(false);
  const [focus, setFocus] = useState(0);
  const [copied, setCopied] = useState(false);
  const index = useMemo(() => indexArchive(archive), [archive]);
  const selected = index.people.get(route.person) ?? index.people.get('tree-proband') ?? archive.people[0];
  const selectedId = selected.person.id;
  const view = useMemo(() => selectView(archive, index, selectedId, scope, branch, depth), [archive, index, selectedId, scope, branch, depth]);
  const results = useMemo(() => searchPeople(archive.people, query), [archive.people, query]);
  const isLibrary = route.view === 'library';
  const isTimeline = route.view === 'timeline';
  const isTree = route.view === 'tree';
  const documents = archive.documents.filter(doc => `${doc.title} ${doc.path}`.toLowerCase().includes(query.toLowerCase()));
  const history = useMemo(() => selectHistory(archive.history, index.people, query, branch), [archive.history, index, query, branch]);
  const groups = useMemo(() => historyGroups(history), [history]);
  const branches = [...new Set(archive.people.map(row => row.person.branch))];
  const link = (changes: Partial<Route>) => routeHref(route, changes);

  // URL state owns navigation; typing replaces the current entry instead of flooding browser history.
  const navigate = useCallback((changes: Partial<Route>, replace = false) => {
    const next = { ...readRoute(window.location.hash, defaultDetails), ...changes };
    const href = routeHref(next);
    if (replace) { window.history.replaceState(null, '', href); setRoute(next); }
    else window.location.hash = href;
  }, [defaultDetails]);

  useEffect(() => {
    const changed = () => setRoute(readRoute(window.location.hash, defaultDetails));
    const shortcut = (event: KeyboardEvent) => {
      if (event.key === '/' && !(event.target instanceof HTMLInputElement) && !(event.target instanceof HTMLTextAreaElement)) {
        event.preventDefault(); setDirectoryOpen(true);
        requestAnimationFrame(() => document.querySelector<HTMLInputElement>('.search-box input')?.focus());
      }
    };
    window.addEventListener('hashchange', changed);
    window.addEventListener('popstate', changed);
    window.addEventListener('keydown', shortcut);
    return () => { window.removeEventListener('hashchange', changed); window.removeEventListener('popstate', changed); window.removeEventListener('keydown', shortcut); };
  }, [defaultDetails]);

  const selectPerson = useCallback((id: string) => {
    navigate({ view: 'tree', person: id, tab: 'overview', details: true, branch: '', query: '' });
    setDirectoryOpen(false);
  }, [navigate]);
  const share = async () => {
    const url = new URL(window.location.href);
    url.hash = routeHref(route);
    try { await navigator.clipboard.writeText(url.href); setCopied(true); window.setTimeout(() => setCopied(false), 1800); }
    catch { window.location.hash = url.hash; }
  };

  return <div className="app-shell">
    <a className="skip-link" href="#main-content" onClick={event => { event.preventDefault(); document.getElementById('main-content')?.focus(); }}>Skip to main content</a>
    <header className="app-header">
      <a className="brand" href="#person=tree-proband" aria-label="Kinship home"><span className="brand-mark"><TreePine size={24} strokeWidth={1.5} /></span><span>Kinship<small>THE FAMILY ARCHIVE</small></span></a>
      <nav aria-label="Main navigation"><a className={isTree ? 'active' : ''} aria-current={isTree ? 'page' : undefined} href={link({ view: 'tree', query: '' })}><GitBranch size={17} />Family tree</a>
        <a className={isLibrary ? 'active' : ''} aria-current={isLibrary ? 'page' : undefined} href={link({ view: 'library', doc: `${archiveDirectory}/research/README.md`, anchor: '', query: '' })}><Library size={17} />Records library</a>
        <a className={isTimeline ? 'active' : ''} aria-current={isTimeline ? 'page' : undefined} href={link({ view: 'timeline', query: '', branch: '', event: '', year: '' })}><CalendarDays size={17} />Timeline</a></nav>
      <div className="archive-label"><span className="archive-status" />A growing, sourced history</div>
    </header>
    <div className={`workspace ${detailsOpen && isTree ? 'with-details' : ''} ${directoryOpen ? 'directory-open' : ''}`}>
      <aside className="directory" aria-label={isLibrary ? 'Document directory' : isTimeline ? 'Timeline directory' : 'People directory'}>
        <div className="directory-heading"><span className="eyebrow">{isLibrary ? 'THE COLLECTION' : isTimeline ? 'THROUGH THE YEARS' : 'FIND YOUR FAMILY'}</span><button className="mobile-close" onClick={() => setDirectoryOpen(false)} aria-label="Close directory"><X size={18} /></button>
          <h2>{isLibrary ? 'Records & research' : isTimeline ? 'One family history' : 'People'}</h2><p>{isLibrary ? `${archive.documents.length} linked documents` : isTimeline ? `${archive.history.length} source observations` : `${archive.people.length} lives, one shared story`}</p></div>
        <label className="search-box"><Search size={18} /><input type="search" value={query}
          onChange={event => navigate({ query: event.target.value, event: '', year: '' }, true)}
          placeholder={isLibrary ? 'Find a record...' : isTimeline ? 'Name, date or source...' : 'Name, place or family...'} aria-label={isLibrary ? 'Search documents' : isTimeline ? 'Search timeline' : 'Search all people'} /><kbd>/</kbd></label>
        <div className="directory-count" aria-live="polite">{isLibrary ? documents.length : isTimeline ? history.length : results.length} {isLibrary ? 'records' : isTimeline ? 'observations' : 'people'}<span>{query ? 'MATCHING SEARCH' : isTimeline ? 'NEWEST FIRST' : 'A-Z'}</span></div>
        <div className="directory-list">
          {isLibrary ? documents.map(doc => <a key={doc.path} className={`document-row ${route.doc === doc.path ? 'selected' : ''}`} href={link({ doc: doc.path, anchor: '' })} onClick={() => setDirectoryOpen(false)}><FileJson size={17} /><span>{doc.title}<small>{doc.path.startsWith('studies/') ? 'Study' : doc.path.includes('/sources/') ? 'Source document' : doc.path.includes('/trees/') ? 'Family record' : 'Research & guides'}</small></span></a>)
            : isTimeline ? groups.map(group => <a key={group.key} className={`document-row ${route.year === group.key ? 'selected' : ''}`} href={link({ year: group.key, event: '' })} onClick={() => setDirectoryOpen(false)}><CalendarDays size={17} /><span>{group.key === 'undated' ? 'Undated records' : group.key}<small>{group.events.length} observations</small></span></a>)
            : results.map(row => <a key={row.person.id} className={`person-row ${selectedId === row.person.id ? 'selected' : ''}`} href={link({ view: 'tree', person: row.person.id, tab: 'overview', details: true, query: '', branch: '' })} onClick={() => { setDirectoryOpen(false); setFocus(value => value + 1); }} aria-label={`View ${row.person.name}`}>
              <span className="person-monogram" style={{ borderColor: branchColors[row.person.branch] ?? '#986623' }}>{row.person.name.split(' ').filter(Boolean).slice(0, 2).map(part => part[0]).join('')}</span>
              <span>{row.person.name}<small>{lifeLabel(row)}</small></span>{selectedId === row.person.id && <span className="selected-bar" />}</a>)}
          {!(isLibrary ? documents.length : isTimeline ? history.length : results.length) && <p className="empty-search">No matches. Try another name or search term.</p>}
        </div>
        <footer className="directory-footer"><BookOpen size={16} /><span>Every connection has a story.<br /><strong>Explore the evidence behind it.</strong></span></footer>
      </aside>
      <main id="main-content" tabIndex={-1} className={isLibrary ? 'library-main' : isTimeline ? 'history-main' : 'explorer-main'}>
        <div className="view-heading"><div><span className="eyebrow">{isLibrary ? 'FOLLOW THE EVIDENCE' : isTimeline ? 'CONNECTED THROUGH TIME' : 'CONNECTED ACROSS GENERATIONS'}</span><h1>{isLibrary ? 'The records library' : isTimeline ? 'The family timeline' : 'The family tree'}</h1></div>
          <button className="directory-toggle" onClick={() => setDirectoryOpen(true)}><List size={18} />{isLibrary ? 'Records' : isTimeline ? 'Years' : 'People'}</button>
          <button className="quiet-button share-button" onClick={() => void share()}>{copied ? <Check size={16} /> : <GitBranch size={16} />}{copied ? 'Link copied' : 'Copy view link'}</button></div>
        {isLibrary ? <DocumentReader key={route.doc} path={route.doc} archive={archive} anchor={route.anchor} /> : isTimeline ? <>
          <div className="history-toolbar"><label className="branch-select"><SlidersHorizontal size={15} /><select aria-label="Timeline family branch" value={branch} onChange={event => navigate({ branch: event.target.value, event: '', year: '' })}><option value="">All branches</option>{branches.map(id => <option key={id} value={id}>{branchNames[id] ?? id}</option>)}</select><ChevronDown size={14} /></label></div>
          <Timeline archive={archive} index={index} groups={groups} route={route} />
        </> : <>
          <div className="map-toolbar">
            <div className="scope-control" role="group" aria-label="Tree view">{([['nearby', 'Close family'], ['ancestors', 'Ancestors'], ['all', 'Whole tree']] as const).map(([id, label]) =>
              <a key={id} aria-current={scope === id ? 'true' : undefined} href={link({ scope: id })} onClick={() => setFocus(0)}>{label}</a>)}</div>
            <label className="branch-select"><SlidersHorizontal size={15} /><select aria-label="Family branch" value={branch} onChange={event => navigate({ branch: event.target.value })}><option value="">All branches</option>{branches.map(id => <option key={id} value={id}>{branchNames[id] ?? id}</option>)}</select><ChevronDown size={14} /></label>
            {scope === 'nearby' && <label className="depth-select">Reach<select aria-label="Relationship steps" value={depth} onChange={event => navigate({ depth: Number(event.target.value) })}><option value={1}>1 step</option><option value={2}>2 steps</option><option value={3}>3 steps</option></select></label>}
          </div>
          <div className="selection-strip"><span><Users size={15} /><strong>{selected.person.name}</strong>{scope === 'nearby' ? ' and nearby connections' : scope === 'ancestors' ? ' and recorded ancestry' : ' in the complete archive'}</span><a href={link({ details: !detailsOpen })}>{detailsOpen ? 'Hide details' : 'Show details'}</a></div>
          <Suspense fallback={<div className="map-frame map-loading" role="status">Opening the family map...</div>}><TreeMap view={view} selected={selectedId} onSelect={selectPerson} focus={focus} labels={labels} viewKey={`${scope}:${branch}:${depth}:${scope === 'all' ? '' : selectedId}`} /></Suspense>
          <div className="map-legend"><span><i style={{ background: '#227D6A' }} />Misso & Paolini</span><span><i style={{ background: '#4668A2' }} />Doyle & Barry</span><span><i className="uncertain-line" />Provisional / family reported</span><label><input type="checkbox" checked={labels} onChange={event => navigate({ labels: event.target.checked })} /> Names</label></div>
          <div className="map-footnote">Names appear where space permits; zoom in or hover to read more. Layout is for navigation; source details explain each relationship.</div>
        </>}
      </main>
      {detailsOpen && isTree && <Details key={selectedId} row={selected} archive={archive} index={index} route={route} />}
    </div>
    <footer className="app-footer"><span>Kinship · Names, connections, evidence</span><div><a href="data/archive.json" download>Download tree data</a><a href="THIRD_PARTY_NOTICES.txt" target="_blank" rel="noreferrer">Licenses</a><a href={`https://github.com/${archive.repository}/tree/${archive.revision}`} target="_blank" rel="noreferrer">Source {archive.revision.slice(0, 7)}{archive.dirty ? ' · local preview' : ''}</a>
      <a className="github-link" href={`https://github.com/${archive.repository}`} target="_blank" rel="noopener noreferrer" aria-label="View project on GitHub" title="View project on GitHub"><img src="github-mark.svg" width="22" height="22" alt="" /></a>
    </div></footer>
  </div>;
}
