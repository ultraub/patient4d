import { useEffect, useRef, useState } from 'react';
import { Alert, Box, Button, Chip, CircularProgress, Paper, Stack, TextField, Typography, alpha } from '@mui/material';
import type { AgentClaim, AgentResponse } from '@patient4d/contracts';

export interface CopilotMessage {
  id: string;
  role: 'clinician' | 'agent' | 'system';
  text: string;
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

function Answer({ response, stale, onEvidenceSelect, onRunCommands }: { response: AgentResponse; stale: boolean } & Pick<CopilotPanelProps, 'onEvidenceSelect' | 'onRunCommands'>) {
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
          {claim.evidenceIds.length > 0 && <Chip size="small" variant="outlined" label="Source" onClick={() => onEvidenceSelect(claim.evidenceIds)} />}
        </Stack>
      ))}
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
      {response.visualCommands.length > 0 && (
        <Button size="small" variant="outlined" disabled={stale} onClick={() => onRunCommands(response.visualCommands)} sx={{ alignSelf: 'flex-start' }}>
          Show in view ({response.visualCommands.length})
        </Button>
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
  return (
    <Box component="div" sx={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
      <Box component="div" sx={{ flex: 1, overflow: 'auto', p: 2 }}>
        {messages.length === 0 && (
          <Typography variant="body2" color="text.secondary">Ask about this patient. Answers cite the record and separate what is established from what is plausible.</Typography>
        )}
        <Stack spacing={1.25}>
          {messages.map((message) => (
            <Paper key={message.id} variant="outlined" sx={{ px: 1.5, py: 1.25, borderRadius: 2.5, boxShadow: 'none', alignSelf: message.role === 'clinician' ? 'flex-end' : 'stretch', bgcolor: message.role === 'clinician' ? (t) => alpha(t.palette.primary.main, t.palette.mode === 'dark' ? 0.18 : 0.08) : 'background.paper', borderColor: message.role === 'clinician' ? 'transparent' : 'divider', borderBottomRightRadius: message.role === 'clinician' ? 6 : undefined, maxWidth: message.role === 'clinician' ? '90%' : '100%' }}>
              {message.response ? (
                <Answer response={message.response} stale={message.version < currentVersion} onEvidenceSelect={onEvidenceSelect} onRunCommands={onRunCommands} />
              ) : (
                <Typography variant="body2" color={message.role === 'system' ? 'warning.main' : 'text.primary'}>{message.text}</Typography>
              )}
            </Paper>
          ))}
          {asking && <Stack direction="row" spacing={1} alignItems="center"><CircularProgress size={16} /><Typography variant="caption">Reviewing the record…</Typography></Stack>}
        </Stack>
        <div ref={end} />
      </Box>
      <Stack spacing={1} sx={{ p: 1.5, borderTop: 1, borderColor: 'divider' }}>
        <Stack direction="row" spacing={0.5} flexWrap="wrap" rowGap={0.5}>
          {suggestions.map((s) => <Chip key={s} size="small" variant="outlined" label={s} onClick={() => submit(s)} disabled={asking || disabled} />)}
        </Stack>
        <Stack direction="row" spacing={1} component="form" onSubmit={(e) => { e.preventDefault(); submit(draft); }}>
          <TextField size="small" fullWidth placeholder="Ask about this patient" value={draft} onChange={(e) => setDraft(e.target.value)} disabled={disabled} inputProps={{ 'aria-label': 'question for the copilot', maxLength: 4000 }} />
          <Button type="submit" variant="contained" disabled={!draft.trim() || asking || disabled}>Ask</Button>
        </Stack>
      </Stack>
    </Box>
  );
}
