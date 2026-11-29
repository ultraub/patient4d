import { Alert, Box, Typography } from '@mui/material';
import type { ImagingStudy } from '@patient4d/contracts';

export interface ImageViewerProps {
  study: ImagingStudy;
  resolveAssetUrl: (relative: string) => string;
}

/**
 * Source-image inspection behind one small interface, so it can be swapped
 * for a DICOM viewer (workstream 4) without touching the panel around it.
 *   viewer.kind = "static"        pre-rendered images (this scaffold)
 *   viewer.kind = "wintehr_dicom" images live in WintEHR's PACS; link out for now
 *   viewer.kind = "none"          report only
 */
export function ImageViewer({ study, resolveAssetUrl }: ImageViewerProps) {
  const viewer = study.viewer ?? { kind: 'none' as const };
  if (viewer.kind === 'static' && viewer.imageUrls?.length) {
    return (
      <Box component="div">
        {viewer.imageUrls.map((url) => (
          <Box key={url} component="img" src={resolveAssetUrl(url)} alt={`${study.description} (${viewer.note ?? 'image'})`} sx={{ width: '100%', maxHeight: 220, objectFit: 'contain', bgcolor: '#0b0f14', borderRadius: 1 }} />
        ))}
        {viewer.note && <Typography variant="caption" color="warning.main">{viewer.note}</Typography>}
      </Box>
    );
  }
  if (viewer.kind === 'wintehr_dicom') {
    return (
      <Alert severity="info">
        Images are in the WintEHR image archive{study.dicom ? ` (study UID ${study.dicom.studyInstanceUid})` : ''}. Open the Imaging tab in the WintEHR chart to view them.
      </Alert>
    );
  }
  return <Alert severity="info">No images are available for this study; the report is shown.</Alert>;
}
