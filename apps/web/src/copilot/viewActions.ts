import { anatomy, type PatientState, type VisualCommand } from '@patient4d/contracts';

/** What the labels can look up in the state on screen (absent in the harness: ids are shown instead). */
export interface LabelContext {
  studies: Map<string, string>;
  evidence: Map<string, string>;
}

export function labelContext(state: PatientState | null): LabelContext {
  return {
    studies: new Map((state?.imagingStudies ?? []).map((s) => [s.id, s.description])),
    evidence: new Map((state?.evidence ?? []).map((e) => [e.id, e.label ?? e.id])),
  };
}

const LAYER: Record<string, string> = { severity: 'severity', trajectory: 'trajectory', uncertainty: 'uncertainty (what is unknown)' };

function list(labels: string[], max = 3): string {
  const shown = labels.slice(0, max);
  const rest = labels.length - shown.length;
  const head = shown.length > 1 ? `${shown.slice(0, -1).join(', ')} and ${shown[shown.length - 1]}` : shown[0] ?? '';
  return rest > 0 ? `${shown.join(', ')} and ${rest} more` : head;
}

export function formatTime(iso: string | undefined): string {
  if (!iso) return '?';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'UTC' });
}

/** A plain-language button label for a view command. */
export function commandLabel(command: VisualCommand, ctx: LabelContext): string {
  const structures = list((command.anatomyIds ?? []).map((id) => anatomy.label(id).toLowerCase()));
  switch (command.action) {
    case 'open_study':
      return `Open ${ctx.studies.get(command.studyId ?? '') ?? command.studyId}`;
    case 'highlight_anatomy':
      return `Highlight ${structures}`;
    case 'focus_anatomy':
      return `Focus on ${structures}`;
    case 'show_relationships':
      return `Show ${structures} together`;
    case 'set_layer':
      return `Show ${LAYER[command.layer ?? ''] ?? command.layer} overlay`;
    case 'open_evidence':
      return `Open ${list((command.evidenceIds ?? []).map((id) => ctx.evidence.get(id) ?? id), 2)}`;
    case 'set_timepoint':
      return `Go to ${formatTime(command.timepoint)}`;
    case 'compare_timepoints':
      return `Compare ${formatTime(command.comparisonTimepoint)} with ${formatTime(command.timepoint)}`;
    case 'reset_view':
      return 'Reset the view';
    default:
      return command.action;
  }
}

/** Studies a claim rests on (via its evidence), so the claim can offer "Open <study>". */
export function citedStudies(evidenceIds: string[], state: PatientState | null): { id: string; description: string }[] {
  if (!state) return [];
  const byEvidence = new Map(state.evidence.map((e) => [e.id, e.studyId]));
  const ids = [...new Set(evidenceIds.map((id) => byEvidence.get(id)).filter((s): s is string => Boolean(s)))];
  return ids.flatMap((id) => {
    const study = state.imagingStudies.find((s) => s.id === id);
    return study ? [{ id, description: study.description }] : [];
  });
}
