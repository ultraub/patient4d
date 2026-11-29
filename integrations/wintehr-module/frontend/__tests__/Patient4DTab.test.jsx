/**
 * Patient4D launcher tab: launch URL contract and the four UI states.
 * Runs inside WintEHR's vitest after scripts/sync-modules.py vendors the module.
 */

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';

vi.mock('../../sdk', () => ({ useFHIRResource: vi.fn() }));

import { useFHIRResource } from '../../sdk';
import Patient4DTab from '../Patient4DTab';
import { buildLaunchUrl } from '../launchUrl';

const health = (ok) => vi.fn().mockResolvedValue({ ok, json: async () => ({ status: 'ok' }) });

beforeEach(() => {
  useFHIRResource.mockReturnValue({ currentEncounter: { id: 'enc-9' } });
});
afterEach(() => {
  vi.unstubAllGlobals();
});

it('builds a relative, id-only launch URL', () => {
  expect(buildLaunchUrl('pat-1', 'enc-9')).toBe('/patient4d/?patient=pat-1&encounter=enc-9');
  expect(buildLaunchUrl('pat-1', undefined)).toBe('/patient4d/?patient=pat-1');
  expect(buildLaunchUrl('a b', null, 'http://localhost:5180/')).toBe('http://localhost:5180/?patient=a+b');
});

it('asks for a patient when there is none', () => {
  vi.stubGlobal('fetch', health(true));
  render(<Patient4DTab />);
  expect(screen.getByText('Pick a patient.')).toBeInTheDocument();
});

it('embeds Patient4D with the patient and encounter once it is reachable', async () => {
  vi.stubGlobal('fetch', health(true));
  render(<Patient4DTab patientId="pat-1" />);
  expect(screen.getByText(/Connecting to Patient4D/)).toBeInTheDocument();
  const frame = await screen.findByTitle('Patient4D');
  expect(frame).toHaveAttribute('src', '/patient4d/?patient=pat-1&encounter=enc-9');
  expect(fetch).toHaveBeenCalledWith('/patient4d/api/health', expect.anything());
});

it('explains what to do when Patient4D is not running, and does not render the frame', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('refused')));
  render(<Patient4DTab currentPatient={{ id: 'pat-1' }} />);
  await waitFor(() => expect(screen.getByText(/not reachable/)).toBeInTheDocument());
  expect(screen.queryByTitle('Patient4D')).not.toBeInTheDocument();
  expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument();
});

it('treats a non-Patient4D response on that path as unavailable', async () => {
  // e.g. the SPA fallback answering 200 with HTML because no proxy route exists
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => { throw new Error('not json'); } }));
  render(<Patient4DTab patientId="pat-1" />);
  await waitFor(() => expect(screen.getByText(/not reachable/)).toBeInTheDocument());
});
