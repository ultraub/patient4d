import { useEffect, useMemo } from 'react';
import { Alert, Box, Button, Chip, CircularProgress, Paper, Stack, Tooltip, Typography } from '@mui/material';
import { anatomy, type VisualCommand } from '@patient4d/contracts';
import { PatientAvatar } from '../avatar/PatientAvatar';
import { ClinicalPanel } from '../clinical/ClinicalPanel';
import { CopilotPanel } from '../copilot/CopilotPanel';
import { getDataSource } from '../data';
import { ImagingPanel } from '../imaging/ImagingPanel';
import { diffStates, useWorkspace } from '../state/workspaceStore';
import { TimelinePanel } from '../timeline/TimelinePanel';
import { EvidenceDialog } from './EvidenceDialog';

const SUGGESTIONS = ['Summarize the patient\'s current condition.', 'What does the latest imaging study contribute?', 'Why is this patient still hypoxic despite diuresis?'];
const POLL_MS = 5000;
const when = (iso: string) => new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

/**
 * The integrated workspace (workstream 5). It owns layout and wiring only:
 * each panel is one workstream's component, fed from the shared store and
 * talking back through callbacks. Replacing a panel means changing one import.
 *
 * It takes the launch context as props and knows nothing about routing, so the
 * same component is the standalone page and the WintEHR chart tab.
 */
export interface WorkspacePageProps {
  patient?: string | null;
  encounter?: string | null;
  /** CSS height of the workspace. A host that embeds it passes the space it has. */
  height?: string;
  /** True inside a host EHR's chart: the link back to the chart is redundant there. */
  embedded?: boolean;
}

export function WorkspacePage({ patient = null, encounter = null, height = '100vh', embedded = false }: WorkspacePageProps) {
  const ws = useWorkspace();
  const data = getDataSource();
  const { init, refresh } = ws;

  // A new launch context (different patient or encounter) restarts the workspace.
  useEffect(() => { void init({ patient, encounter }); }, [init, patient, encounter]);
  // Simple polling picks up evidence introduced elsewhere (another tab, a script). No sockets needed.
  useEffect(() => {
    const timer = window.setInterval(() => { if (document.visibilityState === 'visible') void refresh(); }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const lastCommand = useMemo(() => {
    const applied = ws.commandLog.filter((entry) => entry.status === 'applied');
    return (applied[applied.length - 1]?.command as VisualCommand | undefined) ?? null;
  }, [ws.commandLog]);
  const rejected = ws.commandLog.filter((entry) => entry.status === 'rejected').slice(-1)[0];
  const diff = useMemo(() => (ws.state && ws.compareState ? diffStates(ws.compareState, ws.state) : null), [ws.state, ws.compareState]);

  if (ws.status === 'error') {
    return (
      <Box component="div" sx={{ p: 4 }}>
        <Alert severity="error" action={<Button color="inherit" onClick={() => void init({ patient, encounter })}>Retry</Button>}>
          Patient4D could not load this patient. {ws.error}
        </Alert>
      </Box>
    );
  }
  if (!ws.state || !ws.context) {
    return <Stack alignItems="center" justifyContent="center" sx={{ height }}><CircularProgress /></Stack>;
  }

  const state = ws.state;
  const nextStep = ws.steps.find((step) => !step.released);
  const highlight = (anatomyIds: string[]) => ws.runCommands([{ id: `ui-${Date.now()}`, action: 'highlight_anatomy', anatomyIds }]);

  return (
    <Box component="div" sx={{ display: 'grid', height, gridTemplateRows: 'auto 1fr 132px', gridTemplateColumns: '300px minmax(0, 1fr) 380px', gap: 1, p: 1, bgcolor: 'background.default' }}>
      {/* Header */}
      <Paper variant="outlined" sx={{ gridColumn: '1 / -1', px: 1.5, py: 0.75 }}>
        <Stack direction="row" spacing={1.5} alignItems="center" flexWrap="wrap" rowGap={0.5}>
          <Typography variant="h6" sx={{ fontWeight: 700 }}>Patient4D</Typography>
          <Typography variant="subtitle1">{state.demographics.name}</Typography>
          <Typography variant="body2" color="text.secondary">
            {[state.demographics.ageYears != null ? `${state.demographics.ageYears} y` : null, state.demographics.sex, state.demographics.mrn].filter(Boolean).join(' · ')}
          </Typography>
          {state.encounterId && <Chip size="small" variant="outlined" label={`Encounter ${state.encounterId}`} />}
          {state.synthetic && <Chip size="small" color="warning" label="Synthetic patient" />}
          <Chip size="small" color={state.isHistorical ? 'warning' : 'default'} label={`${state.isHistorical ? 'Viewing as of' : 'As of'} ${when(state.asOf)}`} />
          <Tooltip title="Increases every time the derived patient state changes"><Chip size="small" variant="outlined" label={`State v${state.version}`} /></Tooltip>
          <Chip size="small" variant="outlined" label={data.kind === 'fixtures' ? 'Fixture mode (no backend)' : `Source: ${state.source ?? 'api'}`} />
          <Box component="div" sx={{ flex: 1 }} />
          {nextStep ? (
            <Button size="small" variant="contained" disabled={ws.busy} onClick={() => void ws.release(nextStep)}>
              {ws.busy ? 'Processing…' : `Introduce: ${nextStep.label}`}
            </Button>
          ) : ws.steps.length > 0 ? (
            <Chip size="small" label="All demo evidence introduced" />
          ) : null}
          {ws.steps.some((step) => step.released) && <Button size="small" onClick={() => void ws.resetDemo()}>Reset demo</Button>}
          {ws.context.returnUrl && !embedded && <Button size="small" href={ws.context.returnUrl} target="_top">Back to WintEHR chart</Button>}
        </Stack>
        {ws.notice && <Alert severity="warning" onClose={ws.dismissNotice} sx={{ mt: 0.5, py: 0 }}>{ws.notice}</Alert>}
        {rejected && <Alert severity="info" sx={{ mt: 0.5, py: 0 }}>A view command was ignored: {rejected.reason}</Alert>}
        {diff && (
          <Alert severity="info" sx={{ mt: 0.5, py: 0 }}>
            Changes since the comparison timepoint:{' '}
            {[
              ...diff.studies.map((s) => `new study ${s.description}`),
              ...diff.questions.map((q) => `“${q.question.question}” ${q.before?.replace('_', ' ')} → ${q.question.status.replace('_', ' ')}`),
              ...diff.organs.slice(0, 6).map((o) => `${anatomy.label(o.anatomyId)} ${o.from.severity} → ${o.to.severity}`),
            ].join('; ') || 'none'}
          </Alert>
        )}
      </Paper>

      {/* Left: clinical state */}
      <Paper variant="outlined" sx={{ minHeight: 0, overflow: 'hidden' }}>
        <ClinicalPanel patientState={state} selectedAnatomy={ws.view.selectedAnatomyId} onAnatomySelect={ws.selectAnatomy} onEvidenceSelect={ws.openEvidence} onHighlight={highlight} />
      </Paper>

      {/* Centre: avatar above imaging */}
      <Box component="div" sx={{ display: 'grid', gridTemplateRows: 'minmax(0, 3fr) minmax(0, 2fr)', gap: 1, minHeight: 0 }}>
        <Paper variant="outlined" sx={{ minHeight: 0, overflow: 'hidden' }}>
          <PatientAvatar
            patientState={state}
            selectedAnatomy={ws.view.selectedAnatomyId}
            visualLayer={ws.view.layer}
            highlightedAnatomy={ws.view.highlightedAnatomyIds}
            visualCommand={lastCommand}
            onAnatomySelect={ws.selectAnatomy}
            onEvidenceSelect={ws.openEvidence}
            onLayerChange={ws.setLayer}
            resolveAssetUrl={(relative) => data.fileUrl(relative)}
          />
        </Paper>
        <Paper variant="outlined" sx={{ minHeight: 0, overflow: 'hidden' }}>
          <ImagingPanel patientState={state} activeStudyId={ws.view.activeStudyId} onStudySelect={ws.openStudy} onEvidenceSelect={ws.openEvidence} onHighlight={highlight} resolveAssetUrl={(relative) => data.fileUrl(relative)} />
        </Paper>
      </Box>

      {/* Right: copilot */}
      <Paper variant="outlined" sx={{ minHeight: 0, overflow: 'hidden' }}>
        <CopilotPanel messages={ws.messages} currentVersion={ws.latestVersion} asking={ws.asking} suggestions={SUGGESTIONS} onAsk={(q) => void ws.ask(q)} onEvidenceSelect={ws.openEvidence} onRunCommands={ws.runCommands} />
      </Paper>

      {/* Bottom: timeline */}
      <Paper variant="outlined" sx={{ gridColumn: '1 / -1', minHeight: 0, overflow: 'hidden' }}>
        <TimelinePanel events={ws.timeline} timepoint={ws.view.timepoint} compareTimepoint={ws.view.compareTimepoint} onTimepointChange={(t, c) => void ws.setTimepoint(t, c)} onStudySelect={ws.openStudy} />
      </Paper>

      <EvidenceDialog state={state} evidenceIds={ws.view.activeEvidenceIds} chartUrl={ws.context.returnUrl} onClose={() => ws.openEvidence([])} onOpenStudy={ws.openStudy} />
    </Box>
  );
}
