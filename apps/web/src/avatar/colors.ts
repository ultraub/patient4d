import type { CSSProperties } from 'react';
import type { OrganState, VisualLayer } from '@patient4d/contracts';

/**
 * How a structure is drawn: `solid` fill, `hatched` fill (diagonal stripes; partially assessed, in the
 * uncertainty layer), `stippled` fill (grey with dots; assessed but no findings, in the severity and
 * trajectory layers) or `wireframe` (nothing is known: not assessed or missing).
 */
export type OrganPattern = 'solid' | 'hatched' | 'stippled' | 'wireframe';

/** Visual encoding for one organ under one layer. */
export interface OrganStyle {
  color: string;
  opacity: number;
  pattern: OrganPattern;
  label: string;
}

/**
 * Severity: blue for normal (kept apart from the warm ramp), then yellow, orange and dark red with
 * falling lightness so the order survives without hue. Checked for colour-vision deficiency in
 * colors.test.ts (worst pair CIEDE2000 >= 10 under protan, deutan and tritan simulation).
 */
export const SEVERITY_COLORS = { normal: '#2166ac', mild: '#fdd36a', moderate: '#f0803c', severe: '#a50f15', unknown: '#8792a2' } as const;
export const TRAJECTORY_COLORS = { improving: '#1f5fa8', stable: '#c8b27a', worsening: '#c2185b', unknown: '#8792a2' } as const;
/** Uncertainty uses one hue; the pattern carries the meaning, so it never reads as severity. */
export const UNCERTAINTY_COLOR = '#3f5873';
export const NOT_ASSESSED_COLOR = '#8792a2';

/** Selection outline and the dark edge of the highlight outline. */
export const INK_COLOR = '#1b1f3b';
/** Outline of the selected structure: bright green, used nowhere else in the palettes. */
export const SELECTED_COLOR = '#00e676';

const NOT_ASSESSED: OrganStyle = { color: NOT_ASSESSED_COLOR, opacity: 0.35, pattern: 'wireframe', label: 'Not assessed' };
const NO_FINDINGS: OrganStyle = { color: NOT_ASSESSED_COLOR, opacity: 0.85, pattern: 'stippled', label: 'Assessed, no findings' };

/**
 * Severity and uncertainty are separate channels. Unknown is never drawn as normal:
 * - not assessed or missing: grey wireframe in every layer;
 * - assessed or partially assessed with no findings: grey stipple in the severity and trajectory
 *   layers (looked at, nothing recorded; not the normal colour);
 * - the uncertainty layer follows the assessment only: assessed solid, partially assessed hatched.
 */
export function organStyle(organ: OrganState | undefined, layer: VisualLayer): OrganStyle {
  if (!organ || organ.assessment === 'not_assessed') return NOT_ASSESSED;
  if (layer !== 'uncertainty' && organ.findingIds.length === 0) return NO_FINDINGS;
  if (layer === 'severity') {
    return { color: SEVERITY_COLORS[organ.severity], opacity: organ.severity === 'unknown' ? 0.45 : 0.92, pattern: 'solid', label: organ.severity === 'unknown' ? 'Severity unknown' : organ.severity };
  }
  if (layer === 'trajectory') {
    return { color: TRAJECTORY_COLORS[organ.trajectory], opacity: organ.trajectory === 'unknown' ? 0.45 : 0.92, pattern: 'solid', label: organ.trajectory === 'unknown' ? 'Trajectory unknown' : organ.trajectory };
  }
  return organ.assessment === 'assessed'
    ? { color: UNCERTAINTY_COLOR, opacity: 0.9, pattern: 'solid', label: 'Assessed' }
    : { color: UNCERTAINTY_COLOR, opacity: 0.9, pattern: 'hatched', label: 'Partially assessed' };
}

export interface LegendItem {
  color: string;
  label: string;
  pattern: OrganPattern;
}

const NOT_ASSESSED_ITEM: LegendItem = { color: NOT_ASSESSED_COLOR, label: 'Not assessed (wireframe)', pattern: 'wireframe' };
const NO_FINDINGS_ITEM: LegendItem = { color: NOT_ASSESSED_COLOR, label: 'Assessed, no findings', pattern: 'stippled' };

export const LEGENDS: Record<VisualLayer, LegendItem[]> = {
  severity: [
    { color: SEVERITY_COLORS.normal, label: 'Normal', pattern: 'solid' },
    { color: SEVERITY_COLORS.mild, label: 'Mild', pattern: 'solid' },
    { color: SEVERITY_COLORS.moderate, label: 'Moderate', pattern: 'solid' },
    { color: SEVERITY_COLORS.severe, label: 'Severe', pattern: 'solid' },
    { color: SEVERITY_COLORS.unknown, label: 'Severity unknown', pattern: 'solid' },
    NO_FINDINGS_ITEM,
    NOT_ASSESSED_ITEM,
  ],
  trajectory: [
    { color: TRAJECTORY_COLORS.improving, label: 'Improving', pattern: 'solid' },
    { color: TRAJECTORY_COLORS.stable, label: 'Stable', pattern: 'solid' },
    { color: TRAJECTORY_COLORS.worsening, label: 'Worsening', pattern: 'solid' },
    { color: TRAJECTORY_COLORS.unknown, label: 'Trajectory unknown', pattern: 'solid' },
    NO_FINDINGS_ITEM,
    NOT_ASSESSED_ITEM,
  ],
  uncertainty: [
    { color: UNCERTAINTY_COLOR, label: 'Assessed', pattern: 'solid' },
    { color: UNCERTAINTY_COLOR, label: 'Partially assessed (hatched)', pattern: 'hatched' },
    NOT_ASSESSED_ITEM,
  ],
};

const SWATCH_BASE: CSSProperties = { borderRadius: 2, boxSizing: 'border-box', display: 'inline-block', flexShrink: 0 };

/** CSS for a small legend or chip swatch: fill, diagonal hatch, dot stipple, or dashed outline for wireframe. */
export function swatchStyle(color: string, pattern: OrganPattern, size = 12): CSSProperties {
  const base: CSSProperties = { ...SWATCH_BASE, width: size, height: size };
  if (pattern === 'wireframe') return { ...base, border: `1.5px dashed ${color}`, background: 'transparent' };
  if (pattern === 'hatched') return { ...base, border: `1px solid ${color}`, background: `repeating-linear-gradient(135deg, ${color} 0 2px, #dde3ea 2px 4px)` };
  if (pattern === 'stippled') return { ...base, backgroundColor: color, backgroundImage: 'radial-gradient(circle, #dde3ea 0 0.9px, transparent 1.1px)', backgroundSize: '3px 3px' };
  return { ...base, background: color };
}

/**
 * The whole-heart outline (a thin ring around the heart's silhouette; no chamber is painted with
 * the heart's state), or null when the heart is not assessed or missing. In the uncertainty layer
 * a partially assessed heart gets a hatched (dashed, at this width) slate ring.
 */
export function heartOutlineStyle(heart: OrganState | undefined, layer: VisualLayer): { color: string; hatched: boolean } | null {
  if (!heart || heart.assessment === 'not_assessed') return null;
  const style = organStyle(heart, layer);
  return { color: style.color, hatched: style.pattern === 'hatched' };
}

export interface OutlineLegendItem {
  label: string;
  swatch: CSSProperties;
  /** Text drawn inside the swatch (marker legends). */
  text?: string;
}

/** Legend entries for the outlines (selection, highlight, whole-heart state), as CSS swatches. */
export function outlineLegend(heart: { color: string; hatched: boolean } | null): OutlineLegendItem[] {
  const ring: CSSProperties = { ...SWATCH_BASE, width: 14, height: 10, background: 'transparent' };
  return [
    { label: 'Selected', swatch: { ...ring, border: `1.5px solid ${SELECTED_COLOR}` } },
    { label: 'Highlighted (pulsing)', swatch: { ...ring, border: '2px solid #ffffff', outline: `2px solid ${INK_COLOR}` } },
    ...(heart ? [{ label: 'Whole-heart state (thin outline)', swatch: { ...ring, borderRadius: 7, border: `2px ${heart.hatched ? 'dashed' : 'solid'} ${heart.color}` } }] : []),
  ];
}

/** Trajectory tag text; worsening points up, improving down. */
export const TRAJECTORY_TAGS = { worsening: '▲ worsening', improving: '▼ improving', stable: '= stable' } as const;

/**
 * The trajectory tag for a structure (trajectory layer only), or null: none for an unknown
 * trajectory, and none where the fill shows no trajectory (not assessed, or no findings).
 */
export function trajectoryTag(organ: OrganState | undefined): string | null {
  if (!organ || organ.assessment === 'not_assessed' || organ.findingIds.length === 0) return null;
  return organ.trajectory === 'unknown' ? null : TRAJECTORY_TAGS[organ.trajectory];
}

/** Information-gap badge: outlined, filled in the uncertainty layer. */
export function gapBadgeColors(layer: VisualLayer): { background: string; color: string } {
  return layer === 'uncertainty' ? { background: INK_COLOR, color: '#ffffff' } : { background: '#ffffff', color: INK_COLOR };
}

/** Legend entries for the screen-space markers: gap badges in every layer, trajectory tags in the trajectory layer. */
export function markerLegend(layer: VisualLayer): OutlineLegendItem[] {
  const pill: CSSProperties = { display: 'inline-block', borderRadius: 10, padding: '0 5px', fontSize: 10, fontWeight: 600, lineHeight: '14px', whiteSpace: 'nowrap', border: `1.5px solid ${INK_COLOR}`, ...gapBadgeColors(layer) };
  return [
    { label: 'Open questions', text: '? n', swatch: pill },
    ...(layer === 'trajectory' ? [{ label: 'Worsening, improving, stable', text: '▲ ▼ =', swatch: { ...pill, fontWeight: 500, border: '1px solid #555', background: '#ffffff', color: INK_COLOR } }] : []),
  ];
}
