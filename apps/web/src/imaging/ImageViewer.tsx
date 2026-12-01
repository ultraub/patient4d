import { Box, Typography } from '@mui/material';
import type { ReactNode } from 'react';
import type { ImagingStudy } from '@patient4d/contracts';

export interface ImageViewerProps {
  /** The study to show, or null for an empty frame. */
  study: ImagingStudy | null;
  resolveAssetUrl: (relative: string) => string;
  /** Text in the empty frame when there is no study. */
  emptyLabel?: string;
}

/** Height of the image frame. Fixed so the frame does not move or resize as studies change. */
export const IMAGE_FRAME_HEIGHT = 220;

const muted = 'rgba(255,255,255,0.45)';

function Frame({ children }: { children: ReactNode }) {
  return (
    <Box
      component="div"
      sx={{ position: 'relative', height: IMAGE_FRAME_HEIGHT, bgcolor: '#0b0f14', borderRadius: 2, boxShadow: 'inset 0 0 0 1px rgba(255,255,255,0.06)', overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center', px: 2, textAlign: 'center' }}
    >
      {children}
    </Box>
  );
}

const FrameText = ({ children }: { children: ReactNode }) => (
  <Typography variant="caption" sx={{ color: muted }}>{children}</Typography>
);

/**
 * Source-image inspection behind one small interface, so it can be swapped
 * for a DICOM viewer (workstream 4) without touching the panel around it.
 * Always renders the same fixed-size frame, whatever the study (or none).
 *   viewer.kind = "static"        pre-rendered images (this scaffold)
 *   viewer.kind = "wintehr_dicom" images live in WintEHR's PACS; link out for now
 *   viewer.kind = "none"          report only
 */
export function ImageViewer({ study, resolveAssetUrl, emptyLabel = 'No study selected' }: ImageViewerProps) {
  if (!study) return <Frame><FrameText>{emptyLabel}</FrameText></Frame>;
  const viewer = study.viewer ?? { kind: 'none' as const };
  if (viewer.kind === 'static' && viewer.imageUrls?.length) {
    return (
      <Frame>
        <Box component="div" sx={{ display: 'flex', gap: 1, width: '100%', height: '100%', overflowX: 'auto' }}>
          {viewer.imageUrls.map((url) => (
            <Box key={url} component="img" src={resolveAssetUrl(url)} alt={`${study.description} (${viewer.note ?? 'image'})`} sx={{ flex: '1 0 100%', height: '100%', objectFit: 'contain' }} />
          ))}
        </Box>
        {viewer.note && (
          <Typography variant="caption" sx={{ position: 'absolute', left: 8, bottom: 4, color: muted }}>{viewer.note}</Typography>
        )}
      </Frame>
    );
  }
  if (viewer.kind === 'wintehr_dicom') {
    return (
      <Frame>
        <FrameText>
          Images are in the WintEHR image archive{study.dicom ? ` (study UID ${study.dicom.studyInstanceUid})` : ''}. Open the Imaging tab in the WintEHR chart to view them.
        </FrameText>
      </Frame>
    );
  }
  return <Frame><FrameText>No images for this study. The report is shown below.</FrameText></Frame>;
}
