import { useRef } from 'react';

type Props = {
  side: 'left' | 'right'; controls: string; width: number; min: number; max: number;
  onWidth: (width: number) => void; label: string;
};

/** Resize from a pointer or adjust the dividing line in keyboard-sized steps. */
export function TimelineTrayHandle({ side, controls, width, min, max, onWidth, label }: Props) {
  const drag = useRef<{ id: number; x: number; width: number } | null>(null);
  const direction = side === 'left' ? 1 : -1;
  const resize = (value: number) => onWidth(Math.round(Math.max(min, Math.min(max, value))));
  return <div className={`timeline-tray-handle ${side}`} role="separator" tabIndex={0} aria-label={label}
    aria-controls={controls} aria-orientation="vertical" aria-valuemin={min} aria-valuemax={max}
    aria-valuenow={width} aria-valuetext={`${width} pixels`}
    onKeyDown={event => {
      const offset = event.key === 'ArrowRight' ? 16 : event.key === 'ArrowLeft' ? -16 : 0;
      if (!offset && event.key !== 'Home' && event.key !== 'End') return;
      event.preventDefault();
      resize(event.key === 'Home' ? min : event.key === 'End' ? max : width + direction * offset);
    }}
    onPointerDown={event => {
      if (!event.isPrimary || event.button !== 0) return;
      drag.current = { id: event.pointerId, x: event.clientX, width };
      event.currentTarget.setPointerCapture(event.pointerId);
    }}
    onPointerMove={event => {
      const start = drag.current;
      if (start?.id === event.pointerId) resize(start.width + direction * (event.clientX - start.x));
    }}
    onLostPointerCapture={() => { drag.current = null; }}
  />;
}
