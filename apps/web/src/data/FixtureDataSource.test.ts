import { describe, expect, it } from 'vitest';
import { contractErrors } from '@patient4d/contracts';
import { DataError } from './DataSource';
import { FixtureDataSource } from './FixtureDataSource';

const PATIENT = 'p4d-hf-001';
const question = (state: { clinicalQuestions: { id: string; status: string }[] }, id: string) => state.clinicalQuestions.find((q) => q.id === id)!.status;

describe('FixtureDataSource: the whole demo with no backend', () => {
  it('introducing imaging changes the state, the open questions and the agent answer', async () => {
    const data = new FixtureDataSource();
    let state = await data.getState(PATIENT);
    expect(state.version).toBe(1);
    expect(question(state, 'q-lv-function')).toBe('unresolved');
    expect(state.organs['heart.left_ventricle'].assessment).toBe('not_assessed');

    const steps = await data.getSteps(PATIENT);
    expect(steps.map((s) => s.id)).toEqual(['img-cxr-1', 'img-echo-1', 'ev-diuresis-response', 'img-ct-1']);
    for (const step of steps) {
      const before = await data.ask({ patientId: PATIENT, patientStateVersion: state.version, question: 'Summarize' });
      expect((await data.release(PATIENT, step)).status).toBe('ingested');
      state = await data.getState(PATIENT);
      expect(contractErrors('PatientState', state)).toEqual([]);
      const after = await data.ask({ patientId: PATIENT, patientStateVersion: state.version, question: 'Summarize' });
      expect(after.patientStateVersion).toBe(before.patientStateVersion + 1);
    }
    expect(question(state, 'q-lv-function')).toBe('characterized');
    expect(question(state, 'q-hypoxemia')).toBe('partially_resolved');
    expect(state.organs.lung_right.geometry?.type).toBe('patient_specific');

    const answer = await data.ask({ patientId: PATIENT, patientStateVersion: 5, question: 'Why is this patient still hypoxic despite diuresis?' });
    expect(answer.mode).toBe('mock');
    expect(answer.visualCommands.some((c) => c.action === 'open_study' && c.studyId === 'img-ct-1')).toBe(true);
  });

  it('duplicate ingest is a no-op and stale questions are refused', async () => {
    const data = new FixtureDataSource();
    const [cxr] = await data.getSteps(PATIENT);
    await data.release(PATIENT, cxr);
    expect(await data.release(PATIENT, cxr)).toMatchObject({ status: 'duplicate', patientStateVersion: 2 });
    await expect(data.ask({ patientId: PATIENT, patientStateVersion: 1, question: 'Summarize' })).rejects.toMatchObject({ code: 'stale_state' });
  });

  it('a past timepoint shows only what was available then', async () => {
    const data = new FixtureDataSource();
    for (const step of await data.getSteps(PATIENT)) await data.release(PATIENT, step);
    const past = await data.getState(PATIENT, '2026-11-21T12:00:00Z');
    expect(past.isHistorical).toBe(true);
    expect(past.imagingStudies.map((s) => s.id)).toEqual(['img-cxr-1', 'img-echo-1']);
    const answer = await data.ask({ patientId: PATIENT, patientStateVersion: 5, question: 'Why is the patient hypoxic?', selectedTimepoint: '2026-11-21T12:00:00Z' });
    expect(answer.evidenceIds.some((id) => id.includes('img-ct-1'))).toBe(false);
  });

  it('unknown patients are reported, not guessed', async () => {
    await expect(new FixtureDataSource().getState('someone-else')).rejects.toBeInstanceOf(DataError);
  });
});

describe('FixtureDataSource: suggested questions', () => {
  it('returns scripted, contract-valid suggestions that follow the timepoint', async () => {
    const data = new FixtureDataSource();
    const first = await data.suggest({ patientId: PATIENT, patientStateVersion: 1 });
    expect(contractErrors('AgentSuggestions', first)).toEqual([]);
    expect(first.mode).toBe('mock');
    expect(first.questions.some((q) => q.category === 'imaging')).toBe(false);

    await data.release(PATIENT, (await data.getSteps(PATIENT))[0]);
    const second = await data.suggest({ patientId: PATIENT, patientStateVersion: 2 });
    expect(second.questions[0]?.category).toBe('imaging');
    expect(second.questions.length).toBeLessThanOrEqual(10);
  });

  it('frames the lead question for the clinician role and says which role it is for', async () => {
    const data = new FixtureDataSource();
    await data.release(PATIENT, (await data.getSteps(PATIENT))[0]);
    const ed = await data.suggest({ patientId: PATIENT, patientStateVersion: 2, role: 'emergency' });
    expect(contractErrors('AgentSuggestions', ed)).toEqual([]);
    expect(ed.role).toBe('emergency');
    expect(ed.questions[0]?.question).toBe('What here is most urgent, and what diagnosis must not be missed?');
    const none = await data.suggest({ patientId: PATIENT, patientStateVersion: 2 });
    expect(none.role).toBeUndefined();
  });
});
