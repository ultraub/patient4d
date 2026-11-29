import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { anatomy, contractErrors, validateVisualCommand, type PatientState } from './index';

const fixtures = fileURLToPath(new URL('../../../fixtures/', import.meta.url));
const load = <T,>(relative: string): T => JSON.parse(readFileSync(`${fixtures}${relative}`, 'utf8'));
const stage5 = load<PatientState>('patient-states/stage-5-chest-ct.json');

describe('fixtures conform to the shared schema (same file Python validates against)', () => {
  it.each(readdirSync(`${fixtures}patient-states`).filter((f) => f.startsWith('stage-')))('PatientState %s', (file) => {
    expect(contractErrors('PatientState', load(`patient-states/${file}`))).toEqual([]);
  });
  it.each(readdirSync(`${fixtures}agent-responses`).filter((f) => f.startsWith('stage-')))('AgentResponse %s', (file) => {
    expect(contractErrors('AgentResponse', load(`agent-responses/${file}`))).toEqual([]);
  });
  it.each(readdirSync(`${fixtures}imaging`))('ImagingEvidenceBundle %s', (file) => {
    expect(contractErrors('ImagingEvidenceBundle', load(`imaging/${file}`))).toEqual([]);
  });
  it('rejects a state that drops a required field', () => {
    const { evidence: _evidence, ...broken } = stage5;
    expect(contractErrors('PatientState', broken)).not.toEqual([]);
  });
});

describe('anatomy registry', () => {
  it('every organ key in a state is a registry id', () => {
    expect(Object.keys(stage5.organs).every(anatomy.has)).toBe(true);
    expect(anatomy.label('heart.left_ventricle')).toBe('Left ventricle');
    expect(anatomy.children('heart')).toContain('heart.mitral_valve');
  });
});

describe('validateVisualCommand', () => {
  it('accepts every documented example', () => {
    for (const command of load<unknown[]>('visual-commands/valid.json')) {
      expect(validateVisualCommand(command, stage5)).toEqual({ ok: true, errors: [] });
    }
  });
  it('rejects every invalid example with a reason', () => {
    for (const { command, reason } of load<{ command: unknown; reason: string }[]>('errors/invalid-visual-commands.json')) {
      const check = validateVisualCommand(command, stage5);
      expect(check.ok, reason).toBe(false);
      expect(check.errors.length, reason).toBeGreaterThan(0);
    }
  });
  it('rejects a study that is not in the state being displayed', () => {
    const stage1 = load<PatientState>('patient-states/stage-1-presentation.json');
    expect(validateVisualCommand({ id: 'x', action: 'open_study', studyId: 'img-ct-1' }, stage1).ok).toBe(false);
  });
});
