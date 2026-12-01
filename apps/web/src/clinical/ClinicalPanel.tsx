import { Box, Chip, List, Paper, ListItemButton, Stack, Typography } from '@mui/material';
import MonitorHeartOutlinedIcon from '@mui/icons-material/MonitorHeartOutlined';
import ListAltOutlinedIcon from '@mui/icons-material/ListAltOutlined';
import HelpOutlineIcon from '@mui/icons-material/HelpOutline';
import { anatomy, type ClinicalQuestion, type PatientState } from '@patient4d/contracts';
import { SectionHeader } from '../ui/SectionHeader';
import { cardSx } from '../ui/theme';
import { SNAP_ITEM, SNAP_LIST, useSnapLists } from '../ui/useSnapToItems';

export interface ClinicalPanelProps {
  patientState: PatientState;
  selectedAnatomy: string | null;
  onAnatomySelect: (anatomyId: string | null) => void;
  onEvidenceSelect: (evidenceIds: string[]) => void;
  onHighlight: (anatomyIds: string[]) => void;
}

const STATUS_LABEL: Record<ClinicalQuestion['status'], string> = {
  unresolved: 'Unresolved',
  partially_resolved: 'Partially resolved',
  characterized: 'Characterized',
  not_applicable: 'Not applicable',
};
const STATUS_COLOR: Record<ClinicalQuestion['status'], 'error' | 'warning' | 'success' | 'default'> = {
  unresolved: 'error',
  partially_resolved: 'warning',
  characterized: 'success',
  not_applicable: 'default',
};
const PRIORITY_RANK = { high: 0, medium: 1, low: 2 };

/** Left panel: problems, measurements and the open clinical questions. Placeholder UI for workstream 2. */
export function ClinicalPanel({ patientState, selectedAnatomy, onAnatomySelect, onEvidenceSelect, onHighlight }: ClinicalPanelProps) {
  // Latest value per concept; earlier values remain in the state for trend views.
  const latest = new Map(patientState.observations.map((o) => [o.concept, o]));
  const questions = [...patientState.clinicalQuestions].sort(
    (a, b) => Number(a.status === 'characterized') - Number(b.status === 'characterized') || PRIORITY_RANK[a.priority] - PRIORITY_RANK[b.priority],
  );
  // No list in this column ever shows a cut-off row (see useSnapLists).
  const column = useSnapLists<HTMLDivElement>();
  const open = questions.filter((q) => q.status === 'unresolved' || q.status === 'partially_resolved').length;

  return (
    <Box component="div" ref={column} sx={{ height: '100%', minHeight: 0, display: 'flex', flexDirection: 'column', gap: 1.5 }}>
      {/* Three separate cards, each with a fixed heading and its own scroll area. Measurements and
          problems are capped so the clinical questions always keep room. */}
      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), flexShrink: 0, maxHeight: '30%', minHeight: 0, display: 'flex', flexDirection: 'column', pb: 1.25, overflow: 'hidden' })}>
      <SectionHeader dense icon={<MonitorHeartOutlinedIcon />} title="Measurements" />
      <Box component="div" {...SNAP_LIST} sx={{ minHeight: 0, overflow: 'auto', px: 1.25 }}>
      {latest.size === 0 && <Typography variant="body2" color="text.secondary">None available.</Typography>}
      <Box component="div" sx={{ display: 'grid', gridTemplateColumns: '1fr auto' }}>
        {[...latest.values()].map((o) => (
          <Box key={o.id} component="div" {...SNAP_ITEM} sx={{ display: 'grid', gridTemplateColumns: 'subgrid', gridColumn: '1 / -1', columnGap: 1, px: 0.75, py: 0.35, borderRadius: 1, cursor: 'pointer', '&:hover': { bgcolor: 'action.hover' } }} onClick={() => onEvidenceSelect(o.evidenceIds)}>
            <Typography variant="body2" color="text.secondary">{o.label}</Typography>
            <Typography variant="body2" sx={{ fontFamily: '"JetBrains Mono", "SF Mono", Monaco, monospace', fontSize: '0.8125rem', fontVariantNumeric: 'tabular-nums', fontWeight: o.interpretation === 'abnormal' || o.interpretation === 'critical' ? 600 : 400, color: o.interpretation === 'abnormal' || o.interpretation === 'critical' ? 'error.main' : 'text.primary' }}>
              {o.value ?? o.valueText} {o.unit}
            </Typography>
          </Box>
        ))}
      </Box>

      </Box>
      </Paper>

      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), flexShrink: 0, maxHeight: '22%', minHeight: 0, display: 'flex', flexDirection: 'column', pb: 1.25, overflow: 'hidden' })}>
      <SectionHeader dense icon={<ListAltOutlinedIcon />} title="Problems" />
      <Box component="div" {...SNAP_LIST} sx={{ minHeight: 0, overflow: 'auto', px: 2 }}>
      {patientState.problems.length === 0 && <Typography variant="body2" color="text.secondary">None recorded.</Typography>}
      {patientState.problems.map((problem) => (
        <Stack key={problem.id} {...SNAP_ITEM} direction="row" spacing={1} alignItems="center" sx={{ py: 0.4 }}>
          <Typography variant="body2" sx={{ flex: 1 }}>{problem.label}</Typography>
          <Chip size="small" variant="outlined" label={problem.status} onClick={() => onEvidenceSelect(problem.evidenceIds)} />
        </Stack>
      ))}
      </Box>
      </Paper>

      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', pb: 1.25, overflow: 'hidden' })}>
      <SectionHeader dense icon={<HelpOutlineIcon />} title={`Clinical questions (${open} open)`} />
      {/* Clinical questions: scroll independently of the cards above. */}
      <Box component="div" {...SNAP_LIST} sx={{ flex: 1, minHeight: 0, overflow: 'auto', px: 1.5 }}>
      {questions.length === 0 && (
        <Typography variant="body2" color="text.secondary">No clinical questions have been derived for this patient.</Typography>
      )}
      <List dense disablePadding>
        {questions.map((q) => (
          <ListItemButton
            key={q.id}
            {...SNAP_ITEM}
            selected={!!selectedAnatomy && q.anatomyIds.includes(selectedAnatomy)}
            onClick={() => { onHighlight(q.anatomyIds); onAnatomySelect(q.anatomyIds[0] ?? null); }}
            sx={{ display: 'block', px: 1.5, py: 1.25, mb: 1, border: 1, borderColor: 'divider', borderRadius: 2, opacity: q.status === 'characterized' ? 0.7 : 1 }}
          >
            <Stack direction="row" spacing={0.5} alignItems="center" sx={{ mb: 0.5 }}>
              <Chip size="small" color={STATUS_COLOR[q.status]} label={STATUS_LABEL[q.status]} />
              {q.priority === 'high' && q.status !== 'characterized' && <Chip size="small" variant="outlined" label="High priority" />}
            </Stack>
            <Typography variant="body2" sx={{ fontWeight: 600, fontSize: '0.9375rem', lineHeight: 1.4 }}>{q.question}</Typography>
            <Typography variant="caption" color="text.secondary">{q.anatomyIds.map(anatomy.label).join(', ')}</Typography>
            {q.statusRationale && <Typography variant="caption" display="block">{q.statusRationale}</Typography>}
            {!!q.missingInformation?.length && (
              <Typography variant="caption" display="block" color="warning.main">Missing: {q.missingInformation.join('; ')}</Typography>
            )}
            {q.evidenceIds.length > 0 && (
              <Chip size="small" variant="outlined" label={`Evidence (${q.evidenceIds.length})`} sx={{ mt: 0.5 }} onClick={(e) => { e.stopPropagation(); onEvidenceSelect(q.evidenceIds); }} />
            )}
          </ListItemButton>
        ))}
      </List>
      </Box>
      </Paper>
    </Box>
  );
}
