/**
 * Patient4DTab: the Patient4D workspace as a native WintEHR chart tab.
 *
 * The workspace is rendered in WintEHR's own React tree and theme. Its data
 * comes from the module's backend half at /api/patient4d (a thin proxy to
 * the Patient4D API), so the browser only ever talks to the WintEHR origin.
 */

import React from 'react';
import { Alert } from '@mui/material';
import { useFHIRResource } from '../sdk';
import { WorkspacePage } from './app/workspace/WorkspacePage';
import { setDataSource } from './app/data';
import { ApiDataSource } from './app/data/ApiDataSource';

// Relative by default (host-agnostic). REACT_APP_PATIENT4D_API_URL points a
// build straight at a Patient4D API instead, e.g. for a frontend-only setup.
export const patient4dApiBase = () =>
  (import.meta.env.REACT_APP_PATIENT4D_API_URL || '/api/patient4d').replace(/\/$/, '');

setDataSource(new ApiDataSource(patient4dApiBase()));

const Patient4DTab = ({ patientId, currentPatient }) => {
  const effectivePatientId = patientId || currentPatient?.id;
  const { currentEncounter } = useFHIRResource() || {};

  if (!effectivePatientId) {
    return <Alert severity="info" sx={{ m: 2 }}>Pick a patient.</Alert>;
  }
  // Loading, error (with retry) and empty states are the workspace's own.
  return (
    <WorkspacePage
      patient={effectivePatientId}
      encounter={currentEncounter?.id ?? null}
      // WintEHR's chart scrolls at natural height under a sticky patient header
      // and tab bar, so "100%" has nothing to resolve against. Fill the visible
      // area below the tab bar instead, so nothing is cut off at the bottom.
      height="fill"
      embedded
    />
  );
};

export default Patient4DTab;
