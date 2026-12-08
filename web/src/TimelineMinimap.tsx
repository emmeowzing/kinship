import { useEffect, useRef, useState } from 'react';
import type { KeyboardEvent, PointerEvent, RefObject } from 'react';
import './timeline-minimap.css';

type Band = { key: string; top: number; height: number; count: number };
type Geometry = { contentHeight: number; visibleHeight: number; trackHeight: number; bands: Band[] };
const initial: Geometry = { contentHeight: 0, visibleHeight: 0, trackHeight: 0, bands: [] };
const clamp = (value: number, high: number) => Math.max(0, Math.min(value, high));

/** Mirror the actual, filtered reader layout without copying document text or event data. */
export function TimelineMinimap({ workspace }: { workspace: RefObject<HTMLDivElement | null> }) {
  const reader = useRef<HTMLDivElement | null>(null);
  const track = useRef<HTMLDivElement>(null);
  const drag = useRef<{ pointer: number; offset: number } | null>(null);
  const [geometry, setGeometry] = useState(initial);
  const [scrollTop, setScrollTop] = useState(0);
  useEffect(() => {
    const main = workspace.current?.querySelector<HTMLDivElement>('.history-reader');
    const rail = track.current;
    if (!main || !rail) return;
    reader.current = main;
    let measureFrame = 0;
    let scrollFrame = 0;
    let sections: HTMLElement[] = [];
    function readScroll() {
      if (scrollFrame) return;
      scrollFrame = requestAnimationFrame(() => {
        scrollFrame = 0;
        setScrollTop(main!.scrollTop);
      });
    }
    function measure() {
      measureFrame = 0;
      if (!main || !rail) return;
      const readerTop = main.getBoundingClientRect().top + main.clientTop;
      const bands = sections.map(section => {
        const bounds = section.getBoundingClientRect();
        return {
          key: section.getAttribute('aria-labelledby')?.replace(/^year-/, '') ?? '',
          top: bounds.top - readerTop + main.scrollTop,
          height: bounds.height,
          count: section.querySelector('.history-events')?.childElementCount ?? 0,
        };
      });
      setGeometry({ contentHeight: main.scrollHeight, visibleHeight: main.clientHeight,
        trackHeight: rail.clientHeight, bands });
      setScrollTop(main.scrollTop);
    }
    function schedule() {
      if (!measureFrame) measureFrame = requestAnimationFrame(measure);
    }
    const resizing = new ResizeObserver(schedule);
    resizing.observe(main);
    resizing.observe(rail);
    function watchSections() {
      for (const section of sections) resizing.unobserve(section);
      sections = [...main!.querySelectorAll<HTMLElement>('.history-year')];
      for (const section of sections) resizing.observe(section);
      schedule();
    }
    const changes = new MutationObserver(watchSections);
    changes.observe(main, { childList: true, subtree: true });
    main.addEventListener('scroll', readScroll, { passive: true });
    watchSections();
    return () => {
      main.removeEventListener('scroll', readScroll);
      reader.current = null;
      changes.disconnect();
      resizing.disconnect();
      cancelAnimationFrame(measureFrame);
      cancelAnimationFrame(scrollFrame);
    };
  }, [workspace]);

  const { contentHeight, visibleHeight, trackHeight, bands } = geometry;
  const maxScroll = Math.max(0, contentHeight - visibleHeight);
  const thumbHeight = Math.min(trackHeight, Math.max(18, trackHeight * visibleHeight / Math.max(contentHeight, 1)));
  const travel = Math.max(0, trackHeight - thumbHeight);
  const thumbTop = maxScroll > 0 ? travel * clamp(scrollTop, maxScroll) / maxScroll : 0;
  const enabled = maxScroll > 0 && travel > 0 && bands.length > 0;
  const percentage = maxScroll > 0 ? Math.round(100 * clamp(scrollTop, maxScroll) / maxScroll) : 0;
  const nearby = bands.find(band => band.top + band.height > scrollTop)?.key;
  const positionText = nearby === 'undated' ? `${percentage}% · undated records`
    : nearby ? `${percentage}% · around ${nearby}` : `${percentage}%`;

  function goTo(position: number) {
    const main = reader.current;
    if (main) main.scrollTop = clamp(position, maxScroll);
  }
  function placeThumb(offset: number) {
    if (travel > 0) goTo(maxScroll * clamp(offset, travel) / travel);
  }
  function start(event: PointerEvent<HTMLDivElement>) {
    if (!enabled || !event.isPrimary || event.button !== 0) return;
    const y = event.clientY - event.currentTarget.getBoundingClientRect().top;
    const inside = y >= thumbTop && y <= thumbTop + thumbHeight;
    const offset = inside ? y - thumbTop : thumbHeight / 2;
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { pointer: event.pointerId, offset };
    if (!inside) placeThumb(y - offset);
    event.preventDefault();
    event.currentTarget.focus({ preventScroll: true });
  }
  function move(event: PointerEvent<HTMLDivElement>) {
    if (!drag.current || drag.current.pointer !== event.pointerId) return;
    placeThumb(event.clientY - event.currentTarget.getBoundingClientRect().top - drag.current.offset);
  }
  function end(event: PointerEvent<HTMLDivElement>) {
    if (drag.current?.pointer === event.pointerId) drag.current = null;
  }
  function keyboard(event: KeyboardEvent<HTMLDivElement>) {
    if (!enabled) return;
    const current = reader.current?.scrollTop ?? 0;
    const small = Math.max(40, visibleHeight * .18);
    const destinations: Partial<Record<string, number>> = {
      ArrowDown: current + small, ArrowRight: current + small, ArrowUp: current - small, ArrowLeft: current - small,
      PageDown: current + visibleHeight, PageUp: current - visibleHeight, Home: 0, End: maxScroll,
    };
    const destination = destinations[event.key];
    if (destination === undefined) return;
    event.preventDefault();
    goTo(destination);
  }

  return <section className="timeline-minimap" aria-label="Timeline minimap">
    <h3>Minimap</h3>
    <div className="timeline-minimap-track" ref={track} role="slider" tabIndex={enabled ? 0 : -1}
      aria-label="Timeline scroll position" aria-orientation="vertical"
      aria-valuemin={0} aria-valuemax={100} aria-valuenow={percentage} aria-valuetext={positionText}
      aria-disabled={!enabled} onPointerDown={start} onPointerMove={move} onPointerUp={end}
      onPointerCancel={end} onLostPointerCapture={end} onKeyDown={keyboard}>
      <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none">
        {bands.map(({ key, top, height, count }) => <rect key={key} x="6" y={100 * top / Math.max(contentHeight, 1)}
          width={Math.min(83, 16 + Math.sqrt(count) * 12)} height={Math.max(.32, 94 * height / Math.max(contentHeight, 1))} />)}
      </svg>
      {bands.length > 0 && <span className="timeline-minimap-window" aria-hidden="true"
        style={{ top: thumbTop, height: thumbHeight }} />}
    </div>
    <p className="timeline-minimap-note">{bands.length ? positionText : 'No observations to map.'}</p>
  </section>;
}
