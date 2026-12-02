import { useEffect, useLayoutEffect, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react';
import { Box, Paper } from '@mui/material';
import { centred, clampRect, moveRect, resizeRect, type Edges, type Rect, type Size, type SizeLimits } from './floatingRect';

export interface FloatingPanelProps {
  open: boolean;
  /** Remembered size; the panel opens at this size, centred. */
  size: Size;
  limits: SizeLimits;
  /** Called when a resize ends, with the new size (to remember it). */
  onSizeChange: (size: Size) => void;
  /** Size a double-click on any edge returns to. */
  defaultSize: Size;
  /** Accessible name of the panel. */
  label: string;
  /** The title bar: dragging it moves the panel (except on its buttons and inputs). */
  header: ReactNode;
  children: ReactNode;
}

const HANDLES: { edges: Edges; cursor: string; sx: Record<string, number | string> }[] = [
  { edges: { n: true }, cursor: 'ns-resize', sx: { top: -3, left: 12, right: 12, height: 8 } },
  { edges: { s: true }, cursor: 'ns-resize', sx: { bottom: -3, left: 12, right: 12, height: 8 } },
  { edges: { w: true }, cursor: 'ew-resize', sx: { left: -3, top: 12, bottom: 12, width: 8 } },
  { edges: { e: true }, cursor: 'ew-resize', sx: { right: -3, top: 12, bottom: 12, width: 8 } },
  { edges: { n: true, w: true }, cursor: 'nwse-resize', sx: { top: -3, left: -3, width: 16, height: 16 } },
  { edges: { s: true, e: true }, cursor: 'nwse-resize', sx: { bottom: -3, right: -3, width: 16, height: 16 } },
  { edges: { n: true, e: true }, cursor: 'nesw-resize', sx: { top: -3, right: -3, width: 16, height: 16 } },
  { edges: { s: true, w: true }, cursor: 'nesw-resize', sx: { bottom: -3, left: -3, width: 16, height: 16 } },
];

/** The nearest positioned ancestor: what an absolutely positioned panel is placed in (works while hidden, unlike offsetParent). */
function containerOf(el: HTMLElement | null): HTMLElement | null {
  for (let p = el?.parentElement ?? null; p; p = p.parentElement) if (getComputedStyle(p).position !== 'static') return p;
  return null;
}

const name = (edges: Edges) => ['n', 's', 'e', 'w'].filter((k) => edges[k as keyof Edges]).join('');

/**
 * A panel floating over its positioned ancestor: opens centred, moves by dragging its title bar and
 * resizes from any edge or corner, always kept wholly inside that ancestor. Stays mounted while
 * closed (hidden), so its content keeps its state.
 */
export function FloatingPanel({ open, size, limits, onSizeChange, defaultSize, label, header, children }: FloatingPanelProps) {
  const paper = useRef<HTMLDivElement>(null);
  const [rect, setRect] = useState<Rect | null>(null);
  const bounds = (): Size | null => {
    const container = containerOf(paper.current);
    return container ? { width: container.clientWidth, height: container.clientHeight } : null;
  };

  // Every time it opens: centred, at the remembered size.
  useLayoutEffect(() => {
    if (!open) return;
    const b = bounds();
    if (b) setRect(centred(size, b, limits));
    // Only on opening; later size changes come from the panel's own resizing.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  // Keep it inside the container when the container changes size (window resize, host layout).
  useEffect(() => {
    const container = containerOf(paper.current);
    if (!open || !container) return;
    const observer = new ResizeObserver(() => {
      const b = bounds();
      if (b) setRect((r) => (r ? clampRect(r, b, limits) : r));
    });
    observer.observe(container);
    return () => observer.disconnect();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  /** Follow one pointer from `event` until release, mapping its offset to a new rect. */
  const track = (event: ReactPointerEvent<HTMLElement>, next: (start: Rect, dx: number, dy: number, b: Size) => Rect, done?: (r: Rect) => void) => {
    const b = bounds();
    if (!rect || !b || event.button !== 0) return;
    event.preventDefault();
    const target = event.currentTarget;
    target.setPointerCapture(event.pointerId);
    const start = rect, x = event.clientX, y = event.clientY;
    let last = start, frame = 0;
    // While the pointer moves, write the rect straight to the element, at most once a frame. Going through
    // React state here would re-render the whole panel content on every move; state is set once, on release.
    const paint = () => {
      frame = 0;
      const el = paper.current;
      if (el) Object.assign(el.style, { left: `${last.left}px`, top: `${last.top}px`, width: `${last.width}px`, height: `${last.height}px` });
    };
    const move = (e: PointerEvent) => {
      last = next(start, e.clientX - x, e.clientY - y, b);
      if (!frame) frame = requestAnimationFrame(paint);
    };
    const up = () => {
      target.removeEventListener('pointermove', move);
      target.removeEventListener('pointerup', up);
      target.removeEventListener('pointercancel', up);
      if (frame) cancelAnimationFrame(frame);
      paint();
      setRect(last);
      done?.(last);
    };
    target.addEventListener('pointermove', move);
    target.addEventListener('pointerup', up);
    target.addEventListener('pointercancel', up);
  };

  const startDrag = (event: ReactPointerEvent<HTMLDivElement>) => {
    // The title bar's own controls (close button, menus) keep their clicks.
    if ((event.target as HTMLElement).closest('button, a, input, textarea, select, [role="button"]')) return;
    track(event, (start, dx, dy, b) => moveRect(start, dx, dy, b, limits));
  };

  const resetSize = () => {
    const b = bounds();
    if (!b) return;
    const r = centred(defaultSize, b, limits);
    setRect(r);
    onSizeChange({ width: r.width, height: r.height });
  };

  return (
    <Paper
      ref={paper}
      elevation={0}
      role="dialog"
      aria-label={label}
      // Position and size as inline style, not sx: sx would generate a new CSS class for every new value.
      style={rect ? { left: rect.left, top: rect.top, width: rect.width, height: rect.height } : undefined}
      sx={{
        display: open && rect ? 'flex' : 'none', flexDirection: 'column', position: 'absolute', zIndex: 10,
        border: 1, borderColor: 'divider', borderRadius: 2.25, boxShadow: 8,
      }}
    >
      <Box component="div" onPointerDown={startDrag} title="Drag to move" sx={{ cursor: 'move', touchAction: 'none', userSelect: 'none', flexShrink: 0 }}>
        {header}
      </Box>
      <Box component="div" sx={{ flex: 1, minHeight: 0, overflow: 'hidden', borderBottomLeftRadius: 'inherit', borderBottomRightRadius: 'inherit' }}>
        {children}
      </Box>
      {HANDLES.map(({ edges, cursor, sx }) => (
        <Box
          key={name(edges)}
          component="div"
          role="separator"
          aria-label={`Resize ${label.toLowerCase()} (${name(edges)})`}
          title="Drag to resize, double-click to reset"
          onPointerDown={(e) => track(e, (start, dx, dy, b) => resizeRect(start, edges, dx, dy, b, limits), (r) => onSizeChange({ width: r.width, height: r.height }))}
          onDoubleClick={resetSize}
          sx={{ position: 'absolute', zIndex: 1, cursor, touchAction: 'none', ...sx }}
        />
      ))}
    </Paper>
  );
}
