import { useState } from 'react';
import { Box, Chip, MenuItem, Stack, TextField, Typography } from '@mui/material';
import { ClinicalPanel } from '../clinical/ClinicalPanel';
import { CopilotPanel, type CopilotMessage } from '../copilot/CopilotPanel';
import { ImagingPanel } from '../imaging/ImagingPanel';
import { AGENT_FIXTURES, STATE_FIXTURES } from './fixtures';
import { HarnessShell } from './HarnessShell';

const Events = ({ events }: { events: string[] }) => (
  <Stack direction="row" spacing={0.5} alignItems="center" flexWrap="wrap">
    <Typography variant="caption">Last callbacks:</Typography>
    {events.length === 0 && <Typography variant="caption" color="text.secondary">none yet</Typography>}
    {events.map((event, index) => <Chip key={index} size="small" label={event} />)}
  </Stack>
);

function useEvents() {
  const [events, setEvents] = useState<string[]>([]);
  return { events, log: (event: string) => setEvents((previous) => [event, ...previous].slice(0, 4)) };
}

/** Workstream 2: the clinical panel against any state fixture. */
export function ClinicalHarness() {
  const [fixtureId, setFixtureId] = useState(STATE_FIXTURES[0].id);
  const [selected, setSelected] = useState<string | null>(null);
  const { events, log } = useEvents();
  const state = STATE_FIXTURES.find((f) => f.id === fixtureId)!.state;
  return (
    <HarnessShell title="Clinical state" fixtureId={fixtureId} onFixtureChange={setFixtureId} controls={<Events events={events} />}>
      <Box component="div" sx={{ display: 'grid', gridTemplateColumns: '340px 1fr', height: '100%' }}>
        <Box component="div" sx={{ borderRight: 1, borderColor: 'divider', minHeight: 0 }}>
          <ClinicalPanel patientState={state} selectedAnatomy={selected} onAnatomySelect={(id) => { setSelected(id); log(`select ${id}`); }} onEvidenceSelect={(ids) => log(`evidence ${ids.join(',')}`)} onHighlight={(ids) => log(`highlight ${ids.join(',')}`)} />
        </Box>
        <Box component="pre" sx={{ m: 0, p: 2, overflow: 'auto', fontSize: 12 }}>{JSON.stringify({ version: state.version, asOf: state.asOf, organs: state.organs, clinicalQuestions: state.clinicalQuestions }, null, 2)}</Box>
      </Box>
    </HarnessShell>
  );
}

/** Workstream 4: the imaging panel against any state fixture, including the failure scenarios. */
export function ImagingHarness() {
  const [fixtureId, setFixtureId] = useState(STATE_FIXTURES[4].id);
  const [study, setStudy] = useState<string | null>('img-ct-1');
  const { events, log } = useEvents();
  const state = STATE_FIXTURES.find((f) => f.id === fixtureId)!.state;
  return (
    <HarnessShell title="Imaging" fixtureId={fixtureId} onFixtureChange={setFixtureId} controls={<Events events={events} />}>
      <ImagingPanel patientState={state} activeStudyId={study} onStudySelect={setStudy} onEvidenceSelect={(ids) => log(`evidence ${ids.join(',')}`)} onHighlight={(ids) => log(`highlight ${ids.join(',')}`)} resolveAssetUrl={(relative) => `${import.meta.env.BASE_URL}${relative}`} />
    </HarnessShell>
  );
}

/** Workstream 1: render any committed agent response; toggle staleness to see how the UI treats an outdated answer. */
export function CopilotHarness() {
  const [file, setFile] = useState(AGENT_FIXTURES[AGENT_FIXTURES.length - 3].file);
  const [currentVersion, setCurrentVersion] = useState<number | null>(null);
  const { events, log } = useEvents();
  const fixture = AGENT_FIXTURES.find((f) => f.file === file)!;
  const messages: CopilotMessage[] = [
    { id: 'q', role: 'clinician', text: fixture.question, version: fixture.response.patientStateVersion },
    { id: 'a', role: 'agent', text: fixture.response.assessment, response: fixture.response, version: fixture.response.patientStateVersion },
  ];
  return (
    <HarnessShell
      title="Copilot"
      controls={
        <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" rowGap={1}>
          <TextField select size="small" label="Agent response fixture" value={file} onChange={(e) => { setFile(e.target.value); setCurrentVersion(null); }} sx={{ minWidth: 280 }}>
            {AGENT_FIXTURES.map((f) => <MenuItem key={f.file} value={f.file}>{f.file}</MenuItem>)}
          </TextField>
          <Chip label={currentVersion ? 'State has moved on (answer is stale)' : 'Simulate newer patient state'} color={currentVersion ? 'warning' : 'default'} onClick={() => setCurrentVersion(currentVersion ? null : fixture.response.patientStateVersion + 1)} />
          <Events events={events} />
        </Stack>
      }
    >
      <Box component="div" sx={{ maxWidth: 460, height: '100%', borderRight: 1, borderColor: 'divider' }}>
        <CopilotPanel messages={messages} currentVersion={currentVersion ?? fixture.response.patientStateVersion} asking={false} onAsk={(q) => log(`ask "${q}"`)} onEvidenceSelect={(ids) => log(`evidence ${ids.join(',')}`)} onRunCommands={(commands) => log(`run ${commands.length} command(s)`)} />
      </Box>
    </HarnessShell>
  );
}
