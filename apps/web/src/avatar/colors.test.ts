import { describe, expect, it } from 'vitest';
import type { OrganState } from '@patient4d/contracts';
import { SEVERITY_COLORS, organStyle } from './colors';

const organ = (patch: Partial<OrganState>): OrganState => ({ anatomyId: 'heart', severity: 'unknown', trajectory: 'unknown', assessment: 'not_assessed', findingIds: [], unresolvedQuestionIds: [], ...patch });

describe('organStyle', () => {
  it('never draws an unassessed organ as normal, in any layer', () => {
    for (const layer of ['severity', 'trajectory', 'uncertainty'] as const) {
      const style = organStyle(organ({}), layer);
      expect(style.solid).toBe(false);
      expect(style.color).not.toBe(SEVERITY_COLORS.normal);
      expect(organStyle(undefined, layer).solid).toBe(false);
    }
  });
  it('keeps severity and uncertainty as separate channels', () => {
    const severe = organ({ severity: 'severe', assessment: 'partially_assessed', findingIds: ['f1'], unresolvedQuestionIds: ['q1'] });
    expect(organStyle(severe, 'severity').color).toBe(SEVERITY_COLORS.severe);
    expect(organStyle(severe, 'uncertainty').label).toBe('Open questions');
  });
});
