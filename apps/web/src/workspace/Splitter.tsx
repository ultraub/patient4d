import { useRef, type KeyboardEvent, type PointerEvent } from 'react';
import { Box } from '@mui/material';

export interface SplitterProps {
  /** Grid placement of the handle (it sits in its own narrow grid column). */
  gridColumn: string;
  /** Current width of the panel this handle resizes, in px. */
  value: number;
  min: number;
  max: number;
  /** +1 when dragging right widens the panel (panel on the left), -1 when it narrows it (panel on the right). */
  direction: 1 | -1;
  onChange: (width: number) => void;
  /** Double-click restores the default width. */
  onReset: () => void;
  label: string;
}

const KEY_STEP = 24;

/** A vertical drag handle between two workspace columns. Mouse, touch and keyboard (arrow keys). */
export function Splitter({ gridColumn, value, min, max, direction, onChange, onReset, label }: SplitterProps) {
  const drag = useRef<{ x: number; width: number } | null>(null);
  const clamp = (width: number) => Math.round(Math.min(max, Math.max(min, width)));

  const down = (event: PointerEvent<HTMLDivElement>) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { x: event.clientX, width: value };
  };
  const move = (event: PointerEvent<HTMLDivElement>) => {
    if (!drag.current) return;
    onChange(clamp(drag.current.width + direction * (event.clientX - drag.current.x)));
  };
  const up = (event: PointerEvent<HTMLDivElement>) => {
    drag.current = null;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
  };
  const key = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      onChange(clamp(value + (event.key === 'ArrowRight' ? 1 : -1) * direction * KEY_STEP));
    }
  };

  return (
    <Box
      component="div"
      role="separator"
      aria-orientation="vertical"
      aria-label={label}
      aria-valuenow={value}
      aria-valuemin={min}
      aria-valuemax={max}
      tabIndex={0}
      title={`${label}. Drag to resize, double-click to reset.`}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
      onDoubleClick={onReset}
      onKeyDown={key}
      sx={{
        gridColumn,
        gridRow: '1 / -1',
        cursor: 'col-resize',
        touchAction: 'none',
        display: 'flex',
        justifyContent: 'center',
        outline: 'none',
        '&::after': { content: '""', width: 2, height: '100%', borderRadius: 1, bgcolor: 'transparent', transition: 'background-color 120ms' },
        '&:hover::after, &:focus-visible::after, &:active::after': { bgcolor: 'primary.main' },
      }}
    />
  );
}
