import { describe, expect, it } from 'vitest';
import type { OrganState } from '@patient4d/contracts';
import { gapBadgeColors, heartOutlineStyle, INK_COLOR, LEGENDS, markerLegend, trajectoryTag, NOT_ASSESSED_COLOR, outlineLegend, SEVERITY_COLORS, TRAJECTORY_COLORS, UNCERTAINTY_COLOR, organStyle } from './colors';
import { ciede2000, simulateLab, VISIONS, worstPair } from './colorVision';

const organ = (patch: Partial<OrganState>): OrganState => ({ anatomyId: 'heart', severity: 'unknown', trajectory: 'unknown', assessment: 'not_assessed', findingIds: [], unresolvedQuestionIds: [], ...patch });
const LAYERS = ['severity', 'trajectory', 'uncertainty'] as const;

describe('organStyle', () => {
  it('never draws an unassessed or missing organ as normal, in any layer: grey wireframe', () => {
    for (const layer of LAYERS) {
      for (const style of [organStyle(organ({}), layer), organStyle(undefined, layer)]) {
        expect(style.pattern).toBe('wireframe');
        expect(style.color).toBe(NOT_ASSESSED_COLOR);
        expect(style.color).not.toBe(SEVERITY_COLORS.normal);
      }
    }
  });

  describe('every combination: assessment × findings × layer', () => {
    const ASSESSMENTS = ['not_assessed', 'assessed', 'partially_assessed'] as const;
    for (const assessment of ASSESSMENTS) {
      for (const findings of [0, 2]) {
        for (const layer of LAYERS) {
          it(`${assessment}, ${findings} findings, ${layer} layer`, () => {
            // "normal" and "stable" on purpose: the most misleading input for a structure with no findings.
            const style = organStyle(organ({ assessment, severity: 'normal', trajectory: 'stable', findingIds: Array.from({ length: findings }, (_, i) => `f${i}`) }), layer);
            if (findings === 0) expect(style.color, 'never the normal colour with 0 findings').not.toBe(SEVERITY_COLORS.normal);
            expect(style.pattern === 'wireframe', 'wireframe only when not assessed').toBe(assessment === 'not_assessed');
            if (assessment === 'not_assessed') {
              expect(style.color).toBe(NOT_ASSESSED_COLOR);
              return;
            }
            if (layer === 'uncertainty') {
              // Follows the assessment only, whatever the finding count.
              expect(style.color).toBe(UNCERTAINTY_COLOR);
              expect(style.pattern).toBe(assessment === 'assessed' ? 'solid' : 'hatched');
            } else if (findings === 0) {
              expect(style).toMatchObject({ color: NOT_ASSESSED_COLOR, pattern: 'stippled', label: 'Assessed, no findings' });
            } else {
              expect(style.pattern).toBe('solid');
              expect(style.color).toBe(layer === 'severity' ? SEVERITY_COLORS.normal : TRAJECTORY_COLORS.stable);
            }
          });
        }
      }
    }
  });

  it('hatches partially assessed structures in the uncertainty layer, never with a severity colour', () => {
    for (const severity of ['normal', 'mild', 'moderate', 'severe', 'unknown'] as const) {
      const style = organStyle(organ({ severity, assessment: 'partially_assessed', findingIds: ['f1'], unresolvedQuestionIds: ['q1'] }), 'uncertainty');
      expect(style.pattern).toBe('hatched');
      expect(Object.values(SEVERITY_COLORS)).not.toContain(style.color);
      expect(style.label).toBe('Partially assessed');
    }
    expect(organStyle(organ({ severity: 'severe', assessment: 'assessed', findingIds: ['f1'] }), 'uncertainty').pattern).toBe('solid');
  });

  it('keeps severity and uncertainty as separate channels', () => {
    const severe = organ({ severity: 'severe', assessment: 'partially_assessed', findingIds: ['f1'], unresolvedQuestionIds: ['q1'] });
    expect(organStyle(severe, 'severity').color).toBe(SEVERITY_COLORS.severe);
    expect(organStyle(severe, 'severity').pattern).toBe('solid');
    expect(organStyle(severe, 'uncertainty').color).toBe(organStyle(organ({ severity: 'mild', assessment: 'partially_assessed', findingIds: ['f1'] }), 'uncertainty').color);
  });
});

describe('legends', () => {
  it('always explain the wireframe, and the hatch in the uncertainty layer', () => {
    for (const layer of LAYERS) expect(LEGENDS[layer].some((i) => i.pattern === 'wireframe' && /not assessed/i.test(i.label))).toBe(true);
    expect(LEGENDS.uncertainty.some((i) => i.pattern === 'hatched' && /partially assessed/i.test(i.label))).toBe(true);
  });
  it('explain the stipple in the severity and trajectory layers, and not in the uncertainty layer', () => {
    for (const layer of ['severity', 'trajectory'] as const) expect(LEGENDS[layer].some((i) => i.pattern === 'stippled' && i.label === 'Assessed, no findings')).toBe(true);
    expect(LEGENDS.uncertainty.some((i) => i.pattern === 'stippled')).toBe(false);
  });
  it('list the selection and highlight outlines, and the heart outline only when it is drawn', () => {
    expect(outlineLegend(null).map((i) => i.label)).toEqual(['Selected', 'Highlighted (pulsing)']);
    expect(outlineLegend({ color: '#a50f15', hatched: false }).map((i) => i.label)).toContain('Whole-heart state (thin outline)');
  });
});

describe('heartOutlineStyle', () => {
  it('is not drawn when the heart is unassessed or missing', () => {
    for (const layer of LAYERS) {
      expect(heartOutlineStyle(undefined, layer)).toBeNull();
      expect(heartOutlineStyle(organ({ assessment: 'not_assessed', severity: 'severe', findingIds: ['f1'] }), layer)).toBeNull();
    }
  });
  it("takes the heart's own layer colour", () => {
    const heart = organ({ assessment: 'partially_assessed', severity: 'severe', trajectory: 'worsening', findingIds: ['f1'] });
    expect(heartOutlineStyle(heart, 'severity')).toEqual({ color: SEVERITY_COLORS.severe, hatched: false });
    expect(heartOutlineStyle(heart, 'trajectory')).toEqual({ color: TRAJECTORY_COLORS.worsening, hatched: false });
    expect(heartOutlineStyle(heart, 'uncertainty')).toEqual({ color: UNCERTAINTY_COLOR, hatched: true });
    expect(heartOutlineStyle({ ...heart, assessment: 'assessed' }, 'uncertainty')).toEqual({ color: UNCERTAINTY_COLOR, hatched: false });
  });
  it('is grey, never the normal colour, for an assessed heart with no findings', () => {
    expect(heartOutlineStyle(organ({ assessment: 'assessed', severity: 'normal' }), 'severity')?.color).toBe(NOT_ASSESSED_COLOR);
  });
});

describe('colour-vision guard (Machado 2009 at full severity, CIEDE2000)', () => {
  it('reproduces a known CIEDE2000 reference pair (Sharma et al. 2005, pair 1)', () => {
    expect(ciede2000([50, 2.6772, -79.7751], [50, 0, -82.7485])).toBeCloseTo(2.0425, 3);
  });
  it('leaves colours unchanged for normal vision', () => {
    expect(ciede2000(simulateLab('#c2185b', 'normal'), simulateLab('#c2185b', 'normal'))).toBe(0);
  });
  for (const [name, palette] of [['severity', SEVERITY_COLORS], ['trajectory', TRAJECTORY_COLORS]] as const) {
    for (const vision of VISIONS) {
      it(`${name} palette: worst pair under ${vision} vision is at least 10`, () => {
        const worst = worstPair(palette, vision);
        expect(worst.deltaE, `${worst.a} vs ${worst.b}`).toBeGreaterThanOrEqual(10);
      });
    }
  }
});

describe('trajectoryTag', () => {
  const known = (trajectory: OrganState['trajectory']) => organ({ assessment: 'assessed', trajectory, findingIds: ['f1'] });
  it('tags a known trajectory: worsening up, improving down, stable equal', () => {
    expect(trajectoryTag(known('worsening'))).toBe('▲ worsening');
    expect(trajectoryTag(known('improving'))).toBe('▼ improving');
    expect(trajectoryTag(known('stable'))).toBe('= stable');
  });
  it('has no tag for an unknown trajectory, an unassessed or missing structure, or one with no findings', () => {
    expect(trajectoryTag(known('unknown'))).toBeNull();
    expect(trajectoryTag(undefined)).toBeNull();
    expect(trajectoryTag(organ({ assessment: 'not_assessed', trajectory: 'worsening', findingIds: ['f1'] }))).toBeNull();
    expect(trajectoryTag(organ({ assessment: 'assessed', trajectory: 'worsening' }))).toBeNull();
  });
});

describe('marker legend and badge style', () => {
  it('explains "? n" in every layer, and the tags only in the trajectory layer', () => {
    for (const layer of LAYERS) expect(markerLegend(layer).some((i) => i.text === '? n' && /open questions/i.test(i.label))).toBe(true);
    expect(markerLegend('trajectory').some((i) => i.text === '▲ ▼ =')).toBe(true);
    expect(markerLegend('severity').some((i) => i.text === '▲ ▼ =')).toBe(false);
  });
  it('fills the badge in the uncertainty layer and outlines it in the others', () => {
    expect(gapBadgeColors('uncertainty').background).toBe(INK_COLOR);
    expect(gapBadgeColors('severity').background).toBe('#ffffff');
    expect(gapBadgeColors('trajectory').background).toBe('#ffffff');
  });
});
