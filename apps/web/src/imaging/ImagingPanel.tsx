import { Alert, Box, Chip, FormControl, InputLabel, ListItemText, MenuItem, Select, Stack, Typography } from '@mui/material';
import { anatomy, type PatientState } from '@patient4d/contracts';
import ImageSearchOutlinedIcon from '@mui/icons-material/ImageSearchOutlined';
import { SectionIconTile } from '../ui/SectionHeader';
import { SNAP_ITEM, SNAP_LIST, useSnapLists } from '../ui/useSnapToItems';
import { ImageViewer, type DicomImageSource } from './ImageViewer';

export interface ImagingPanelProps {
  patientState: PatientState;
  activeStudyId: string | null;
  onStudySelect: (studyId: string | null) => void;
  onEvidenceSelect: (evidenceIds: string[]) => void;
  onHighlight: (anatomyIds: string[]) => void;
  resolveAssetUrl: (relative: string) => string;
  /** Images held in the host EHR's archive. */
  dicom?: DicomImageSource;
}

const when = (iso: string) => new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

/** Imaging panel: studies, their structured findings, source images and derived meshes. Placeholder UI for workstream 4. */
export function ImagingPanel({ patientState, activeStudyId, onStudySelect, onEvidenceSelect, onHighlight, resolveAssetUrl, dicom }: ImagingPanelProps) {
  const panel = useSnapLists<HTMLDivElement>();
  const studies = patientState.imagingStudies;
  const active = studies.find((s) => s.id === activeStudyId) ?? null;
  const findings = patientState.findings.filter((f) => f.studyId === active?.id);
  // Findings from this study that a later study has replaced are still part of what it reported.
  const superseded = active ? active.evidenceIds.length - findings.length : 0;

  return (
    <Box component="div" ref={panel} sx={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
      <Stack direction="row" spacing={1.5} alignItems="center" sx={{ px: 2.5, pt: 2.25, pb: 1.75, borderBottom: 1, borderColor: 'divider' }}>
        <SectionIconTile><ImageSearchOutlinedIcon /></SectionIconTile>
        <FormControl size="small" fullWidth disabled={!studies.length}>
          <InputLabel id="imaging-study-label">Study</InputLabel>
          <Select
            labelId="imaging-study-label"
            label="Study"
            value={active?.id ?? ''}
            onChange={(e) => onStudySelect(e.target.value || null)}
            renderValue={(id) => {
              const study = studies.find((s) => s.id === id);
              if (!study) return '';
              return (
                <Stack direction="row" spacing={0.75} alignItems="center" sx={{ minWidth: 0 }}>
                  <Chip size="small" label={study.modality} />
                  <Typography variant="body2" noWrap>{study.description}</Typography>
                  <Typography variant="caption" color="text.secondary" noWrap>{when(study.performedAt)}</Typography>
                </Stack>
              );
            }}
          >
            {studies.map((study) => (
              <MenuItem key={study.id} value={study.id}>
                <ListItemText
                  primary={<Stack direction="row" spacing={0.5} alignItems="center"><Chip size="small" label={study.modality} /><span>{study.description}</span></Stack>}
                  secondary={`${when(study.performedAt)}${study.status !== 'available' ? ` · ${study.status}` : ''}`}
                />
              </MenuItem>
            ))}
          </Select>
        </FormControl>
      </Stack>
      <Box component="div" {...SNAP_LIST} sx={{ flex: 1, minHeight: 0, overflow: 'auto', px: 2.5, py: 2 }}>
        {!active ? (
          // Nothing selected: say so, and list the studies so one click opens a study.
          !studies.length ? (
            <Typography {...SNAP_ITEM} variant="body2" color="text.secondary">No imaging studies in the record at this time.</Typography>
          ) : (
            <Stack spacing={0.75}>
              <Typography {...SNAP_ITEM} variant="body2" color="text.secondary">
                No study selected. Choose a study to see its structured findings, report and images.
              </Typography>
              {studies.map((study) => {
                const count = patientState.findings.filter((f) => f.studyId === study.id).length;
                return (
                  <Stack
                    key={study.id}
                    {...SNAP_ITEM}
                    role="button"
                    tabIndex={0}
                    aria-label={`Open ${study.description}, ${when(study.performedAt)}`}
                    onClick={() => onStudySelect(study.id)}
                    onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onStudySelect(study.id); } }}
                    direction="row"
                    spacing={1}
                    alignItems="center"
                    sx={{ py: 1, px: 1.25, border: 1, borderColor: 'divider', borderRadius: 2, cursor: 'pointer', '&:hover': { bgcolor: 'action.hover' }, '&:focus-visible': { outline: 2, outlineColor: 'primary.main', outlineStyle: 'solid' } }}
                  >
                    <Chip size="small" label={study.modality} />
                    <Box component="div" sx={{ flex: 1, minWidth: 0 }}>
                      <Typography variant="body2" noWrap>{study.description}</Typography>
                      <Typography variant="caption" color="text.secondary" display="block" noWrap>
                        {when(study.performedAt)}
                        {study.status !== 'available' ? ` · ${study.status}` : ` · ${count ? `${count} finding${count === 1 ? '' : 's'}` : 'no findings in the patient state'}`}
                      </Typography>
                    </Box>
                  </Stack>
                );
              })}
            </Stack>
          )
        ) : (
          <Stack spacing={1}>
            <Stack {...SNAP_ITEM} direction="row" spacing={1} alignItems="center" flexWrap="wrap">
              <Typography component="h2" sx={{ fontWeight: 700, fontSize: '1.125rem', letterSpacing: '-0.01em' }}>{active.description}</Typography>
              <Typography variant="caption" color="text.secondary">performed {when(active.performedAt)} · available {when(active.availableAt)}</Typography>
              {active.synthetic && <Chip size="small" color="warning" variant="outlined" label="Synthetic" />}
            </Stack>
            {active.status === 'failed' && <Alert {...SNAP_ITEM} severity="error">Imaging processing failed: {active.statusMessage}. No findings from this study are in the patient state.</Alert>}
            {active.status !== 'failed' && active.statusMessage && <Alert {...SNAP_ITEM} severity="warning">{active.statusMessage}</Alert>}
            <Box component="div" sx={{ display: 'grid', gridTemplateColumns: '1fr', gap: 1.5 }}>
              <Box component="div">
                <Typography {...SNAP_ITEM} variant="overline" display="block">Structured findings</Typography>
                {findings.length === 0 && <Typography {...SNAP_ITEM} variant="body2" color="text.secondary">None.</Typography>}
                {findings.map((finding) => (
                  <Stack key={finding.id} {...SNAP_ITEM} direction="row" spacing={0.75} alignItems="center" sx={{ py: 1, px: 1.25, mb: 0.75, border: 1, borderColor: 'divider', borderRadius: 2, cursor: 'pointer', '&:hover': { bgcolor: 'action.hover' } }} onClick={() => { onHighlight(finding.anatomyIds); onEvidenceSelect(finding.evidenceIds); }}>
                    <Chip size="small" variant="outlined" color={finding.assertion === 'absent' ? 'success' : 'default'} label={finding.assertion} />
                    <Typography variant="body2" sx={{ flex: 1 }}>
                      {finding.label}
                      {finding.measurement && <b>{` · ${finding.measurement.label ?? ''} ${finding.measurement.value} ${finding.measurement.unit}`}</b>}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">{finding.anatomyIds.map(anatomy.label).join(', ')}</Typography>
                  </Stack>
                ))}
                {superseded > 0 && <Typography {...SNAP_ITEM} variant="caption" display="block" color="text.secondary">{superseded} finding(s) from this study were updated by a later study.</Typography>}
                {active.meshAssetIds.length > 0 && (
                  <Typography {...SNAP_ITEM} variant="caption" display="block" sx={{ mt: 0.5 }}>
                    Derived meshes: {active.meshAssetIds.join(', ')}. View them under “Imaging-derived” in the avatar panel.
                  </Typography>
                )}
                {active.reportText && (
                  <>
                    <Typography {...SNAP_ITEM} variant="overline" display="block" sx={{ mt: 1.5 }}>Report</Typography>
                    <Typography {...SNAP_ITEM} variant="body2" sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.6, p: 1.5, borderRadius: 2, bgcolor: 'action.hover' }}>{active.reportText}</Typography>
                  </>
                )}
              </Box>
            </Box>
          </Stack>
        )}
      </Box>
      {/* Pinned to the bottom at a fixed size: the frame stays put whether or not a study is selected.
          mt: auto keeps it there when the snap layout shortens the list above to end on a whole item. */}
      <Box component="div" sx={{ mt: 'auto', px: 2.5, pt: 1, pb: 2.5, flexShrink: 0, borderTop: 1, borderColor: 'divider' }}>
        <Typography variant="overline">Source images</Typography>
        <ImageViewer study={active} resolveAssetUrl={resolveAssetUrl} dicom={dicom} emptyLabel={studies.length ? 'No study selected' : 'No imaging at this timepoint'} />
      </Box>
    </Box>
  );
}
