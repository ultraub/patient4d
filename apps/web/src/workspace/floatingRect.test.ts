import { describe, expect, it } from 'vitest';
import { MARGIN, centred, clampRect, moveRect, resizeRect } from './floatingRect';

const bounds = { width: 1200, height: 800 };
const limits = { minWidth: 300, maxWidth: 720, minHeight: 280, maxHeight: 900 };
const start = { left: 400, top: 120, width: 400, height: 560 };

describe('floating panel geometry', () => {
  it('opens centred at the remembered size', () => {
    expect(centred({ width: 400, height: 560 }, bounds, limits)).toEqual({ left: 400, top: 120, width: 400, height: 560 });
  });

  it('shrinks to fit a small container and stays inside it', () => {
    const r = centred({ width: 400, height: 560 }, { width: 500, height: 400 }, limits);
    expect(r).toEqual({ left: 50, top: MARGIN, width: 400, height: 400 - 2 * MARGIN });
  });

  it('moves by the drag offset but never past the container edges', () => {
    expect(moveRect(start, -50, 30, bounds, limits)).toMatchObject({ left: 350, top: 150, width: 400, height: 560 });
    expect(moveRect(start, -5000, -5000, bounds, limits)).toMatchObject({ left: MARGIN, top: MARGIN });
    expect(moveRect(start, 5000, 5000, bounds, limits)).toMatchObject({ left: 1200 - 400 - MARGIN, top: 800 - 560 - MARGIN });
  });

  it('resizes from each edge, keeping the opposite edge in place', () => {
    expect(resizeRect(start, { e: true }, 100, 0, bounds, limits)).toEqual({ ...start, width: 500 });
    expect(resizeRect(start, { w: true }, -100, 0, bounds, limits)).toEqual({ ...start, left: 300, width: 500 });
    expect(resizeRect(start, { s: true }, 0, 50, bounds, limits)).toEqual({ ...start, height: 610 });
    expect(resizeRect(start, { n: true }, 0, -50, bounds, limits)).toEqual({ ...start, top: 70, height: 610 });
    expect(resizeRect(start, { n: true, w: true }, -20, -20, bounds, limits)).toEqual({ left: 380, top: 100, width: 420, height: 580 });
  });

  it('respects the minimum and maximum size and the container', () => {
    expect(resizeRect(start, { w: true }, 500, 0, bounds, limits)).toMatchObject({ left: 500, width: 300 }); // right edge stays at 800
    expect(resizeRect(start, { e: true }, 1000, 0, bounds, limits).width).toBe(720);
    expect(resizeRect(start, { s: true }, 0, 1000, bounds, limits)).toMatchObject({ top: 120, height: 800 - MARGIN - 120 });
    expect(resizeRect(start, { n: true }, 0, -1000, bounds, limits)).toMatchObject({ top: MARGIN, height: 680 - MARGIN });
  });

  it('pulls a panel back inside when the container shrinks', () => {
    expect(clampRect({ left: 900, top: 500, width: 400, height: 560 }, { width: 1000, height: 700 }, limits))
      .toEqual({ left: 1000 - 400 - MARGIN, top: 700 - 560 - MARGIN, width: 400, height: 560 });
  });
});
