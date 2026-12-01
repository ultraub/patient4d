/**
 * Patient4D tab inside WintEHR: renders the real workspace (not a mock of it)
 * against a stubbed API, in WintEHR's Vitest after scripts/sync-modules.py
 * composes the module. The 3D canvas is replaced: jsdom has no WebGL.
 */

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';

vi.mock('../../sdk', () => ({ useFHIRResource: vi.fn() }));
vi.mock('@react-three/fiber', async (importOriginal) => ({
  ...(await importOriginal()),
  Canvas: () => <div data-testid="canvas" />,
}));

import { useFHIRResource } from '../../sdk';
import Patient4DTab, { patient4dApiBase } from '../Patient4DTab';

const organ = (id) => ({ anatomyId: id, severity: 'unknown', trajectory: 'unknown', assessment: 'not_assessed', findingIds: [], unresolvedQuestionIds: [] });
const STATE = {
  schemaVersion: '0.1.0', patientId: 'pat-1', asOf: '2026-11-20T10:00:00Z', version: 1, source: 'wintehr',
  demographics: { name: 'Test Patient', sex: 'female', ageYears: 50 },
  observations: [], findings: [], problems: [], imagingStudies: [], clinicalQuestions: [], interventions: [], timeline: [], evidence: [],
  organs: Object.fromEntries(['heart', 'lung_left', 'lung_right'].map((id) => [id, organ(id)])),
};

const stubApi = (handlers) =>
  vi.stubGlobal('fetch', vi.fn(async (url) => {
    const path = String(url).replace(patient4dApiBase(), '').split('?')[0];
    const match = Object.entries(handlers).find(([prefix]) => path.startsWith(prefix));
    if (!match) return { ok: false, status: 404, json: async () => ({ error: { code: 'internal', message: `no stub for ${path}` } }) };
    const [, body] = match;
    return body instanceof Error
      ? { ok: false, status: 502, json: async () => ({ error: { code: 'ehr_unavailable', message: body.message } }) }
      : { ok: true, status: 200, json: async () => body };
  }));

beforeEach(() => {
  useFHIRResource.mockReturnValue({ currentEncounter: { id: 'enc-9' } });
});
afterEach(() => {
  vi.unstubAllGlobals();
});

it('talks to the WintEHR origin by default', () => {
  expect(patient4dApiBase()).toBe('/api/patient4d');
});

it('asks for a patient when there is none', () => {
  stubApi({});
  render(<Patient4DTab />);
  expect(screen.getByText('Pick a patient.')).toBeInTheDocument();
});

it('renders the workspace for the chart patient and encounter', async () => {
  stubApi({
    '/context': { patientId: 'pat-1', encounterId: 'enc-9', source: 'wintehr' },
    '/patients/pat-1/state': STATE,
    '/demo/steps': [],
  });
  render(<Patient4DTab patientId="pat-1" />);
  // Patient identity is WintEHR's banner, not repeated in the workspace.
  expect(await screen.findByText(/No clinical questions have been derived/)).toBeInTheDocument();
  expect(screen.queryByText('Test Patient')).not.toBeInTheDocument();
  expect(screen.getByText(/No imaging is available/)).toBeInTheDocument();
  const contextCall = fetch.mock.calls.map(([url]) => String(url)).find((url) => url.includes('/context'));
  expect(contextCall).toBe('/api/patient4d/context?patient=pat-1&encounter=enc-9');
  // Inside the chart there is no "back to chart" link.
  expect(screen.queryByText(/Back to WintEHR chart/)).not.toBeInTheDocument();
});

it('shows the failure and a retry when the Patient4D API cannot be reached', async () => {
  stubApi({ '/context': new Error('Patient4D API is not reachable') });
  render(<Patient4DTab currentPatient={{ id: 'pat-1' }} />);
  await waitFor(() => expect(screen.getByText(/could not load this patient/)).toBeInTheDocument());
  expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument();
});
