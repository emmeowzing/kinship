import { useEffect, useMemo, useRef, useState } from 'react';
import type { Data, Layout, PlotlyHTMLElement, PlotMouseEvent } from 'plotly.js';
import Plotly from 'plotly.js-basic-dist-min';
import { Crosshair, Expand, Minus, Plus } from 'lucide-react';
import { lifeLabel, plotText } from './model';
import { branchColor, plotColors } from './theme';
import type { selectView } from './model';
import { labelLines, readableLabels } from './labels';
import { treeGeometry } from './treeGeometry';

type View = ReturnType<typeof selectView>;
type Highlight = { people: ReadonlySet<string>; edges: ReadonlySet<string> };
type Props = { view: View; unplaced: ReadonlySet<string>; selected: string; onSelect: (id: string) => void; onClear: () => void;
  highlight?: Highlight; active: boolean; focus: number; viewKey: string; labels: boolean };
type PlotAxis = { _offset: number; d2p: (value: number) => number };
type Chart = PlotlyHTMLElement & { removeAllListeners: (name: string) => void };
type TouchChart = HTMLDivElement & { _fullLayout?: { xaxis: PlotAxis; yaxis: PlotAxis };
  data?: { customdata?: unknown; x?: unknown; y?: unknown }[] };
const config = { responsive: true, scrollZoom: true, displayModeBar: false, displaylogo: false, doubleClick: 'reset' as const };

/** Own Plotly's imperative lifecycle and retain camera state across detail-only selections. */
export function TreeMap({ view, unplaced, selected, onSelect, onClear, highlight, active, focus, viewKey, labels }: Props) {
  const element = useRef<HTMLDivElement>(null);
  const queue = useRef<Promise<unknown>>(Promise.resolve());
  const clear = useRef(onClear), select = useRef(onSelect);
  const touchHandledAt = useRef(-Infinity);
  const pendingPointer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  useEffect(() => { clear.current = onClear; select.current = onSelect; }, [onClear, onSelect]);
  const [failure, setFailure] = useState('');
  const people = useMemo(() => view.people.filter(row => !unplaced.has(row.person.id)), [view, unplaced]);
  const unplacedSelection = unplaced.has(selected);
  const { paths, points } = useMemo(() => treeGeometry(people, view.households, view.edges), [people, view]);
  const data = useMemo((): Data[] => {
    const traces: Data[] = [];
    const styles = [
      { name: 'Recorded links', color: plotColors.recorded, dash: 'solid' as const, test: (kind: string, status: string) => kind !== 'membership' && !['unresolved', 'family-reported'].includes(status) },
      { name: 'Provisional or family reported', color: plotColors.provisional, dash: 'dot' as const, test: (_kind: string, status: string) => ['unresolved', 'family-reported'].includes(status) },
      { name: 'Household membership', color: plotColors.household, dash: 'solid' as const, test: (kind: string) => kind === 'membership' },
    ];
    for (const style of styles) {
      for (const dimmed of highlight ? [true, false] : [false]) {
        const x: (number | null)[] = [], y: (number | null)[] = [];
        for (const edge of view.edges.filter(edge => style.test(edge.kind, edge.status)
          && (!highlight || dimmed === !highlight.edges.has(edge.id)))) {
          const path = paths.get(edge.id);
          if (!path) continue;
          x.push(...path.map(point => point.x), null);
          y.push(...path.map(point => point.y), null);
        }
        traces.push({ type: 'scatter', mode: 'lines', x, y, line: {
          color: dimmed ? '#cec7d1' : style.color, width: highlight && !dimmed ? 2.4 : 1.4, dash: style.dash,
        }, hoverinfo: 'skip', name: style.name });
      }
    }
    traces.push({ type: 'scatter', mode: 'markers', x: view.households.map(row => row.position.x),
      y: view.households.map(row => row.position.y), marker: { symbol: 'diamond', size: 6, color: highlight ? '#b2aab7' : plotColors.household },
      text: view.households.map(() => 'Household connector, not a person'), hoverinfo: 'text' });
    traces.push({ type: 'scatter', mode: 'text+markers', cliponaxis: false,
      x: people.map(row => row.position.x), y: people.map(row => row.position.y),
      customdata: people.map(row => row.person.id),
      // Initial names let Plotly reserve label space before collision filtering.
      text: people.map(row => labels ? labelLines(row.person.name).map(plotText).join('<br>') : ''),
      textposition: 'bottom center', textfont: { size: 14, color: people.map(row => highlight && !highlight.people.has(row.person.id) ? '#716a74' : plotColors.ink), family: 'system-ui, sans-serif' },
      hovertext: people.map(row => `${plotText(row.person.name)}<br>${plotText(lifeLabel(row))}<br>${plotText(row.person.status.replaceAll('-', ' '))}`),
      hoverinfo: 'text',
      marker: {
        size: people.map(row => active && row.person.id === selected ? 24 : 14),
        color: people.map(row => highlight && !highlight.people.has(row.person.id) ? '#b2aab7' : branchColor(row.person.branch)),
        symbol: people.map(row => row.person.status === 'unresolved' ? 'circle-open' : 'circle'),
        line: { color: plotColors.canvas, width: 2 },
      },
    });
    return traces;
  }, [view, people, selected, paths, labels, highlight, active]);
  const layout = useMemo((): Partial<Layout> => ({
    autosize: true, showlegend: false, dragmode: 'pan', hovermode: 'closest',
    uirevision: viewKey, margin: { l: 34, r: 34, t: 30, b: 60 },
    paper_bgcolor: plotColors.canvas, plot_bgcolor: plotColors.canvas,
    xaxis: { visible: false, zeroline: false }, yaxis: { visible: false, zeroline: false },
    hoverlabel: { bgcolor: plotColors.plum, bordercolor: plotColors.plum, font: { color: plotColors.paper, size: 14 } },
  }), [viewKey]);

  // Serialize chart updates; a stale render must not attach handlers after unmount.
  useEffect(() => {
    let cancelled = false;
    const div = element.current;
    if (!div) return;
    queue.current = queue.current.then(async () => {
      if (cancelled) return;
      const chart = await Plotly.react(div, data, layout, config) as Chart;
      if (cancelled) return;
      const context = document.createElement('canvas').getContext('2d');
      const compact = div.clientWidth < 600;
      const labelSize = compact ? 12 : 14;
      if (context) context.font = `${labelSize}px system-ui`;
      if (compact) await Plotly.restyle(chart, { 'textfont.size': labelSize } as Data, [data.length - 1]);
      if (cancelled) return;
      const updateLabels = () => {
        const x = chart.layout.xaxis?.range, y = chart.layout.yaxis?.range;
        if (!x || !y || !context) return;
        const plotWidth = div.clientWidth - 68, plotHeight = div.clientHeight - 90;
        // The controls occupy only the top-right corner, not a full-height strip.
        const chartBounds = div.getBoundingClientRect();
        const controls = div.parentElement?.querySelector('.camera-controls')?.getBoundingClientRect();
        const reserved = controls ? [{ x: controls.left - chartBounds.left - 4, y: controls.top - chartBounds.top - 4,
          width: controls.width + 8, height: controls.height + 8 }] : [];
        const visible = labels ? readableLabels(people.map(row => ({ id: row.person.id, name: row.person.name,
          x: 34 + (row.position.x - Number(x[0])) / (Number(x[1]) - Number(x[0])) * plotWidth,
          y: 30 + (Number(y[1]) - row.position.y) / (Number(y[1]) - Number(y[0])) * plotHeight,
        })), selected, div.clientWidth, div.clientHeight - 42, text => context.measureText(text).width, reserved) : [];
        const text = new Map(visible.map(label => [label.id, label.lines.map(plotText).join('<br>')]));
        void Plotly.restyle(chart, { text: [people.map(row => text.get(row.person.id) ?? '')] }, [data.length - 1]);
      };
      chart.removeAllListeners('plotly_click');
      chart.removeAllListeners('plotly_relayout');
      chart.on('plotly_click', (event: PlotMouseEvent) => {
        if (performance.now() - touchHandledAt.current < 400) return;
        const id = event.points[0]?.customdata;
        if (typeof id === 'string') {
          clearTimeout(pendingPointer.current);
          onSelect(id);
        }
      });
      chart.on('plotly_relayout', updateLabels);
      updateLabels();
    }).catch(() => setFailure('The map could not be drawn. You can still browse people and records from the sidebar.'));
    return () => { cancelled = true; };
  }, [data, layout, onSelect, people, labels, selected]);

  useEffect(() => {
    const div = element.current;
    if (!div) return;
    const observer = new ResizeObserver(() => { if (div.classList.contains('js-plotly-plot')) void Plotly.Plots.resize(div); });
    observer.observe(div);
    return () => { observer.disconnect(); void queue.current.then(() => Plotly.purge(div)); };
  }, []);

  // Plotly captures mouse release on an overlay outside this node while panning.
  // Wait for Plotly's point click, with geometric hit testing as a fallback.
  useEffect(() => {
    const div = element.current;
    if (!div) return;
    let down: { id: number; x: number; y: number; moved: boolean } | null = null;
    const withinPlot = (event: PointerEvent) => {
      const box = div.querySelector('.nsewdrag')?.getBoundingClientRect();
      return !!box && event.clientX >= box.left && event.clientX <= box.right
        && event.clientY >= box.top && event.clientY <= box.bottom;
    };
    const start = (event: PointerEvent) => {
      down = event.isPrimary && event.button === 0 && withinPlot(event)
        ? { id: event.pointerId, x: event.clientX, y: event.clientY, moved: false } : null;
    };
    const track = (event: PointerEvent) => {
      if (down?.id === event.pointerId && Math.hypot(event.clientX - down.x, event.clientY - down.y) > 6) down.moved = true;
    };
    const finish = (event: PointerEvent) => {
      if (down?.id !== event.pointerId) return;
      track(event);
      if (!down.moved && withinPlot(event)) {
        // Plotly can omit a point click after a redraw or on touch.
        const chart = div as TouchChart;
        const trace = chart.data?.find(series => Array.isArray(series.customdata));
        const axes = chart._fullLayout;
        let selectedId: string | undefined;
        if (axes && trace && 'x' in trace && 'y' in trace && Array.isArray(trace.x)
          && Array.isArray(trace.y) && Array.isArray(trace.customdata)) {
          const box = div.getBoundingClientRect();
          let nearest = event.pointerType === 'touch' ? 15 : 9;
          for (let i = 0; i < trace.customdata.length; i++) {
            const px = box.left + axes.xaxis._offset + axes.xaxis.d2p(Number(trace.x[i]));
            const py = box.top + axes.yaxis._offset + axes.yaxis.d2p(Number(trace.y[i]));
            const distance = Math.hypot(px - event.clientX, py - event.clientY);
            const id = trace.customdata[i];
            if (typeof id === 'string' && distance < nearest) { nearest = distance; selectedId = id; }
          }
        }
        const applyPointer = () => { if (selectedId) select.current(selectedId); else clear.current(); };
        if (event.pointerType === 'touch') {
          touchHandledAt.current = performance.now();
          applyPointer();
        } else {
          pendingPointer.current = setTimeout(applyPointer, 0);
        }
      }
      down = null;
    };
    const cancel = () => { down = null; };
    div.addEventListener('pointerdown', start, true);
    window.addEventListener('pointermove', track, true);
    window.addEventListener('pointerup', finish, true);
    window.addEventListener('pointercancel', cancel, true);
    return () => {
      clearTimeout(pendingPointer.current);
      div.removeEventListener('pointerdown', start, true);
      window.removeEventListener('pointermove', track, true);
      window.removeEventListener('pointerup', finish, true);
      window.removeEventListener('pointercancel', cancel, true);
    };
  }, []);

  // A search or an explicit focus request recenters without relying on URL reloads.
  useEffect(() => {
    if (!focus) return;
    const point = points.get(selected);
    const div = element.current;
    if (point && div) {
      queue.current = queue.current.then(() => Plotly.relayout(div, {
        'xaxis.range': [point.x - 680, point.x + 680], 'yaxis.range': [point.y - 360, point.y + 360],
      }));
    }
  }, [focus, selected, points]);

  const camera = (action: 'in' | 'out' | 'fit' | 'focus') => {
    const chart = element.current as PlotlyHTMLElement | null;
    if (!chart) return;
    if (action === 'fit') { void Plotly.relayout(chart, { 'xaxis.autorange': true, 'yaxis.autorange': true }); return; }
    const point = points.get(selected);
    if (action === 'focus' && point) {
      void Plotly.relayout(chart, { 'xaxis.range': [point.x - 680, point.x + 680], 'yaxis.range': [point.y - 360, point.y + 360] }); return;
    }
    const multiplier = action === 'in' ? 0.65 : 1 / 0.65;
    const next: Record<string, number[]> = {};
    for (const axis of ['xaxis', 'yaxis'] as const) {
      const range = chart.layout[axis]?.range;
      if (!range || typeof range[0] !== 'number' || typeof range[1] !== 'number') return;
      const center = (range[0] + range[1]) / 2, half = (range[1] - range[0]) * multiplier / 2;
      next[`${axis}.range`] = [center - half, center + half];
    }
    void Plotly.relayout(chart, next);
  };

  return <div className="map-frame">
    <div ref={element} className="tree-plot" data-testid="tree-map" role="img" tabIndex={0} onKeyDown={event => { if (event.key === 'Escape') onClear(); }}
      aria-label={`Family tree showing ${people.length} people. ${highlight ? 'Selected ancestral line highlighted. ' : ''}Use the people list to navigate with a keyboard.`} />
    {failure && <p role="alert" className="map-error">{failure}</p>}
    {!people.length && !unplacedSelection && <div className="map-empty">No people in this view. Choose another branch or search the full archive.</div>}
    <div className="camera-controls" aria-label="Map controls">
      <button onClick={() => camera('in')} aria-label="Zoom in" title="Zoom in"><Plus size={19} /></button>
      <button onClick={() => camera('out')} aria-label="Zoom out" title="Zoom out"><Minus size={19} /></button>
      <span />
      <button onClick={() => camera('fit')} aria-label="Fit tree" title="Fit this tree"><Expand size={18} /></button>
      <button onClick={() => camera('focus')} disabled={!points.has(selected)} aria-label="Center selected person" title="Center selected person"><Crosshair size={19} /></button>
    </div>
    <div className="map-tip">{highlight ? 'Direct ancestors in color · Select blank space to clear' : 'Drag to explore · Scroll or pinch to zoom · Select a person'}</div>
    <div className="map-count">{view.people.length} people <span>/ {paths.size} source links</span>{view.people.length !== people.length && <span> / {view.people.length - people.length} unplaced</span>}</div>
  </div>;
}
