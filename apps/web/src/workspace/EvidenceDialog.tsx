import { Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, Stack, Typography } from '@mui/material';
import type { EvidenceReference, PatientState } from '@patient4d/contracts';

const KIND_LABEL: Record<EvidenceReference['kind'], string> = {
  fhir_resource: 'EHR record',
  diagnostic_report: 'Report',
  document_span: 'Clinical note',
  dicom: 'Image',
  segmentation: 'Segmentation',
  derived_asset: 'Derived asset',
  external: 'External evidence',
};

/** Shows the source behind a finding, claim or question: what it is, the quoted text, and where it lives in the EHR. */
export function EvidenceDialog({ state, evidenceIds, chartUrl, onClose, onOpenStudy }: {
  state: PatientState;
  evidenceIds: string[];
  chartUrl?: string;
  onClose: () => void;
  onOpenStudy: (studyId: string) => void;
}) {
  const items = evidenceIds.map((id) => state.evidence.find((e) => e.id === id)).filter((e): e is EvidenceReference => !!e);
  return (
    <Dialog open={evidenceIds.length > 0} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Source evidence</DialogTitle>
      <DialogContent dividers>
        {items.length === 0 && <Typography variant="body2">This evidence is not available at the selected timepoint.</Typography>}
        <Stack spacing={2}>
          {items.map((item) => (
            <Stack key={item.id} spacing={0.75}>
              <Stack direction="row" spacing={0.5} alignItems="center" flexWrap="wrap">
                <Chip size="small" label={KIND_LABEL[item.kind]} />
                <Typography variant="subtitle2">{item.label}</Typography>
                {item.synthetic && <Chip size="small" color="warning" variant="outlined" label="Synthetic" />}
              </Stack>
              {item.span?.text && <Typography variant="body2" sx={{ borderLeft: 3, borderColor: 'primary.main', pl: 1.5, py: 0.75, pr: 1, fontStyle: 'italic', lineHeight: 1.6, bgcolor: 'action.hover', borderRadius: '0 6px 6px 0' }}>“{item.span.text}”</Typography>}
              <Typography variant="caption" color="text.secondary">
                {item.fhir ? `${item.fhir.resourceType}/${item.fhir.id}` : ''}
                {item.observedAt ? ` · observed ${new Date(item.observedAt).toLocaleString()}` : ''}
                {item.availableAt ? ` · available ${new Date(item.availableAt).toLocaleString()}` : ''}
              </Typography>
              {item.citation && <Typography variant="caption">{item.citation}</Typography>}
              <Stack direction="row" spacing={1}>
                {item.studyId && <Button size="small" onClick={() => { onOpenStudy(item.studyId as string); onClose(); }}>Open study</Button>}
                {chartUrl && item.fhir && <Button size="small" href={chartUrl} target="_blank" rel="noreferrer">Open chart in WintEHR</Button>}
              </Stack>
            </Stack>
          ))}
        </Stack>
      </DialogContent>
      <DialogActions><Button onClick={onClose}>Close</Button></DialogActions>
    </Dialog>
  );
}
