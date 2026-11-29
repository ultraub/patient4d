/**
 * Patient4DTab: embeds the Patient4D workspace for the chart's patient.
 *
 * States: no patient / checking / unavailable (with what to start) / embedded.
 * The embedded app is a separate deployment; this tab passes it the patient
 * and encounter ids in the URL and nothing else.
 */

import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Box, Button, CircularProgress, Stack, Typography } from '@mui/material';
import { OpenInNew as OpenInNewIcon, Refresh as RefreshIcon } from '@mui/icons-material';
import { useFHIRResource } from '../sdk';
import { buildLaunchUrl, patient4dBase } from './launchUrl';

const Patient4DTab = ({ patientId, currentPatient }) => {
  const effectivePatientId = patientId || currentPatient?.id;
  const { currentEncounter } = useFHIRResource() || {};
  const [status, setStatus] = useState('checking'); // checking | ready | unavailable

  const check = useCallback(async () => {
    setStatus('checking');
    try {
      const response = await fetch(`${patient4dBase()}api/health`, { headers: { Accept: 'application/json' } });
      const body = response.ok ? await response.json() : null;
      setStatus(body?.status === 'ok' ? 'ready' : 'unavailable');
    } catch {
      setStatus('unavailable');
    }
  }, []);

  useEffect(() => {
    check();
  }, [check]);

  if (!effectivePatientId) {
    return <Alert severity="info" sx={{ m: 2 }}>Pick a patient.</Alert>;
  }
  const launchUrl = buildLaunchUrl(effectivePatientId, currentEncounter?.id);

  if (status === 'checking') {
    return (
      <Stack alignItems="center" sx={{ p: 4 }} spacing={1}>
        <CircularProgress size={24} />
        <Typography variant="body2" color="text.secondary">Connecting to Patient4D…</Typography>
      </Stack>
    );
  }
  if (status === 'unavailable') {
    return (
      <Alert
        severity="warning"
        sx={{ m: 2 }}
        action={<Button color="inherit" size="small" startIcon={<RefreshIcon />} onClick={check}>Retry</Button>}
      >
        Patient4D is not reachable at <code>{patient4dBase()}</code>. It is a separate application: start it
        (see the patient4d repository README) and retry.
      </Alert>
    );
  }
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 220px)', minHeight: 560 }}>
      <Stack direction="row" justifyContent="flex-end" sx={{ px: 1, py: 0.5 }}>
        <Button size="small" href={launchUrl} target="_blank" rel="noopener" endIcon={<OpenInNewIcon />}>
          Open in a new window
        </Button>
      </Stack>
      <Box
        component="iframe"
        key={launchUrl}
        src={launchUrl}
        title="Patient4D"
        sx={{ flex: 1, width: '100%', border: 0 }}
      />
    </Box>
  );
};

export default Patient4DTab;
