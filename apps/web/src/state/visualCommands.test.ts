import { describe, expect, it } from 'vitest';
import type { AgentResponse, PatientState } from '@patient4d/contracts';
import invalid from '@fixtures/errors/invalid-visual-commands.json';
import badResponse from '@fixtures/errors/agent-response-invalid-references.json';
import stage5Json from '@fixtures/patient-states/stage-5-chest-ct.json';
import hypoxemia from '@fixtures/agent-responses/stage-5.hypoxemia.json';
import { initialView, runCommands } from './visualCommands';

const stage5 = stage5Json as unknown as PatientState;

describe('runCommands', () => {
  it('applies the scripted hypoxemia answer: opens the CT, shows uncertainty, highlights lungs and pleura', () => {
    const { view, log } = runCommands(initialView, (hypoxemia as unknown as AgentResponse).visualCommands, stage5);
    expect(log.every((entry) => entry.status === 'applied')).toBe(true);
    expect(view.activeStudyId).toBe('img-ct-1');
    expect(view.layer).toBe('uncertainty');
    expect(view.highlightedAnatomyIds).toEqual(expect.arrayContaining(['lung_right.lower_lobe', 'pleural_space_right']));
    expect(view.activeEvidenceIds).toEqual(['src-img-ct-1-e2']);
  });

  it('never changes the view for an invalid command', () => {
    for (const { command } of invalid) {
      const { view, log } = runCommands(initialView, [command], stage5);
      expect(view).toEqual(initialView);
      expect(log[0].status).toBe('rejected');
      expect(log[0].reason).toBeTruthy();
    }
  });

  it('applies the valid commands of a batch and skips the invalid ones', () => {
    const { view, log } = runCommands(initialView, badResponse.visualCommands, stage5);
    expect(log.map((entry) => entry.status)).toEqual(['rejected', 'rejected', 'applied']);
    expect(view.highlightedAnatomyIds).toEqual(['lung_right.lower_lobe']);
  });

  it('reset_view returns to the initial view', () => {
    const moved = runCommands(initialView, [{ id: 'a', action: 'set_layer', layer: 'trajectory' }, { id: 'b', action: 'focus_anatomy', anatomyIds: ['heart'] }], stage5).view;
    expect(moved.layer).toBe('trajectory');
    expect(runCommands(moved, [{ id: 'c', action: 'reset_view' }], stage5).view).toEqual(initialView);
  });
});
