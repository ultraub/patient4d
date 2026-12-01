import type { ReactNode } from 'react';
import { Box, Chip, Paper, Stack, Typography } from '@mui/material';
import MonitorHeartOutlinedIcon from '@mui/icons-material/MonitorHeartOutlined';
import ListAltOutlinedIcon from '@mui/icons-material/ListAltOutlined';
import type { PatientState } from '@patient4d/contracts';
import { SectionHeader } from '../ui/SectionHeader';
import { cardSx } from '../ui/theme';
import { SNAP_ITEM, SNAP_LIST, useSnapLists } from '../ui/useSnapToItems';

export interface ClinicalPanelProps {
  patientState: PatientState;
  selectedAnatomy: string | null;
  onAnatomySelect: (anatomyId: string | null) => void;
  onEvidenceSelect: (evidenceIds: string[]) => void;
  onHighlight: (anatomyIds: string[]) => void;
  /** Extra cards from the host, below Problems (the workspace puts the avatar controls here). */
  children?: ReactNode;
}

/**
 * Left panel: measurements and problems. Placeholder UI for workstream 2. The clinical questions are
 * not listed here; they stay in the patient state and show on the avatar (open-question badges) and in
 * the copilot. selectedAnatomy, onAnatomySelect and onHighlight are kept in the props for that reason.
 */
export function ClinicalPanel({ patientState, onEvidenceSelect, children }: ClinicalPanelProps) {
  // Latest value per concept; earlier values remain in the state for trend views.
  const latest = new Map(patientState.observations.map((o) => [o.concept, o]));
  // No list in this column ever shows a cut-off row (see useSnapLists).
  const column = useSnapLists<HTMLDivElement>();

  return (
    <Box component="div" ref={column} sx={{ height: '100%', minHeight: 0, display: 'flex', flexDirection: 'column', gap: 1 }}>
      {/* Cards, each with its own scroll area; they share the column's height. The host's cards come last. */}
      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), flex: '0 1 auto', minHeight: 0, display: 'flex', flexDirection: 'column', pb: 1.25, overflow: 'hidden' })}>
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

      {/* Capped so the host's cards below keep a usable share of the column; the list scrolls past that. */}
      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), flex: '0 1 auto', maxHeight: '36%', minHeight: 0, display: 'flex', flexDirection: 'column', pb: 1.25, overflow: 'hidden' })}>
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

      {children}
    </Box>
  );
}
