import { Alert, Box, Chip, List, ListItemButton, ListItemText, Stack, Typography } from '@mui/material';
import { anatomy, type PatientState } from '@patient4d/contracts';
import { ImageViewer } from './ImageViewer';

export interface ImagingPanelProps {
  patientState: PatientState;
  activeStudyId: string | null;
  onStudySelect: (studyId: string | null) => void;
  onEvidenceSelect: (evidenceIds: string[]) => void;
  onHighlight: (anatomyIds: string[]) => void;
  resolveAssetUrl: (relative: string) => string;
}

const when = (iso: string) => new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

/** Imaging panel: studies, their structured findings, source images and derived meshes. Placeholder UI for workstream 4. */
export function ImagingPanel({ patientState, activeStudyId, onStudySelect, onEvidenceSelect, onHighlight, resolveAssetUrl }: ImagingPanelProps) {
  const studies = patientState.imagingStudies;
  const active = studies.find((s) => s.id === activeStudyId) ?? null;
  const findings = patientState.findings.filter((f) => f.studyId === active?.id);
  // Findings from this study that a later study has replaced are still part of what it reported.
  const superseded = active ? active.evidenceIds.length - findings.length : 0;

  if (!studies.length) {
    return <Alert severity="info" sx={{ m: 1.5 }}>No imaging is available at this timepoint.</Alert>;
  }
  return (
    <Box component="div" sx={{ display: 'grid', gridTemplateColumns: '220px 1fr', height: '100%', minHeight: 0 }}>
      <List dense disablePadding sx={{ overflow: 'auto', borderRight: 1, borderColor: 'divider' }}>
        {studies.map((study) => (
          <ListItemButton key={study.id} selected={study.id === active?.id} onClick={() => onStudySelect(study.id)}>
            <ListItemText
              primary={<Stack direction="row" spacing={0.5} alignItems="center"><Chip size="small" label={study.modality} /><span>{study.description}</span></Stack>}
              secondary={`${when(study.performedAt)}${study.status !== 'available' ? ` · ${study.status}` : ''}`}
            />
          </ListItemButton>
        ))}
      </List>
      <Box component="div" sx={{ overflow: 'auto', p: 1.5 }}>
        {!active ? (
          <Typography variant="body2" color="text.secondary">Select a study.</Typography>
        ) : (
          <Stack spacing={1}>
            <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap">
              <Typography variant="subtitle2">{active.description}</Typography>
              <Typography variant="caption" color="text.secondary">performed {when(active.performedAt)} · available {when(active.availableAt)}</Typography>
              {active.synthetic && <Chip size="small" color="warning" variant="outlined" label="Synthetic" />}
            </Stack>
            {active.status === 'failed' && <Alert severity="error">Imaging processing failed: {active.statusMessage}. No findings from this study are in the patient state.</Alert>}
            {active.status !== 'failed' && active.statusMessage && <Alert severity="warning">{active.statusMessage}</Alert>}
            <Box component="div" sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '1fr 1fr' }, gap: 1.5 }}>
              <Box component="div">
                <Typography variant="overline">Structured findings</Typography>
                {findings.length === 0 && <Typography variant="body2" color="text.secondary">None.</Typography>}
                {findings.map((finding) => (
                  <Stack key={finding.id} direction="row" spacing={0.5} alignItems="center" sx={{ py: 0.25, cursor: 'pointer' }} onClick={() => { onHighlight(finding.anatomyIds); onEvidenceSelect(finding.evidenceIds); }}>
                    <Chip size="small" variant="outlined" color={finding.assertion === 'absent' ? 'success' : 'default'} label={finding.assertion} />
                    <Typography variant="body2" sx={{ flex: 1 }}>
                      {finding.label}
                      {finding.measurement && <b>{` · ${finding.measurement.label ?? ''} ${finding.measurement.value} ${finding.measurement.unit}`}</b>}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">{finding.anatomyIds.map(anatomy.label).join(', ')}</Typography>
                  </Stack>
                ))}
                {superseded > 0 && <Typography variant="caption" color="text.secondary">{superseded} finding(s) from this study were updated by a later study.</Typography>}
                {active.meshAssetIds.length > 0 && (
                  <Typography variant="caption" display="block" sx={{ mt: 0.5 }}>
                    Derived meshes: {active.meshAssetIds.join(', ')}. View them under “Imaging-derived” in the avatar panel.
                  </Typography>
                )}
                {active.reportText && (
                  <>
                    <Typography variant="overline" display="block" sx={{ mt: 1 }}>Report</Typography>
                    <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>{active.reportText}</Typography>
                  </>
                )}
              </Box>
              <Box component="div">
                <Typography variant="overline">Source images</Typography>
                <ImageViewer study={active} resolveAssetUrl={resolveAssetUrl} />
              </Box>
            </Box>
          </Stack>
        )}
      </Box>
    </Box>
  );
}
