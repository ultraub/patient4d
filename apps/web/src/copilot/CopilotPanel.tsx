import { useEffect, useRef, useState } from 'react';
import { Alert, Box, Button, Chip, CircularProgress, Collapse, Paper, Stack, TextField, Typography, alpha } from '@mui/material';
import type { AgentClaim, AgentResponse, FhirSource, VisualCommand } from '@patient4d/contracts';
import { useWorkspace } from '../state/workspaceStore';
import { suggestionChips } from './followUps';
import { citedStudies, commandLabel, labelContext } from './viewActions';
import { RolePicker } from './RolePicker';
import { SuggestedQuestions } from './SuggestedQuestions';

export interface CopilotMessage {
  id: string;
  role: 'clinician' | 'agent' | 'system';
  text: string;
  /** Streamed answers: the model's thinking summary and its steps; `pending` while the answer is forming. */
  thinking?: string;
  steps?: string[];
  pending?: boolean;
  response?: AgentResponse;
  version: number;
}

export interface CopilotPanelProps {
  messages: CopilotMessage[];
  /** Version of the newest patient state. Answers produced against an older version are marked stale. */
  currentVersion: number;
  asking: boolean;
  disabled?: boolean;
  suggestions?: string[];
  onAsk: (question: string) => void;
  onEvidenceSelect: (evidenceIds: string[]) => void;
  onRunCommands: (commands: unknown[]) => void;
}

const CERTAINTY: Record<AgentClaim['certainty'], { label: string; color: 'success' | 'warning' | 'default' }> = {
  established: { label: 'Established', color: 'success' },
  plausible: { label: 'Plausible', color: 'warning' },
  speculative: { label: 'Speculative', color: 'default' },
};

/** Which FHIR resources behind this answer were read or checked in the EHR while answering. */
function FhirSources({ sources }: { sources: FhirSource[] }) {
  const where = sources[0].source === 'wintehr' ? 'WintEHR FHIR server' : 'local FHIR bundle (fixture mode)';
  const checkable = sources.filter((s) => s.status !== 'not_checked');
  const found = checkable.filter((s) => s.status === 'found').length;
  const read = sources.filter((s) => s.readByAgent && s.status === 'found');
  const problem = checkable.some((s) => s.status !== 'found');
  return (
    <Box component="div" sx={{ borderLeft: 2, borderColor: problem ? 'warning.main' : 'success.main', pl: 1 }}>
      <Typography variant="caption" display="block">
        Sources checked in the {where}: {found} of {checkable.length} found.
      </Typography>
      {read.length > 0 && (
        <Typography variant="caption" display="block" color="text.secondary">
          Read in full: {read.map((s) => `${s.resourceType}/${s.resourceId}`).join(', ')}
        </Typography>
      )}
      {problem && (
        <Typography variant="caption" display="block" color="warning.main">
          Not confirmed: {checkable.filter((s) => s.status !== 'found').map((s) => `${s.resourceType}/${s.resourceId} (${s.status.replace('_', ' ')})`).join(', ')}
        </Typography>
      )}
    </Box>
  );
}

/**
 * The model's thinking, as it happens. While the answer is forming it is open and updates live (the thinking
 * summary and each step the agent takes); once the answer arrives it folds into a "Reasoning" toggle above it.
 */
function Thinking({ thinking, steps, live }: { thinking: string; steps: string[]; live: boolean }) {
  const [open, setOpen] = useState(live);
  const body = useRef<HTMLDivElement>(null);
  useEffect(() => { setOpen(live); }, [live]);
  useEffect(() => { if (live && body.current) body.current.scrollTop = body.current.scrollHeight; }, [thinking, steps.length, live]);
  return (
    <Box component="div" sx={{ mb: live ? 0 : 1 }}>
      <Stack direction="row" spacing={0.75} alignItems="center">
        {live && <CircularProgress size={12} />}
        <Button size="small" onClick={() => setOpen((o) => !o)} sx={{ textTransform: 'none', px: 0.5, minWidth: 0, color: 'text.secondary' }} aria-expanded={open}>
          {live ? 'Thinking…' : `Reasoning${steps.length ? ` · ${steps.length} step${steps.length === 1 ? '' : 's'}` : ''}`} {open ? '▾' : '▸'}
        </Button>
      </Stack>
      <Collapse in={open}>
        <Box component="div" ref={body} sx={{ maxHeight: 180, overflow: 'auto', borderLeft: 2, borderColor: 'divider', pl: 1, py: 0.25 }}>
          {thinking && <Typography variant="caption" color="text.secondary" sx={{ whiteSpace: 'pre-wrap', fontStyle: 'italic', display: 'block', mb: steps.length ? 0.5 : 0 }}>{thinking}</Typography>}
          {steps.map((step, index) => (
            <Typography key={index} variant="caption" display="block" color="text.secondary">
              {live && index === steps.length - 1 ? '…' : '✓'} {step}
            </Typography>
          ))}
          {live && !thinking && steps.length === 0 && <Typography variant="caption" color="text.secondary">Reading the record…</Typography>}
        </Box>
      </Collapse>
    </Box>
  );
}

/** One button per view action, labelled with what it shows, plus "Show all". They only change the screen. */
function ViewActions({ commands, stale, onRunCommands }: { commands: VisualCommand[]; stale: boolean } & Pick<CopilotPanelProps, 'onRunCommands'>) {
  const state = useWorkspace((s) => s.state);
  const ctx = labelContext(state);
  return (
    <Box component="div">
      <Typography variant="overline">Show in view</Typography>
      <Stack direction="row" spacing={0.5} flexWrap="wrap" rowGap={0.5}>
        {commands.map((command) => (
          <Button key={command.id} size="small" variant="outlined" disabled={stale} onClick={() => onRunCommands([command])} sx={{ textTransform: 'none' }}>
            {commandLabel(command, ctx)}
          </Button>
        ))}
        {commands.length > 1 && (
          <Button size="small" disabled={stale} onClick={() => onRunCommands(commands)} sx={{ textTransform: 'none' }}>Show all</Button>
        )}
      </Stack>
    </Box>
  );
}

function Answer({ response, stale, onEvidenceSelect, onRunCommands }: { response: AgentResponse; stale: boolean } & Pick<CopilotPanelProps, 'onEvidenceSelect' | 'onRunCommands'>) {
  const state = useWorkspace((s) => s.state);
  return (
    <Stack spacing={0.75}>
      {response.mode === 'mock' && <Chip size="small" color="warning" variant="outlined" label="Scripted mock answer, not an AI model" sx={{ alignSelf: 'flex-start' }} />}
      {stale && <Alert severity="warning" sx={{ py: 0 }}>The record has changed since this answer (it used version {response.patientStateVersion}). Ask again for an updated assessment.</Alert>}
      {response.warnings?.map((warning) => <Alert key={warning} severity="info" sx={{ py: 0 }}>{warning}</Alert>)}
      <Typography variant="body2" sx={{ lineHeight: 1.6 }}>{response.assessment}</Typography>
      {response.claims.map((claim, index) => (
        <Stack key={index} direction="row" spacing={0.75} alignItems="flex-start">
          <Chip size="small" color={CERTAINTY[claim.certainty].color} label={CERTAINTY[claim.certainty].label} sx={{ minWidth: 88 }} />
          <Typography variant="caption" sx={{ flex: 1 }}>{claim.text}</Typography>
          {!stale && citedStudies(claim.evidenceIds, state).map((study) => (
            <Chip key={study.id} size="small" variant="outlined" color="primary" label={`Open ${study.description.split(',')[0].toLowerCase()}`} onClick={() => onRunCommands([{ id: `vc-claim-${study.id}`, action: 'open_study', studyId: study.id }])} />
          ))}
          {claim.evidenceIds.length > 0 && <Chip size="small" variant="outlined" label="Source" onClick={() => onEvidenceSelect(claim.evidenceIds)} />}
        </Stack>
      ))}
      {response.visualCommands.length > 0 && <ViewActions commands={response.visualCommands} stale={stale} onRunCommands={onRunCommands} />}
      {response.fhirSources && response.fhirSources.length > 0 && <FhirSources sources={response.fhirSources} />}
      {response.suggestedActions.length > 0 && (
        <Box component="div">
          <Typography variant="overline">For clinician review</Typography>
          {response.suggestedActions.map((action) => (
            <Paper key={action.id} variant="outlined" sx={{ px: 1.25, py: 1, mb: 0.75, boxShadow: 'none', borderLeft: 3, borderLeftColor: 'primary.main' }}>
              <Typography variant="body2" sx={{ fontWeight: 600 }}>{action.action}</Typography>
              <Typography variant="caption" display="block">{action.rationale}</Typography>
              {action.expectedInformationGain && <Typography variant="caption" color="text.secondary">Would clarify: {action.expectedInformationGain}</Typography>}
            </Paper>
          ))}
          <Typography variant="caption" color="text.secondary">Suggestions only. Nothing is ordered from here.</Typography>
        </Box>
      )}

    </Stack>
  );
}

/** Right panel: the copilot conversation. Placeholder UI for workstream 1; it renders AgentResponse and nothing else. */
export function CopilotPanel({ messages, currentVersion, asking, disabled, suggestions = [], onAsk, onEvidenceSelect, onRunCommands }: CopilotPanelProps) {
  const [draft, setDraft] = useState('');
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView?.({ block: 'end' }); }, [messages.length, asking]);
  const submit = (text: string) => {
    const question = text.trim();
    if (!question || asking || disabled) return;
    onAsk(question);
    setDraft('');
  };
  const { chips, followUps } = suggestionChips(messages, currentVersion, suggestions);
  return (
    <Box component="div" sx={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
      <Box component="div" sx={{ flex: 1, overflow: 'auto', p: 2 }}>
        {messages.length === 0 && (
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>Ask about this patient. Answers cite the record and separate what is established from what is plausible.</Typography>
        )}
        <RolePicker />
        <SuggestedQuestions collapsed={messages.length > 0} />
        <Stack spacing={1.25}>
          {messages.map((message) => (
            <Paper key={message.id} variant="outlined" sx={{ px: 1.5, py: 1.25, borderRadius: 2.5, boxShadow: 'none', alignSelf: message.role === 'clinician' ? 'flex-end' : 'stretch', bgcolor: message.role === 'clinician' ? (t) => alpha(t.palette.primary.main, t.palette.mode === 'dark' ? 0.18 : 0.08) : 'background.paper', borderColor: message.role === 'clinician' ? 'transparent' : 'divider', borderBottomRightRadius: message.role === 'clinician' ? 6 : undefined, maxWidth: message.role === 'clinician' ? '90%' : '100%' }}>
              {(message.pending || message.thinking || message.steps?.length) && (
                <Thinking thinking={message.thinking ?? ''} steps={message.steps ?? []} live={Boolean(message.pending)} />
              )}
              {message.pending ? null : message.response ? (
                <Answer response={message.response} stale={message.version < currentVersion} onEvidenceSelect={onEvidenceSelect} onRunCommands={onRunCommands} />
              ) : (
                <Typography variant="body2" color={message.role === 'system' ? 'warning.main' : 'text.primary'}>{message.text}</Typography>
              )}
            </Paper>
          ))}
          {asking && !messages.some((m) => m.pending) && <Stack direction="row" spacing={1} alignItems="center"><CircularProgress size={16} /><Typography variant="caption">Reviewing the record…</Typography></Stack>}
        </Stack>
        <div ref={end} />
      </Box>
      <Stack spacing={1} sx={{ p: 1.5, borderTop: 1, borderColor: 'divider' }}>
        {followUps && <Typography variant="caption" color="text.secondary">Suggested follow-ups</Typography>}
        <Stack direction="row" spacing={0.5} flexWrap="wrap" rowGap={0.5}>
          {chips.map((s) => <Chip key={s} size="small" variant="outlined" label={s} onClick={() => submit(s)} disabled={asking || disabled} />)}
        </Stack>
        <Stack direction="row" spacing={1} component="form" onSubmit={(e) => { e.preventDefault(); submit(draft); }}>
          <TextField size="small" fullWidth placeholder="Ask about this patient" value={draft} onChange={(e) => setDraft(e.target.value)} disabled={disabled} inputProps={{ 'aria-label': 'question for the copilot', maxLength: 4000 }} />
          <Button type="submit" variant="contained" disabled={!draft.trim() || asking || disabled}>Ask</Button>
        </Stack>
      </Stack>
    </Box>
  );
}
