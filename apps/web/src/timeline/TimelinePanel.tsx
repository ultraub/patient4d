import { Box, Button, Chip, Stack, Tooltip, Typography } from '@mui/material';
import type { ClinicalEvent } from '@patient4d/contracts';

export interface TimelinePanelProps {
  /** Every event of the latest state, so the user can move forward again from a past timepoint. */
  events: ClinicalEvent[];
  /** null = showing the latest state. */
  timepoint: string | null;
  compareTimepoint: string | null;
  onTimepointChange: (timepoint: string | null, compare?: string | null) => void;
  onStudySelect: (studyId: string) => void;
}

const KIND_COLOR: Record<ClinicalEvent['kind'], 'default' | 'primary' | 'secondary' | 'success' | 'info'> = {
  presentation: 'default',
  observation: 'info',
  imaging: 'primary',
  intervention: 'success',
  assessment: 'secondary',
};
const when = (iso: string) => new Date(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });

/**
 * Bottom panel: events in order of when they became AVAILABLE (not when they
 * occurred), because that is what determines what was known at a timepoint.
 * Clicking an event shows the patient as known just after it.
 */
export function TimelinePanel({ events, timepoint, compareTimepoint, onTimepointChange, onStudySelect }: TimelinePanelProps) {
  return (
    <Box component="div" sx={{ height: '100%', display: 'flex', flexDirection: 'column', minHeight: 0 }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ px: 1.5, pt: 0.5 }}>
        <Typography variant="overline">Timeline</Typography>
        {timepoint ? (
          <>
            <Chip size="small" color="warning" label={`Viewing as of ${when(timepoint)}`} />
            {compareTimepoint && <Chip size="small" variant="outlined" label={`compared with ${when(compareTimepoint)}`} />}
            <Button size="small" onClick={() => onTimepointChange(null)}>Back to latest</Button>
          </>
        ) : (
          <Typography variant="caption" color="text.secondary">Latest. Select an event to see what was known then.</Typography>
        )}
      </Stack>
      <Stack direction="row" spacing={1} sx={{ flex: 1, overflowX: 'auto', overflowY: 'hidden', px: 1.5, pb: 1, alignItems: 'center' }}>
        {events.length === 0 && <Typography variant="body2" color="text.secondary">No events.</Typography>}
        {events.map((event, index) => {
          const active = timepoint === event.availableAt;
          const future = !!timepoint && event.availableAt > timepoint;
          return (
            <Tooltip key={event.id} title={`Occurred ${when(event.occurredAt)} · available ${when(event.availableAt)}`}>
              <Box component="div"
                onClick={() => { onTimepointChange(index === events.length - 1 ? null : event.availableAt); if (event.studyId) onStudySelect(event.studyId); }}
                sx={{ minWidth: 170, maxWidth: 220, p: 0.75, border: 1, borderColor: active ? 'primary.main' : 'divider', borderWidth: active ? 2 : 1, borderRadius: 1, cursor: 'pointer', flexShrink: 0, opacity: future ? 0.45 : 1 }}
              >
                <Stack direction="row" spacing={0.5} alignItems="center">
                  <Chip size="small" color={KIND_COLOR[event.kind]} label={event.kind} />
                  <Typography variant="caption" color="text.secondary">{when(event.availableAt)}</Typography>
                </Stack>
                <Typography variant="caption" display="block" sx={{ lineHeight: 1.25, mt: 0.25 }}>{event.label}</Typography>
                {future && <Typography variant="caption" color="text.secondary" display="block">Not yet known at this timepoint</Typography>}
                {index > 0 && (
                  <Button size="small" sx={{ p: 0, minWidth: 0, fontSize: 11 }} onClick={(e) => { e.stopPropagation(); onTimepointChange(event.availableAt, events[index - 1].availableAt); }}>
                    Compare with previous
                  </Button>
                )}
              </Box>
            </Tooltip>
          );
        })}
      </Stack>
    </Box>
  );
}
