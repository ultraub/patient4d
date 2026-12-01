import { describe, expect, it } from 'vitest';
import type { PatientState, VisualCommand } from '@patient4d/contracts';
import stage5 from '@fixtures/patient-states/stage-5-chest-ct.json';
import { citedStudies, commandLabel, formatTime, labelContext } from './viewActions';

const state = stage5 as unknown as PatientState;
const ctx = labelContext(state);
const label = (command: Omit<VisualCommand, 'id'>) => commandLabel({ id: 'vc-1', ...command } as VisualCommand, ctx);

describe('view action labels', () => {
  it('names studies, structures, overlays and times in plain language', () => {
    const ct = state.imagingStudies.find((s) => s.id === 'img-ct-1')!;
    expect(label({ action: 'open_study', studyId: 'img-ct-1' })).toBe(`Open ${ct.description}`);
    expect(label({ action: 'highlight_anatomy', anatomyIds: ['lung_left', 'lung_right'] })).toMatch(/^Highlight .*lung.* and .*lung/i);
    expect(label({ action: 'focus_anatomy', anatomyIds: ['heart.left_ventricle'] })).toMatch(/^Focus on left ventricle$/i);
    expect(label({ action: 'set_layer', layer: 'uncertainty' })).toBe('Show uncertainty (what is unknown) overlay');
    expect(label({ action: 'compare_timepoints', timepoint: '2026-11-23T08:00:00Z', comparisonTimepoint: '2026-11-20T08:30:00Z' }))
      .toBe(`Compare ${formatTime('2026-11-20T08:30:00Z')} with ${formatTime('2026-11-23T08:00:00Z')}`);
  });

  it('shortens long structure lists', () => {
    const many = label({ action: 'highlight_anatomy', anatomyIds: ['heart', 'lung_left', 'lung_right', 'pleural_space_left', 'pleural_space_right'] });
    expect(many).toMatch(/and 2 more$/);
  });

  it('falls back to ids without a state (component harness)', () => {
    expect(commandLabel({ id: 'vc-1', action: 'open_study', studyId: 'img-ct-1' }, labelContext(null))).toBe('Open img-ct-1');
  });

  it('finds the studies a claim rests on', () => {
    const cxrEvidence = state.evidence.find((e) => e.studyId === 'img-cxr-1')!.id;
    expect(citedStudies([cxrEvidence, 'obs-spo2-2'], state).map((s) => s.id)).toEqual(['img-cxr-1']);
    expect(citedStudies([cxrEvidence], null)).toEqual([]);
  });
});
