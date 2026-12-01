/**
 * Screen-space markers over the 3D view, as plain DOM:
 * - information-gap badges ("? n", n = distinct open questions) above each structure with
 *   unresolved questions, clustered when close; a click selects the structure (for a cluster,
 *   the nearest common ancestor of its members);
 * - trajectory tags ("▲ worsening", "▼ improving", "= stable") in the trajectory layer.
 *
 * Layout runs inside the canvas (useFrame) but only when the camera, the canvas size or the inputs
 * change, and writes element styles directly: no React render per frame. Off-screen markers are
 * pinned to the canvas edge with a dashed border and an arrow.
 *
 * Badges and tags share one layout pass: badges are placed first (above their anchor), then each
 * tag (below its anchor) is pushed down past any badge or earlier tag it would overlap.
 */
import { useEffect, useMemo, useRef, type RefObject } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { anatomy, type PatientState, type VisualLayer } from '@patient4d/contracts';
import { clusterBadges, gapAnchors, placeOnCanvas, tagAnchors, type AnatomyModel } from './anatomyModel';
import { gapBadgeColors, INK_COLOR, trajectoryTag } from './colors';

/** Rendered badge height (CSS pixels): 16px line, 1px padding and 1.5px border top and bottom. Badges sit this far above their anchor. */
export const BADGE_HEIGHT_PX = 21;
/** Badges whose centres are closer than this (CSS pixels) merge into one. */
export const BADGE_CLUSTER_PX = 34;
/** Gap between a tag and its anchor point, and between stacked markers (CSS pixels). */
const TAG_OFFSET_PX = 6;
const STACK_GAP_PX = 2;
const EDGE_MARGIN_PX = 6;
/** Camera matrix change (world units, and projection terms) below which the layout is kept. */
const CAMERA_EPSILON = 1e-5;

const BADGE_CSS = 'position:absolute;transform:translate(-50%,-100%);white-space:nowrap;border-radius:10px;padding:1px 6px;font:600 11px/16px system-ui,sans-serif;'
  + `border:1.5px solid ${INK_COLOR};box-shadow:0 1px 2px #0003;pointer-events:auto;cursor:pointer;margin:0;`;
const TAG_CSS = 'position:absolute;transform:translateX(-50%);white-space:nowrap;border-radius:4px;padding:0 5px;font:500 11px/15px system-ui,sans-serif;'
  + `border:1px solid #555;background:#ffffffe6;color:${INK_COLOR};pointer-events:none;`;

interface Rect { x: number; y: number; w: number; h: number }
const overlaps = (a: Rect, b: Rect) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

type Marker = HTMLElement & { p4dText?: string; p4dW?: number; p4dH?: number };

/** Sets the text (and re-measures) only when it changed. */
function setText(el: Marker, text: string) {
  if (el.p4dText === text) return;
  el.p4dText = text;
  el.textContent = text;
  el.p4dW = el.offsetWidth;
  el.p4dH = el.offsetHeight;
}

/** Development only: time spent in the layout, read by the performance script. */
interface LayoutStats { layouts: number; totalMs: number; maxMs: number; frames: number }

export function InfoGapLayer({ model, organs, layer, focusAnatomyIds, container, onAnatomySelect }: {
  model: AnatomyModel;
  organs: PatientState['organs'];
  layer: VisualLayer;
  focusAnatomyIds: string[];
  /** An absolutely positioned DOM element over the canvas (pointer-events: none). */
  container: RefObject<HTMLDivElement>;
  onAnatomySelect: (anatomyId: string) => void;
}) {
  const { camera, size } = useThree();
  const badges = useMemo(() => gapAnchors(model, organs, focusAnatomyIds), [model, organs, focusAnatomyIds]);
  const tags = useMemo(() => (layer === 'trajectory' ? tagAnchors(model, organs, trajectoryTag, focusAnatomyIds) : []), [model, organs, layer, focusAnatomyIds]);

  const select = useRef(onAnatomySelect);
  select.current = onAnatomySelect;
  const dirty = useRef(true);
  useEffect(() => { dirty.current = true; }, [badges, tags, layer, size.width, size.height]);

  const pool = useRef<{ badges: Marker[]; tags: Marker[] }>({ badges: [], tags: [] });
  useEffect(() => () => {
    for (const el of [...pool.current.badges, ...pool.current.tags]) el.remove();
    pool.current = { badges: [], tags: [] };
  }, []);

  const scratch = useMemo(() => ({ v: new THREE.Vector3(), last: new Float64Array(32) }), []);

  useFrame(() => {
    const root = container.current;
    if (!root) return;
    if (import.meta.env.DEV) {
      const w = window as unknown as { __p4dLayoutStats?: LayoutStats };
      w.__p4dLayoutStats ??= { layouts: 0, totalMs: 0, maxMs: 0, frames: 0 };
      w.__p4dLayoutStats.frames++;
    }
    // Recompute only when the camera moved, the canvas resized or the inputs changed. Orbit damping
    // keeps moving the camera by vanishing amounts after a drag: changes below CAMERA_EPSILON (well
    // under a pixel) are ignored, measured against the camera of the last layout, so drift still adds up.
    camera.updateMatrixWorld();
    const m = camera.matrixWorld.elements, p = camera.projectionMatrix.elements, last = scratch.last;
    let moved = false;
    for (let i = 0; i < 16 && !moved; i++) moved = Math.abs(last[i] - m[i]) > CAMERA_EPSILON || Math.abs(last[16 + i] - p[i]) > CAMERA_EPSILON;
    if (!moved && !dirty.current) return;
    dirty.current = false;
    last.set(m, 0);
    last.set(p, 16);
    const t0 = performance.now();

    const { width, height } = size;
    const project = (point: THREE.Vector3) => scratch.v.copy(point).project(camera);

    // Badges: placed above their anchor, then clustered.
    const placed = badges.map((anchor) => ({
      anatomyId: anchor.anatomyId,
      questionIds: anchor.questionIds,
      ...placeOnCanvas(project(anchor.point), width, height, { left: 26, right: 26, top: 20, bottom: EDGE_MARGIN_PX }),
    }));
    const clusters = clusterBadges(placed, BADGE_CLUSTER_PX);
    const taken: Rect[] = [];
    const fill = gapBadgeColors(layer);
    clusters.forEach((cluster, i) => {
      let el = pool.current.badges[i];
      if (!el) {
        const button = document.createElement('button');
        button.type = 'button';
        el = button;
        el.style.cssText = BADGE_CSS;
        el.addEventListener('click', (event) => {
          event.stopPropagation();
          const id = (event.currentTarget as HTMLElement).dataset.anatomyId;
          if (id) select.current(id);
        });
        root.appendChild(el);
        pool.current.badges[i] = el;
      }
      const names = cluster.memberIds.map((id) => anatomy.label(id)).join(', ');
      const n = cluster.questionIds.length;
      el.dataset.anatomyId = cluster.anatomyId;
      el.title = `${n} open question${n === 1 ? '' : 's'}: ${names}`;
      el.setAttribute('aria-label', `${n} open question${n === 1 ? '' : 's'} for ${names}. Select ${anatomy.label(cluster.anatomyId)}.`);
      el.style.background = fill.background;
      el.style.color = fill.color;
      el.style.borderStyle = cluster.offscreen ? 'dashed' : 'solid';
      el.style.display = 'block';
      setText(el, `? ${n}${cluster.arrow ? ` ${cluster.arrow}` : ''}`);
      el.style.left = `${cluster.x.toFixed(1)}px`;
      el.style.top = `${cluster.y.toFixed(1)}px`;
      taken.push({ x: cluster.x - el.p4dW! / 2, y: cluster.y - el.p4dH!, w: el.p4dW!, h: el.p4dH! });
    });
    for (let i = clusters.length; i < pool.current.badges.length; i++) pool.current.badges[i].style.display = 'none';

    // Tags: below their anchor, pushed down past any badge or earlier tag they would overlap.
    tags.forEach((anchor, i) => {
      let el = pool.current.tags[i];
      if (!el) {
        el = document.createElement('div');
        el.style.cssText = TAG_CSS;
        root.appendChild(el);
        pool.current.tags[i] = el;
      }
      const place = placeOnCanvas(project(anchor.point), width, height, { left: 50, right: 50, top: EDGE_MARGIN_PX, bottom: 24 });
      el.title = anatomy.label(anchor.anatomyId);
      el.style.borderStyle = place.offscreen ? 'dashed' : 'solid';
      el.style.display = 'block';
      setText(el, place.offscreen ? `${place.arrow} ${anchor.text}` : anchor.text);
      const w = el.p4dW!, h = el.p4dH!;
      const rect: Rect = { x: place.x - w / 2, y: Math.min(place.y + TAG_OFFSET_PX, height - h - EDGE_MARGIN_PX), w, h };
      if (place.offscreen) rect.y = Math.min(Math.max(place.y - h / 2, EDGE_MARGIN_PX), height - h - EDGE_MARGIN_PX);
      for (let tries = 0; tries < 4; tries++) {
        const hit = taken.find((other) => overlaps(rect, other));
        if (!hit) break;
        rect.y = hit.y + hit.h + STACK_GAP_PX;
      }
      taken.push(rect);
      el.style.left = `${place.x.toFixed(1)}px`;
      el.style.top = `${rect.y.toFixed(1)}px`;
    });
    for (let i = tags.length; i < pool.current.tags.length; i++) pool.current.tags[i].style.display = 'none';

    if (import.meta.env.DEV) {
      const stats = (window as unknown as { __p4dLayoutStats: LayoutStats }).__p4dLayoutStats;
      const ms = performance.now() - t0;
      stats.layouts++;
      stats.totalMs += ms;
      stats.maxMs = Math.max(stats.maxMs, ms);
    }
  });
  return null;
}
