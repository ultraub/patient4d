import { validateVisualCommand, type PatientState, type VisualCommand, type VisualLayer } from '@patient4d/contracts';

/** The part of the workspace that visual commands are allowed to change. Nothing else is reachable. */
export interface ViewState {
  layer: VisualLayer;
  selectedAnatomyId: string | null;
  highlightedAnatomyIds: string[];
  focusAnatomyIds: string[];
  activeStudyId: string | null;
  activeEvidenceIds: string[];
  timepoint: string | null;
  compareTimepoint: string | null;
}

export const initialView: ViewState = {
  layer: 'severity',
  selectedAnatomyId: null,
  highlightedAnatomyIds: [],
  focusAnatomyIds: [],
  activeStudyId: null,
  activeEvidenceIds: [],
  timepoint: null,
  compareTimepoint: null,
};

export interface CommandLogEntry {
  command: unknown;
  status: 'applied' | 'rejected';
  reason?: string;
  at: string;
}

/** Pure interpreter: one validated command -> the next view state. This switch is the complete command surface. */
export function applyCommand(view: ViewState, command: VisualCommand): ViewState {
  switch (command.action) {
    case 'highlight_anatomy':
      return { ...view, highlightedAnatomyIds: command.anatomyIds ?? [] };
    case 'show_relationships':
      return { ...view, highlightedAnatomyIds: command.anatomyIds ?? [], focusAnatomyIds: command.anatomyIds ?? [] };
    case 'focus_anatomy':
      return { ...view, focusAnatomyIds: command.anatomyIds ?? [], selectedAnatomyId: command.anatomyIds?.[0] ?? null };
    case 'open_study':
      return { ...view, activeStudyId: command.studyId ?? null };
    case 'open_evidence':
      return { ...view, activeEvidenceIds: command.evidenceIds ?? [] };
    case 'set_layer':
      return { ...view, layer: command.layer ?? view.layer };
    case 'set_timepoint':
      return { ...view, timepoint: command.timepoint ?? null, compareTimepoint: null };
    case 'compare_timepoints':
      return { ...view, timepoint: command.timepoint ?? null, compareTimepoint: command.comparisonTimepoint ?? null };
    case 'reset_view':
      return { ...initialView };
    default:
      return view;
  }
}

/**
 * Validate then apply a batch. Invalid commands are skipped and logged with
 * the reason; valid ones in the same batch still apply.
 */
export function runCommands(
  view: ViewState,
  commands: unknown[],
  state: PatientState | null,
): { view: ViewState; log: CommandLogEntry[] } {
  const log: CommandLogEntry[] = [];
  let next = view;
  for (const command of commands) {
    const check = validateVisualCommand(command, state);
    const at = new Date().toISOString();
    if (check.ok) {
      next = applyCommand(next, command as VisualCommand);
      log.push({ command, status: 'applied', at });
    } else {
      log.push({ command, status: 'rejected', reason: check.errors.join('; '), at });
    }
  }
  return { view: next, log };
}
