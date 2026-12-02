/** Geometry of a floating panel inside its container, in px relative to the container's top-left. */

export interface Rect { left: number; top: number; width: number; height: number }
export interface Size { width: number; height: number }
export interface SizeLimits { minWidth: number; maxWidth: number; minHeight: number; maxHeight: number }
/** Which edges a resize handle moves. */
export interface Edges { n?: boolean; s?: boolean; e?: boolean; w?: boolean }

/** Gap kept between the panel and the container's edges. */
export const MARGIN = 8;

const clamp = (value: number, min: number, max: number) => Math.min(Math.max(value, min), Math.max(min, max));

/** Size limits narrowed to what fits in the container (a container smaller than the minimum wins). */
function fit(bounds: Size, limits: SizeLimits): SizeLimits {
  const roomW = Math.max(0, bounds.width - 2 * MARGIN), roomH = Math.max(0, bounds.height - 2 * MARGIN);
  return {
    minWidth: Math.min(limits.minWidth, roomW), maxWidth: Math.min(limits.maxWidth, roomW),
    minHeight: Math.min(limits.minHeight, roomH), maxHeight: Math.min(limits.maxHeight, roomH),
  };
}

/** The rect made to fit: size within limits and container, wholly inside the container. */
export function clampRect(rect: Rect, bounds: Size, limits: SizeLimits): Rect {
  const l = fit(bounds, limits);
  const width = Math.round(clamp(rect.width, l.minWidth, l.maxWidth));
  const height = Math.round(clamp(rect.height, l.minHeight, l.maxHeight));
  return {
    width,
    height,
    left: Math.round(clamp(rect.left, MARGIN, bounds.width - width - MARGIN)),
    top: Math.round(clamp(rect.top, MARGIN, bounds.height - height - MARGIN)),
  };
}

/** A panel of `size`, centred in the container. */
export function centred(size: Size, bounds: Size, limits: SizeLimits): Rect {
  return clampRect({ ...size, left: (bounds.width - size.width) / 2, top: (bounds.height - size.height) / 2 }, bounds, limits);
}

/** The panel dragged by (dx, dy), kept inside the container. */
export function moveRect(start: Rect, dx: number, dy: number, bounds: Size, limits: SizeLimits): Rect {
  return clampRect({ ...start, left: start.left + dx, top: start.top + dy }, bounds, limits);
}

/** The panel resized by dragging `edges` by (dx, dy). Edges not dragged stay put. */
export function resizeRect(start: Rect, edges: Edges, dx: number, dy: number, bounds: Size, limits: SizeLimits): Rect {
  const l = fit(bounds, limits);
  let left = start.left, top = start.top;
  let right = start.left + start.width, bottom = start.top + start.height;
  if (edges.e) right = clamp(right + dx, left + l.minWidth, Math.min(left + l.maxWidth, bounds.width - MARGIN));
  if (edges.w) left = clamp(left + dx, Math.max(right - l.maxWidth, MARGIN), right - l.minWidth);
  if (edges.s) bottom = clamp(bottom + dy, top + l.minHeight, Math.min(top + l.maxHeight, bounds.height - MARGIN));
  if (edges.n) top = clamp(top + dy, Math.max(bottom - l.maxHeight, MARGIN), bottom - l.minHeight);
  return { left: Math.round(left), top: Math.round(top), width: Math.round(right - left), height: Math.round(bottom - top) };
}
