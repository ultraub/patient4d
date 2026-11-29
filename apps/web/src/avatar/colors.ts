import type { OrganState, VisualLayer } from '@patient4d/contracts';

/** Visual encoding for one organ under one layer. `solid: false` renders as wireframe (nothing is known). */
export interface OrganStyle {
  color: string;
  opacity: number;
  solid: boolean;
  label: string;
}

export const SEVERITY_COLORS = { normal: '#4f9d69', mild: '#d9b526', moderate: '#e07b1f', severe: '#c9302c', unknown: '#8792a2' } as const;
export const TRAJECTORY_COLORS = { improving: '#1f9e89', stable: '#5b7fa6', worsening: '#b5367a', unknown: '#8792a2' } as const;
export const ASSESSMENT_COLORS = { assessed: '#4b6584', partially_assessed: '#d9a026', not_assessed: '#8792a2' } as const;

const ASSESSMENT_LABELS = { assessed: 'Assessed', partially_assessed: 'Open questions', not_assessed: 'Not assessed' } as const;

/**
 * Severity and uncertainty are separate channels. An organ with no findings is
 * drawn as a grey wireframe in every layer: unknown is never drawn as normal.
 */
export function organStyle(organ: OrganState | undefined, layer: VisualLayer): OrganStyle {
  if (!organ || organ.assessment === 'not_assessed') {
    return { color: ASSESSMENT_COLORS.not_assessed, opacity: 0.35, solid: false, label: 'Not assessed' };
  }
  if (layer === 'severity') {
    return { color: SEVERITY_COLORS[organ.severity], opacity: organ.severity === 'unknown' ? 0.45 : 0.92, solid: true, label: organ.severity === 'unknown' ? 'Severity unknown' : organ.severity };
  }
  if (layer === 'trajectory') {
    return { color: TRAJECTORY_COLORS[organ.trajectory], opacity: organ.trajectory === 'unknown' ? 0.45 : 0.92, solid: true, label: organ.trajectory === 'unknown' ? 'Trajectory unknown' : organ.trajectory };
  }
  return { color: ASSESSMENT_COLORS[organ.assessment], opacity: organ.assessment === 'assessed' ? 0.9 : 0.7, solid: true, label: ASSESSMENT_LABELS[organ.assessment] };
}

export const LEGENDS: Record<VisualLayer, { color: string; label: string }[]> = {
  severity: [
    { color: SEVERITY_COLORS.normal, label: 'Normal' },
    { color: SEVERITY_COLORS.mild, label: 'Mild' },
    { color: SEVERITY_COLORS.moderate, label: 'Moderate' },
    { color: SEVERITY_COLORS.severe, label: 'Severe' },
    { color: SEVERITY_COLORS.unknown, label: 'Unknown' },
  ],
  trajectory: [
    { color: TRAJECTORY_COLORS.improving, label: 'Improving' },
    { color: TRAJECTORY_COLORS.stable, label: 'Stable' },
    { color: TRAJECTORY_COLORS.worsening, label: 'Worsening' },
    { color: TRAJECTORY_COLORS.unknown, label: 'Unknown' },
  ],
  uncertainty: [
    { color: ASSESSMENT_COLORS.assessed, label: 'Assessed' },
    { color: ASSESSMENT_COLORS.partially_assessed, label: 'Open questions' },
    { color: ASSESSMENT_COLORS.not_assessed, label: 'Not assessed (wireframe)' },
  ],
};
