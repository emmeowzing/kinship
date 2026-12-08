import { useEffect, useRef } from 'react';
import type { Ref } from 'react';

type Props = {
  side: 'left' | 'right'; controls: string; width: number; min: number; max: number;
  onWidth: (width: number) => void; label: string; open: boolean; handleRef: Ref<HTMLDivElement>;
  onOpen: () => void; onToggle: () => void;
};

/** The divider itself opens a collapsed tray and resizes or closes the open tray. */
export function WorkspaceTrayHandle({ side, controls, width, min, max, onWidth, label, open, handleRef, onOpen, onToggle }: Props) {
  const drag = useRef<{ id: number; x: number; width: number; moved: boolean } | null>(null);
  const suppressClick = useRef(false);
  const revealTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const direction = side === 'left' ? 1 : -1;
  const resize = (value: number) => onWidth(Math.round(Math.max(min, Math.min(max, value))));
  const cancelReveal = () => clearTimeout(revealTimer.current);
  useEffect(() => () => clearTimeout(revealTimer.current), []);
  return <div ref={handleRef} className={`workspace-tray-handle ${side}`} role={open ? 'separator' : 'button'}
    tabIndex={0} aria-label={open ? `Resize ${label}` : `Open ${label}`}
    aria-controls={controls} aria-expanded={open ? undefined : false} aria-orientation={open ? 'vertical' : undefined}
    aria-valuemin={open ? min : undefined} aria-valuemax={open ? max : undefined}
    aria-valuenow={open ? width : undefined} aria-valuetext={open ? `${width} pixels` : undefined}
    title={open ? `Drag to resize or click to collapse ${label}` : `Open ${label}`}
    onKeyDown={event => {
      if (event.key === 'Enter' || event.key === ' ' || (event.key === 'Escape' && open)) {
        event.preventDefault();
        cancelReveal();
        onToggle();
        return;
      }
      if (!open) return;
      const offset = event.key === 'ArrowRight' ? 16 : event.key === 'ArrowLeft' ? -16 : 0;
      if (!offset && event.key !== 'Home' && event.key !== 'End') return;
      event.preventDefault();
      resize(event.key === 'Home' ? min : event.key === 'End' ? max : width + direction * offset);
    }}
    onPointerEnter={event => {
      // Touch browsers can emit a compatibility mouse event while a divider moves.
      const touchLayout = navigator.maxTouchPoints > 0 && window.matchMedia('(max-width: 700px)').matches;
      if (!open && !touchLayout && event.pointerType === 'mouse' && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
        revealTimer.current = setTimeout(onOpen, 250);
      }
    }}
    onPointerLeave={cancelReveal}
    onPointerDown={event => {
      if (!event.isPrimary || event.button !== 0) return;
      cancelReveal();
      suppressClick.current = false;
      if (!open) return;
      drag.current = { id: event.pointerId, x: event.clientX, width, moved: false };
      event.currentTarget.setPointerCapture(event.pointerId);
    }}
    onPointerMove={event => {
      const start = drag.current;
      if (start?.id !== event.pointerId || !open) return;
      const delta = event.clientX - start.x;
      start.moved ||= Math.abs(delta) > 4;
      if (start.moved) resize(start.width + direction * delta);
    }}
    onPointerUp={event => {
      if (drag.current?.id === event.pointerId) suppressClick.current = drag.current.moved;
    }}
    onClick={() => {
      if (!suppressClick.current) onToggle();
      suppressClick.current = false;
    }}
    onLostPointerCapture={() => { drag.current = null; }}
  />;
}
