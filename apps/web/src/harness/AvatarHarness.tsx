import { useState } from 'react';
import { Alert, Button, Chip, Stack, Typography } from '@mui/material';
import type { VisualLayer } from '@patient4d/contracts';
import { AvatarControls, type AvatarMode } from '../avatar/AvatarControls';
import { PatientAvatar } from '../avatar/PatientAvatar';
import { initialView, runCommands, type CommandLogEntry } from '../state/visualCommands';
import { INVALID_COMMANDS, STATE_FIXTURES, VALID_COMMANDS } from './fixtures';
import { HarnessShell } from './HarnessShell';

/** Workstream 3: the avatar driven only by fixtures and example commands. */
export function AvatarHarness() {
  const [fixtureId, setFixtureId] = useState(STATE_FIXTURES[4].id);
  const [view, setView] = useState(initialView);
  const [log, setLog] = useState<CommandLogEntry[]>([]);
  const [evidence, setEvidence] = useState<string[]>([]);
  const [mode, setMode] = useState<AvatarMode>('avatar');
  const state = STATE_FIXTURES.find((f) => f.id === fixtureId)!.state;
  const send = (command: unknown) => {
    // A fresh copy per send, so repeating a command (e.g. focus_anatomy after panning away) reaches the avatar again.
    // A deep copy: the avatar stores command.anatomyIds as state, and a shallow copy would hand it the same array.
    const fresh = structuredClone(command);
    const result = runCommands(view, [fresh], state);
    setView(result.view);
    setLog((previous) => [...result.log, ...previous].slice(0, 8));
  };
  const last = log.find((entry) => entry.status === 'applied');
  return (
    <HarnessShell
      title="Avatar"
      fixtureId={fixtureId}
      onFixtureChange={(id) => { setFixtureId(id); setView(initialView); }}
      controls={
        <Stack spacing={0.5}>
          <Stack direction="row" spacing={0.5} flexWrap="wrap" rowGap={0.5} alignItems="center">
            <Typography variant="caption">Valid commands:</Typography>
            {VALID_COMMANDS.map((c) => <Button key={c.id} size="small" variant="outlined" onClick={() => send(c)}>{c.action}</Button>)}
          </Stack>
          <Stack direction="row" spacing={0.5} flexWrap="wrap" rowGap={0.5} alignItems="center">
            <Typography variant="caption">Invalid commands (must be rejected):</Typography>
            {INVALID_COMMANDS.map((c) => <Button key={c.reason} size="small" color="error" variant="outlined" onClick={() => send(c.command)}>{c.reason}</Button>)}
          </Stack>
          {log[0] && <Alert severity={log[0].status === 'applied' ? 'success' : 'error'} sx={{ py: 0 }}>{log[0].status}: {JSON.stringify(log[0].command)} {log[0].reason ?? ''}</Alert>}
          <Stack direction="row" spacing={0.5} alignItems="center">
            <Typography variant="caption">View state:</Typography>
            <Chip size="small" label={`layer ${view.layer}`} />
            <Chip size="small" label={`selected ${view.selectedAnatomyId ?? 'none'}`} />
            <Chip size="small" label={`study ${view.activeStudyId ?? 'none'}`} />
            <Chip size="small" label={`onEvidenceSelect: ${evidence.join(', ') || 'none'}`} />
          </Stack>
        </Stack>
      }
    >
      <div style={{ display: 'flex', height: '100%', minHeight: 0 }}>
      <div style={{ width: 300, flexShrink: 0, display: 'flex', flexDirection: 'column', minHeight: 0, borderRight: '1px solid rgba(0,0,0,0.12)' }}>
        <AvatarControls
          patientState={state}
          mode={mode}
          onModeChange={setMode}
          visualLayer={view.layer}
          onLayerChange={(layer: VisualLayer) => setView({ ...view, layer })}
          selectedAnatomy={view.selectedAnatomyId}
          highlightedAnatomy={view.highlightedAnatomyIds}
          onAnatomySelect={(id) => setView({ ...view, selectedAnatomyId: id })}
        />
      </div>
      <div style={{ flex: 1, minWidth: 0, minHeight: 0 }}>
      <PatientAvatar
        patientState={state}
        selectedAnatomy={view.selectedAnatomyId}
        visualLayer={view.layer}
        mode={mode}
        onModeChange={setMode}
        highlightedAnatomy={view.highlightedAnatomyIds}
        visualCommand={(last?.command as never) ?? null}
        onAnatomySelect={(id) => setView({ ...view, selectedAnatomyId: id })}
        onEvidenceSelect={setEvidence}
        resolveAssetUrl={(relative) => `${import.meta.env.BASE_URL}${relative}`}
      />
      </div>
      </div>
    </HarnessShell>
  );
}
