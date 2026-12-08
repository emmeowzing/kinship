import "./lavenvale-footer.css";
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { BookOpen, CalendarDays, Check, ChevronDown, FileJson, GitBranch, Library, List, PanelLeft, PanelRight, Search, Share2, SlidersHorizontal, TreePine, Users, X } from 'lucide-react';
import type { WebArchive } from './archive.generated';
import { archiveDirectory, branchNames, indexArchive, lifeLabel, searchPeople, selectView } from './model';
import { Details } from './Details';
import { Markdown } from './Markdown';
import { Timeline } from './Timeline';
import { historyGroups, selectHistory } from './history';
import { DEFAULT_TREE_HREF, readRoute, routeHref } from './routes';
import { filterLifeDates, lifespanSortLabel, sortDirectory, sortNames } from './directory';
import type { LifeFilter, PeopleSort } from './directory';
import { cousinLabel, cousinOptions, cousinsOf, matchesCousin, traceAncestry } from './kinship';
import { branchColor } from './theme';
import { unplacedResearchLeads } from './treeGeometry';
import './directory-features.css';
import './timeline-trays.css';
import { TimelineTrayHandle } from './TimelineTray';
import type { CSSProperties } from 'react';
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
  const { scope, branch, labels, query, details: detailsOpen, sort, lifeFilter, cousins, reported } = route;
  const [filtersExpanded, setFiltersExpanded] = useState(() => Boolean(lifeFilter || cousins || reported));
  const [directoryOpen, setDirectoryOpen] = useState(false);
  const [directoryCollapsed, setDirectoryCollapsed] = useState(false);
  const [compact, setCompact] = useState(() => window.matchMedia('(max-width: 700px)').matches);
  const [timelineIndexOpen, setTimelineIndexOpen] = useState(!compact);
  const [timelineDetailsOpen, setTimelineDetailsOpen] = useState(() => window.innerWidth > 1000);
  const [trayWidths, setTrayWidths] = useState({ left: 260, right: 270 });
  const [viewport, setViewport] = useState(window.innerWidth);
  const trayMin = 165, trayMax = Math.max(trayMin, Math.min(460, Math.floor(viewport * (compact ? .82 : .32))));
  const leftWidth = Math.min(trayWidths.left, trayMax), rightWidth = Math.min(trayWidths.right, trayMax);
  const timelineIndexToggle = useRef<HTMLButtonElement>(null), timelineDetailsToggle = useRef<HTMLButtonElement>(null);
  const directoryToggle = useRef<HTMLButtonElement>(null);
  const searchInput = useRef<HTMLInputElement>(null);
  const detailToggle = useRef<HTMLAnchorElement>(null);
  const directoryVisible = route.view === 'timeline' ? timelineIndexOpen : compact ? directoryOpen : !directoryCollapsed;
  const openDirectory = useCallback(() => {
    if (route.view === 'timeline') {
      setTimelineIndexOpen(true);
      if (compact) setTimelineDetailsOpen(false);
    } else {
      setDirectoryCollapsed(false);
      setDirectoryOpen(true);
    }
    requestAnimationFrame(() => searchInput.current?.focus());
  }, [compact, route.view]);
  const closeDirectory = () => {
    if (route.view === 'timeline') {
      setTimelineIndexOpen(false);
      timelineIndexToggle.current?.focus();
      return;
    }
    if (compact) setDirectoryOpen(false); else setDirectoryCollapsed(true);
    directoryToggle.current?.focus();
  };
  const [focus, setFocus] = useState(0);
  const [copied, setCopied] = useState(false);
  const index = useMemo(() => indexArchive(archive), [archive]);
  const unplaced = useMemo(() => new Set(unplacedResearchLeads(archive.people, archive.edges).map(row => row.person.id)), [archive]);
  const selected = index.people.get(route.person) ?? index.people.get('tree-proband') ?? archive.people[0];
  const selectedId = selected.person.id;
  const selectedUnplaced = unplaced.has(selectedId);
  const view = useMemo(() => selectView(archive, index, selectedId, scope, branch, reported), [archive, index, selectedId, scope, branch, reported]);
  const proband = index.people.get('tree-proband') ?? archive.people[0];
  const ancestryHighlight = useMemo(() => scope === 'all' && (route.highlighted || selectedId !== proband.person.id)
    ? traceAncestry(archive, selectedId, reported) : undefined, [archive, scope, route.highlighted, selectedId, proband.person.id, reported]);
  const ancestryRoots = useMemo(() => [...archive.people].sort((a, b) =>
    a.person.name.localeCompare(b.person.name) || a.person.id.localeCompare(b.person.id)), [archive.people]);
  const family = useMemo(() => cousinsOf(archive, proband.person.id, reported), [archive, proband.person.id, reported]);
  const familyOptions = useMemo(() => cousinOptions(family), [family]);
  const hasNumberedCousins = familyOptions.some(([key]) => key !== 'recorded');
  const results = useMemo(() => sortDirectory(searchPeople(archive.people, query)
    .filter(row => filterLifeDates(row, lifeFilter) && matchesCousin(family.get(row.person.id), cousins)), sort),
  [archive.people, query, lifeFilter, family, cousins, sort]);
  const isLibrary = route.view === 'library';
  const isTimeline = route.view === 'timeline';
  const isTree = route.view === 'tree';
  const documents = archive.documents.filter(doc => `${doc.title} ${doc.path}`.toLowerCase().includes(query.toLowerCase()));
  const history = useMemo(() => selectHistory(archive.history, index.people, query, branch), [archive.history, index, query, branch]);
  const groups = useMemo(() => historyGroups(history), [history]);
  const timelineSelection = route.event ? history.find(event => event.id === route.event
    || event.references?.some(reference => reference.id === route.event)) : undefined;
  const timelineYear = route.year ? groups.find(group => group.key === route.year) : undefined;
  const closeTimelineDetails = () => { setTimelineDetailsOpen(false); timelineDetailsToggle.current?.focus(); };
  const toggleTimelineDetails = () => {
    if (timelineDetailsOpen) closeTimelineDetails();
    else { setTimelineDetailsOpen(true); if (compact) setTimelineIndexOpen(false); }
  };
  const resize = (side: 'left' | 'right', width: number) =>
    setTrayWidths(previous => ({ ...previous, [side]: width }));
  const branches = [...new Set(archive.people.map(row => row.person.branch))];
  const link = (changes: Partial<Route>) => routeHref(route, changes.person && changes.view === 'tree' && scope === 'all'
    ? { highlighted: true, ...changes } : changes);

  // URL state owns navigation; typing replaces the current entry instead of flooding browser history.
  const navigate = useCallback((changes: Partial<Route>, replace = false) => {
    const next = { ...readRoute(window.location.hash, defaultDetails), ...changes };
    const href = routeHref(next);
    if (replace) { window.history.replaceState(null, '', href); setRoute(next); }
    else window.location.hash = href;
  }, [defaultDetails]);

  useEffect(() => {
    const changed = () => setRoute(readRoute(window.location.hash, defaultDetails));
    const media = window.matchMedia('(max-width: 700px)');
    const updateCompact = () => setCompact(media.matches);
    const updateViewport = () => setViewport(window.innerWidth);
    window.addEventListener('resize', updateViewport);
    media.addEventListener('change', updateCompact);
    if (!window.location.hash) window.history.replaceState(null, '', DEFAULT_TREE_HREF);
    const shortcut = (event: KeyboardEvent) => {
      if (event.key === '/' && !(event.target instanceof HTMLElement
        && (event.target.matches('input, textarea, select') || event.target.isContentEditable))) {
        event.preventDefault(); openDirectory();
      }
    };
    window.addEventListener('hashchange', changed);
    window.addEventListener('popstate', changed);
    window.addEventListener('keydown', shortcut);
    return () => { window.removeEventListener('hashchange', changed); window.removeEventListener('popstate', changed); window.removeEventListener('keydown', shortcut); media.removeEventListener('change', updateCompact); window.removeEventListener('resize', updateViewport); };
  }, [defaultDetails, openDirectory]);

  const selectPerson = useCallback((id: string) => {
    navigate({ view: 'tree', person: id, tab: 'overview', details: true, branch: '', query: '', highlighted: scope === 'all' });
    setDirectoryOpen(false);
  }, [navigate, scope]);
  const clearMapSelection = useCallback(() => {
    if (!detailsOpen && !ancestryHighlight) return;
    setFocus(0);
    navigate({ ...(scope === 'all' ? { person: proband.person.id } : {}), highlighted: false, details: false, tab: 'overview' });
  }, [detailsOpen, ancestryHighlight, navigate, proband.person.id, scope]);
  const share = async () => {
    const url = new URL(window.location.href);
    url.hash = routeHref(route);
    try { await navigator.clipboard.writeText(url.href); setCopied(true); window.setTimeout(() => setCopied(false), 1800); }
    catch { window.location.hash = url.hash; }
  };

  return <div className="app-shell">
    <a className="skip-link" href="#main-content" onClick={event => { event.preventDefault(); document.getElementById('main-content')?.focus(); }}>Skip to main content</a>
    <header className="app-header">
      <a className="brand" href={DEFAULT_TREE_HREF} aria-label="Kinship home"><span className="brand-mark"><TreePine size={24} strokeWidth={1.5} /></span><span>Kinship<small>THE FAMILY ARCHIVE</small></span></a>
      <nav aria-label="Main navigation"><a className={isTree ? 'active' : ''} aria-current={isTree ? 'page' : undefined} href={link({ view: 'tree', query: '' })}><GitBranch size={17} />Family tree</a>
        <a className={isLibrary ? 'active' : ''} aria-current={isLibrary ? 'page' : undefined} href={link({ view: 'library', doc: `${archiveDirectory}/research/README.md`, anchor: '', query: '' })}><Library size={17} />Records library</a>
        <a className={isTimeline ? 'active' : ''} aria-current={isTimeline ? 'page' : undefined} href={link({ view: 'timeline', query: '', branch: '', event: '', year: '' })}><CalendarDays size={17} />Timeline</a></nav>
      <div className="archive-label"><span className="archive-status" />A growing, sourced history</div>
    </header>
    <div className={`workspace ${detailsOpen && isTree ? 'with-details' : ''} ${!isTimeline && directoryOpen ? 'directory-open' : ''} ${!directoryVisible ? 'directory-collapsed' : ''} ${isTimeline ? 'timeline-workspace' : ''}`}
      style={isTimeline ? { '--timeline-left': timelineIndexOpen ? `${leftWidth}px` : '0px',
        '--timeline-right': timelineDetailsOpen ? `${rightWidth}px` : '0px' } as CSSProperties : undefined}>
      <aside id="directory-tray" className="directory" hidden={isTimeline && !timelineIndexOpen} onKeyDown={event => { if (event.key === 'Escape' && (isTimeline || compact)) closeDirectory(); }} aria-label={isLibrary ? 'Document directory' : isTimeline ? 'Timeline directory' : 'People directory'}>
        <div className="directory-heading"><span className="eyebrow">{isLibrary ? 'THE COLLECTION' : isTimeline ? 'THROUGH THE YEARS' : 'FIND YOUR FAMILY'}</span>{isTimeline
            ? <button className="timeline-tray-button timeline-dismiss" onClick={closeDirectory} aria-label="Dismiss timeline index" title="Dismiss timeline index"><X size={18} /></button>
            : <button className="mobile-close" onClick={closeDirectory} aria-label="Close directory"><X size={18} /></button>}
          <h2>{isLibrary ? 'Records & research' : isTimeline ? 'One family history' : 'People'}</h2><p>{isLibrary ? `${archive.documents.length} linked documents` : isTimeline ? `${archive.history.length} source observations` : `${archive.people.length} lives, one shared story`}</p></div>
        <label className="search-box"><Search size={18} /><input ref={searchInput} type="search" value={query}
          onChange={event => navigate({ query: event.target.value, event: '', year: '' }, true)}
          placeholder={isLibrary ? 'Find a record...' : isTimeline ? 'Name, date or source...' : 'Name, place or family...'} aria-label={isLibrary ? 'Search documents' : isTimeline ? 'Search timeline' : 'Search all people'} /><kbd>/</kbd></label>
        {isTree && <div className="people-controls">
          <label>Order people<select aria-label="Order people" value={sort}
            onChange={event => navigate({ sort: event.target.value as PeopleSort }, true)}>
            {Object.entries(sortNames).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select></label>
          <details open={filtersExpanded} onToggle={event => setFiltersExpanded(event.currentTarget.open)}>
            <summary>Filter people{(lifeFilter || cousins) ? ` (${Number(!!lifeFilter) + Number(!!cousins)} active)` : ''}</summary>
            <label>Life dates<select value={lifeFilter} onChange={event => navigate({ lifeFilter: event.target.value as LifeFilter }, true)}>
              <option value="">All records</option><option value="birth">Birth year recorded</option>
              <option value="complete">Both lifespan endpoints recorded</option><option value="unknown">Birth not established</option>
            </select></label>
            <label>Cousins of {proband.person.name}<select value={cousins} onChange={event => navigate({ cousins: event.target.value }, true)}>
              <option value="">All relationships</option><option value="any">Any cousin</option>
              {familyOptions.map(([value, label]) => <option value={value} key={value}>{label}</option>)}
              {cousins && cousins !== 'any' && !familyOptions.some(([key]) => key === cousins)
                && <option value={cousins}>No matches for this cousin filter</option>}
            </select></label>
            <label className="include-reported"><input type="checkbox" checked={reported}
              onChange={event => navigate({ reported: event.target.checked, cousins: '' }, true)} /> Include family-reported parent links</label>
            {!hasNumberedCousins && <p className="directory-hint">{reported
              ? 'The archive still does not contain a complete parent path for calculating these cousin degrees.'
              : 'No sourced parent paths establish exact cousin degrees here. You can include family-reported links above; results remain provisional.'}</p>}
          </details>
        </div>}
        <div className="directory-count" aria-live="polite">{isLibrary ? documents.length : isTimeline ? history.length : results.length} {isLibrary ? 'records' : isTimeline ? 'observations' : 'people'}<span>{query ? 'MATCHING SEARCH' : isTimeline ? 'NEWEST FIRST' : isTree ? sortNames[sort] : 'A-Z'}</span></div>
        <div className="directory-list">
          {isLibrary ? documents.map(doc => <a key={doc.path} className={`document-row ${route.doc === doc.path ? 'selected' : ''}`} href={link({ doc: doc.path, anchor: '' })} onClick={() => setDirectoryOpen(false)}><FileJson size={17} /><span>{doc.title}<small>{doc.path.startsWith('studies/') ? 'Study' : doc.path.includes('/sources/') ? 'Source document' : doc.path.includes('/trees/') ? 'Family record' : 'Research & guides'}</small></span></a>)
            : isTimeline ? groups.map(group => <a key={group.key} className={`document-row ${route.year === group.key ? 'selected' : ''}`} href={link({ year: group.key, event: '' })} onClick={() => { if (compact) closeDirectory(); }}><CalendarDays size={17} /><span>{group.key === 'undated' ? 'Undated records' : group.key}<small>{group.events.length} observations</small></span></a>)
            : results.map(row => <a key={row.person.id} className={`person-row ${selectedId === row.person.id ? 'selected' : ''}`} href={link({ view: 'tree', person: row.person.id, tab: 'overview', details: true, query: '', branch: '' })} onClick={() => { setDirectoryOpen(false); setFocus(value => value + 1); }} aria-label={`View ${row.person.name}`}>
              <span className="person-monogram" style={{ borderColor: branchColor(row.person.branch) }}>{row.person.name.split(' ').filter(Boolean).slice(0, 2).map(part => part[0]).join('')}</span>
              <span>{row.person.name}<small>{lifeLabel(row)}</small>
              {(sort === 'longest' || sort === 'shortest') && <small>{lifespanSortLabel(row)}</small>}
              {cousins && family.has(row.person.id) && <small>{cousinLabel(family.get(row.person.id)!)}</small>}</span>{selectedId === row.person.id && <span className="selected-bar" />}</a>)}
          {!(isLibrary ? documents.length : isTimeline ? history.length : results.length) && <p className="empty-search">No matches. Try another name or search term.</p>}
        </div>
        <footer className="directory-footer"><BookOpen size={16} /><span>Every connection has a story.<br /><strong>Explore the evidence behind it.</strong></span></footer>
        {isTimeline && timelineIndexOpen && <TimelineTrayHandle side="left" controls="directory-tray" label="Resize timeline index"
          width={leftWidth} min={trayMin} max={trayMax} onWidth={width => resize('left', width)} />}
      </aside>
      <main id="main-content" tabIndex={-1} className={isLibrary ? 'library-main' : isTimeline ? 'history-main' : 'explorer-main'}>
        <div className="view-heading"><div><span className="eyebrow">{isLibrary ? 'FOLLOW THE EVIDENCE' : isTimeline ? 'CONNECTED THROUGH TIME' : 'CONNECTED ACROSS GENERATIONS'}</span><h1>{isLibrary ? 'The records library' : isTimeline ? 'The family timeline' : 'The family tree'}</h1></div>
          {!isTimeline && <button ref={directoryToggle} className="directory-toggle directory-dynamic-toggle" aria-controls="directory-tray" aria-expanded={directoryVisible} onClick={directoryVisible ? closeDirectory : openDirectory}><List size={18} />{isLibrary ? 'Records' : 'People'}</button>}
          <button className="quiet-button share-button" aria-label="Share" title={copied ? 'Link copied' : 'Share'}
            onClick={() => void share()}>{copied ? <Check size={17} /> : <Share2 size={17} />}</button>
          <span className="share-status-sr" role="status" aria-atomic="true">{copied ? 'Link copied' : ''}</span></div>
        {isLibrary ? <DocumentReader key={route.doc} path={route.doc} archive={archive} anchor={route.anchor} /> : isTimeline ? <>
          <div className="timeline-tools">
            <button ref={timelineIndexToggle} className="timeline-tray-button" aria-controls="directory-tray" aria-expanded={timelineIndexOpen}
              aria-label={timelineIndexOpen ? 'Collapse timeline index' : 'Open timeline index'} title="Timeline index"
              onClick={timelineIndexOpen ? closeDirectory : openDirectory}><PanelLeft size={18} /></button>
            <button ref={timelineDetailsToggle} className="timeline-tray-button" aria-controls="timeline-details-tray" aria-expanded={timelineDetailsOpen}
              aria-label={timelineDetailsOpen ? 'Collapse timeline details' : 'Open timeline details'} title="Timeline details"
              onClick={toggleTimelineDetails}><PanelRight size={18} /></button>
          </div>
          <Timeline archive={archive} index={index} groups={groups} route={route} />
        </> : <>
          <div className="map-toolbar">
            <div className="scope-control" role="group" aria-label="Tree view">{([['nearby', 'Close family'], ['ancestors', 'Ancestors'], ['all', 'Whole tree']] as const).map(([id, label]) =>
              <a key={id} aria-current={scope === id ? 'true' : undefined} href={link({ scope: id, depth: 1 })} onClick={() => setFocus(0)}>{label}</a>)}</div>
            {scope === 'ancestors' && <label className="branch-select"><Users size={15} aria-hidden="true" /><select aria-label="Ancestor root" value={selectedId}
              onChange={event => { setFocus(0); navigate({ person: event.target.value, branch: '', query: '', tab: 'overview' }); }}>
              {ancestryRoots.map(row => <option key={row.person.id} value={row.person.id}>{row.person.name}</option>)}
            </select><ChevronDown size={14} aria-hidden="true" /></label>}
            <label className="branch-select"><SlidersHorizontal size={15} /><select aria-label="Family branch" value={branch} onChange={event => navigate({ branch: event.target.value })}><option value="">All branches</option>{branches.map(id => <option key={id} value={id}>{branchNames[id] ?? id}</option>)}</select><ChevronDown size={14} /></label>
          </div>
          <div className="selection-strip"><span><Users size={15} /><strong>{selected.person.name}</strong>{selectedUnplaced ? ' · Unplaced research lead. No family relationship has been established.' : scope === 'nearby' ? ' and immediate family' : scope === 'ancestors' ? ' and recorded ancestry' : ' in the complete archive'}</span><a ref={detailToggle} id="detail-tray-toggle" aria-expanded={detailsOpen} aria-controls={detailsOpen ? "person-details-tray" : undefined} href={link({ details: !detailsOpen })}>{detailsOpen ? 'Hide details' : 'Show details'}</a></div>
          <Suspense fallback={<div className="map-frame map-loading" role="status">Opening the family map...</div>}><TreeMap view={view} unplaced={unplaced} selected={selectedId} onSelect={selectPerson} onClear={clearMapSelection} highlight={selectedUnplaced ? undefined : ancestryHighlight} active={detailsOpen || Boolean(ancestryHighlight)} focus={focus} labels={labels} viewKey={`${scope}:${branch}:${scope === 'all' ? '' : selectedId}`} /></Suspense>
          {scope === 'ancestors' && !branch && view.people.length === 1 && <p className="directory-hint">
            No direct parent path is available for this person{reported ? '.' : ' from cited records. Use the directory’s family-reported filter to include provisional parent links.'}
          </p>}
          <div className="map-legend"><span><i style={{ background: branchColor('maternal-misso-paolini') }} />Misso & Paolini</span><span><i style={{ background: branchColor('paternal-doyle') }} />Doyle & Barry</span><span><i className="uncertain-line" />Provisional / family reported</span><label><input type="checkbox" checked={labels} onChange={event => navigate({ labels: event.target.checked })} /> Names</label></div>
          <div className="map-footnote">Names appear where space permits; zoom in or hover to read more. Layout is for navigation; source details explain each relationship.</div>
        </>}
      </main>
      {isTimeline && <aside id="timeline-details-tray" className="timeline-details" hidden={!timelineDetailsOpen}
        aria-label="Timeline details" onKeyDown={event => { if (event.key === 'Escape') closeTimelineDetails(); }}>
        <button className="timeline-tray-button timeline-dismiss" aria-label="Dismiss timeline details" title="Dismiss timeline details" onClick={closeTimelineDetails}><X size={18} /></button>
        <div className="timeline-details-content">
          <span className="eyebrow">TIMELINE VIEW</span><h2>Details & filters</h2>
          <label className="branch-select"><SlidersHorizontal size={15} /><select aria-label="Timeline family branch" value={branch}
            onChange={event => navigate({ branch: event.target.value, event: '', year: '' })}><option value="">All branches</option>
            {branches.map(id => <option key={id} value={id}>{branchNames[id] ?? id}</option>)}</select><ChevronDown size={14} /></label>
          {timelineSelection ? <p><strong>{index.people.get(timelineSelection.person_id)?.person.name}</strong><br />{timelineSelection.record.date}</p>
            : timelineYear ? <p><strong>{timelineYear.key === 'undated' ? 'Undated records' : timelineYear.key}</strong><br />{timelineYear.events.length} observations</p>
              : <p>{history.length} observations across {groups.length} date groups. Choose a date or observation to follow its sources.</p>}
        </div>
        {timelineDetailsOpen && <TimelineTrayHandle side="right" controls="timeline-details-tray" label="Resize timeline details"
          width={rightWidth} min={trayMin} max={trayMax} onWidth={width => resize('right', width)} />}
      </aside>}
      {detailsOpen && isTree && <Details key={selectedId} row={selected} archive={archive} index={index} route={route} onClose={() => requestAnimationFrame(() => detailToggle.current?.focus())} />}
    </div>
    <footer className="lavenvale-footer"><div className="lavenvale-footer__inner">
      <div><a className="lavenvale-footer__brand" href="https://lavenvale.com/" aria-label="Lavenvale home"><img src={import.meta.env.BASE_URL+"lavenvale-organization-mark.png"} alt="" width="44" height="44" loading="lazy" decoding="async" />Lavenvale</a><p className="lavenvale-footer__tagline">Independent research and analysis</p></div>
      <div className="lavenvale-footer__properties" role="navigation" aria-label="Lavenvale sites"><strong>Explore Lavenvale</strong><div role="list"><span role="listitem"><a href="https://government.lavenvale.com/">Government</a></span><span role="listitem"><a href="https://enterprise.lavenvale.com/">Enterprise</a></span><span role="listitem"><a href="https://kinship.lavenvale.com/" aria-current="page">Kinship</a></span></div></div>
      <div className="lavenvale-footer__meta"><span>Kinship · Names, connections, evidence</span><a href="data/archive.json" download>Download tree data</a><a href="THIRD_PARTY_NOTICES.txt" target="_blank" rel="noreferrer">Licenses</a><a href={`https://github.com/${archive.repository}/tree/${archive.revision}`} target="_blank" rel="noreferrer">Source {archive.revision.slice(0, 7)}{archive.dirty ? ' · local preview' : ''}</a>
      <a className="github-link" href={`https://github.com/${archive.repository}`} target="_blank" rel="noopener noreferrer" aria-label="View project on GitHub" title="View project on GitHub"><img src="github-mark.svg" width="22" height="22" alt="" /></a>
    </div>
    </div></footer>
  </div>;
}
