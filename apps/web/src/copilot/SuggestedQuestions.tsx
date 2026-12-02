import { useEffect, useRef, useState } from 'react';
import { Alert, Box, Button, Chip, CircularProgress, Collapse, Link, Paper, Stack, Tooltip, Typography } from '@mui/material';
import ExpandLessIcon from '@mui/icons-material/ExpandLess';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import type { AgentSuggestions, ClinicianRole, SuggestedQuestion } from '@patient4d/contracts';
import { getDataSource } from '../data';
import { useWorkspace } from '../state/workspaceStore';
import { roleLabel } from './roles';

/** What kind of concern a question is: the tag label, and what it means (shown on hover). */
const CATEGORY: Record<SuggestedQuestion['category'], { label: string; meaning: string }> = {
  conflicting_data: { label: 'Conflicting data', meaning: 'Findings or results that don’t fit together, or a trend going against the expected course.' },
  imaging: { label: 'From imaging', meaning: 'Raised by an imaging study’s findings, or by something imaging has not assessed yet.' },
  labs_vitals: { label: 'From labs / vitals', meaning: 'Raised by a lab result or vital sign: its value or its trend.' },
  missing_information: { label: 'Missing from record', meaning: 'Something the record does not contain (history, a baseline, a result) that would change the assessment.' },
  treatment: { label: 'Treatment', meaning: 'Whether the current treatment is working, adequate or safe.' },
};

/** Priority of the concern; the list is ordered by it, highest first. */
const PRIORITY: Record<SuggestedQuestion['priority'], { label: string; color: string; meaning: string }> = {
  high: { label: 'High', color: 'error.main', meaning: 'Could change immediate management or patient safety.' },
  medium: { label: 'Medium', color: 'warning.main', meaning: 'Affects the diagnosis or the plan during this admission.' },
  low: { label: 'Low', color: 'grey.500', meaning: 'Useful context that would not change what happens next.' },
};

function PriorityLegend() {
  return (
    <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" sx={{ mb: 0.5 }}>
      <Typography variant="caption" color="text.secondary">Ordered by priority, highest first:</Typography>
      {(Object.keys(PRIORITY) as SuggestedQuestion['priority'][]).map((p) => (
        <Tooltip key={p} title={PRIORITY[p].meaning}>
          <Stack direction="row" spacing={0.5} alignItems="center" sx={{ cursor: 'help' }}>
            <Box component="span" sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: PRIORITY[p].color }} />
            <Typography variant="caption">{PRIORITY[p].label}</Typography>
          </Stack>
        </Tooltip>
      ))}
    </Stack>
  );
}

type Load = { status: 'idle' | 'loading' } | { status: 'error'; message: string } | { status: 'ready'; data: AgentSuggestions };

/**
 * Fetch the agent's suggested questions for the state on screen. Refetches when
 * the record changes (a study is introduced) or the timepoint moves; ignores
 * answers that arrive after the view has moved on.
 */
export function useSuggestedQuestions(patientId: string | undefined, version: number, timepoint: string | null, role: ClinicianRole | null = null) {
  const [load, setLoad] = useState<Load>({ status: 'idle' });
  const [attempt, setAttempt] = useState(0);
  const latest = useRef(0);
  useEffect(() => {
    if (!patientId || version < 1 || !role) return;
    const id = ++latest.current;
    setLoad({ status: 'loading' });
    getDataSource()
      .suggest({ patientId, patientStateVersion: version, ...(timepoint ? { selectedTimepoint: timepoint } : {}), role })
      .then((data) => { if (id === latest.current) setLoad({ status: 'ready', data }); })
      .catch((error: unknown) => {
        if (id === latest.current) setLoad({ status: 'error', message: error instanceof Error ? error.message : String(error) });
      });
  }, [patientId, version, timepoint, role, attempt]);
  return { load, retry: () => setAttempt((n) => n + 1) };
}

export interface SuggestedQuestionsCardProps {
  load: Load;
  disabled?: boolean;
  /** Start collapsed (e.g. once a conversation is under way). */
  collapsed?: boolean;
  onAsk: (question: string) => void;
  onEvidenceSelect: (evidenceIds: string[]) => void;
  onRetry: () => void;
}

/** "Questions to consider": AI-suggested prompts for the clinician, grounded in the record. Clicking one asks it. */
export function SuggestedQuestionsCard({ load, disabled, collapsed = false, onAsk, onEvidenceSelect, onRetry }: SuggestedQuestionsCardProps) {
  const [open, setOpen] = useState(!collapsed);
  const data = load.status === 'ready' ? load.data : null;
  // Re-open when a new set arrives for a changed record; follow the caller's collapse otherwise.
  useEffect(() => { setOpen(!collapsed); }, [collapsed, data?.patientStateVersion, data?.asOf]);
  if (load.status === 'idle') return null;
  return (
    <Paper variant="outlined" sx={{ p: 1, mb: 1, borderColor: 'primary.light' }}>
      <Stack direction="row" alignItems="center" spacing={1}>
        <Typography variant="overline" sx={{ flex: 1, lineHeight: 1.6 }}>
          Questions to consider{data ? ` (${data.questions.length})` : ''}
        </Typography>
        {data?.role && <Chip size="small" variant="outlined" color="primary" label={`For: ${roleLabel(data.role)}`} />}
        {data?.mode === 'mock' && <Chip size="small" color="warning" variant="outlined" label="Scripted, not an AI model" />}
        <Button size="small" onClick={() => setOpen((o) => !o)} endIcon={open ? <ExpandLessIcon /> : <ExpandMoreIcon />} aria-label={open ? 'hide suggested questions' : 'show suggested questions'}>
          {open ? 'Hide' : 'Show'}
        </Button>
      </Stack>
      <Collapse in={open}>
        {load.status === 'loading' && (
          <Stack direction="row" spacing={1} alignItems="center" sx={{ py: 0.5 }}>
            <CircularProgress size={14} />
            <Typography variant="caption">Reviewing the record, imaging and results…</Typography>
          </Stack>
        )}
        {load.status === 'error' && (
          <Alert severity="info" sx={{ py: 0 }} action={<Button size="small" onClick={onRetry}>Retry</Button>}>Suggestions are unavailable right now.</Alert>
        )}
        {data && (
          <Stack spacing={0.75} sx={{ mt: 0.5 }}>
            {data.warnings?.filter((w) => !w.startsWith('Dropped')).map((w) => <Alert key={w} severity="info" sx={{ py: 0 }}>{w}</Alert>)}
            {data.questions.length === 0 && <Typography variant="caption" color="text.secondary">Nothing in the record at this timepoint stands out as needing a question.</Typography>}
            {data.questions.length > 0 && <PriorityLegend />}
            {data.questions.map((q, index) => (
              <Box component="div" key={q.id} sx={{ borderLeft: 3, borderColor: PRIORITY[q.priority].color, pl: 1 }}>
                <Stack direction="row" spacing={1} alignItems="flex-start">
                  <Tooltip title={`Priority ${index + 1} of ${data.questions.length}: ${PRIORITY[q.priority].label.toLowerCase()}. ${PRIORITY[q.priority].meaning}`}>
                    <Box component="span" aria-label={`priority ${index + 1}, ${PRIORITY[q.priority].label}`} sx={{ minWidth: 22, height: 22, borderRadius: '50%', bgcolor: PRIORITY[q.priority].color, color: 'common.white', fontSize: 12, fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'help', mt: 0.25 }}>
                      {index + 1}
                    </Box>
                  </Tooltip>
                  <Box component="div" sx={{ flex: 1 }}>
                    <Stack direction="row" spacing={0.75} alignItems="center" sx={{ mb: 0.25 }}>
                      <Typography variant="caption" sx={{ color: PRIORITY[q.priority].color, fontWeight: 700 }}>{PRIORITY[q.priority].label} priority</Typography>
                      <Tooltip title={CATEGORY[q.category].meaning}>
                        <Chip size="small" variant="outlined" label={CATEGORY[q.category].label} sx={{ height: 20, cursor: 'help' }} />
                      </Tooltip>
                    </Stack>
                    <Link component="button" type="button" variant="body2" underline="hover" disabled={disabled} onClick={() => onAsk(q.question)} sx={{ textAlign: 'left', fontWeight: 600, ...(disabled ? { color: 'text.disabled', pointerEvents: 'none' } : {}) }}>
                      {q.question}
                    </Link>
                    <Typography variant="caption" display="block" color="text.secondary">{q.rationale}</Typography>
                  </Box>
                  {q.evidenceIds.length > 0 && <Chip size="small" variant="outlined" label="Source" onClick={() => onEvidenceSelect(q.evidenceIds)} />}
                </Stack>
              </Box>
            ))}
            <Typography variant="caption" color="text.secondary">Suggestions from the record at this timepoint, for your judgement. Click one to ask it.</Typography>
          </Stack>
        )}
      </Collapse>
    </Paper>
  );
}

/** Connected to the workspace: the patient on screen, its newest version and the selected timepoint. */
export function SuggestedQuestions({ collapsed }: { collapsed: boolean }) {
  const patientId = useWorkspace((s) => s.context?.patientId);
  const version = useWorkspace((s) => s.latestVersion);
  const timepoint = useWorkspace((s) => s.view.timepoint);
  const asking = useWorkspace((s) => s.asking);
  const ask = useWorkspace((s) => s.ask);
  const openEvidence = useWorkspace((s) => s.openEvidence);
  const role = useWorkspace((s) => s.role);
  const { load, retry } = useSuggestedQuestions(patientId, version, timepoint, role);
  if (!role) return null;
  return (
    <SuggestedQuestionsCard load={load} disabled={asking} collapsed={collapsed} onAsk={(q) => void ask(q)} onEvidenceSelect={openEvidence} onRetry={retry} />
  );
}
