import { Box, Button, Slider, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import { useEffect, useMemo, useRef, useState, type ReactNode, type WheelEvent } from 'react';
import type { DicomImageSet, ImagingStudy } from '@patient4d/contracts';
import type { DicomFrameRef } from '../data/DataSource';
import { defaultSeriesIndex, frames, hasHiddenLayer, layerCaption, seriesLabel, visibleSeries } from './seriesDisplay';

/** Where archive images come from (the workspace passes its DataSource). */
export interface DicomImageSource {
  load: (studyInstanceUid: string) => Promise<DicomImageSet>;
  imageUrl: (ref: DicomFrameRef) => string;
}

export interface ImageViewerProps {
  /** The study to show, or null for an empty frame. */
  study: ImagingStudy | null;
  resolveAssetUrl: (relative: string) => string;
  /** Images held in the host EHR's archive (viewer.kind = "wintehr_dicom"). Without it those studies show a pointer to the archive. */
  dicom?: DicomImageSource;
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
 *   viewer.kind = "wintehr_dicom" images in WintEHR's archive, paged one frame at a time
 *   viewer.kind = "none"          report only
 */
export function ImageViewer({ study, resolveAssetUrl, dicom, emptyLabel = 'No study selected' }: ImageViewerProps) {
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
  if (viewer.kind === 'wintehr_dicom' && study.dicom && dicom) {
    return <ArchiveViewer key={study.dicom.studyInstanceUid} studyInstanceUid={study.dicom.studyInstanceUid} description={study.description} source={dicom} />;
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

// ---- Archive images ---------------------------------------------------------

/** CT window presets (Hounsfield units). Other modalities use the archive's default rendering. */
const CT_WINDOWS = {
  soft: { label: 'Soft tissue', center: 40, width: 400 },
  lung: { label: 'Lung', center: -600, width: 1500 },
} as const;
type CtWindow = keyof typeof CT_WINDOWS;

/** Wheel distance (px) per image step, so a trackpad does not race through a CT. */
const WHEEL_STEP = 40;

const overlaySx = { position: 'absolute', zIndex: 1, bgcolor: 'rgba(11,15,20,0.72)', borderRadius: 1 } as const;

type Load = { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; set: DicomImageSet };

function ArchiveViewer({ studyInstanceUid, description, source }: { studyInstanceUid: string; description: string; source: DicomImageSource }) {
  const [load, setLoad] = useState<Load>({ status: 'loading' });
  // The phantom (calibrated) layer of a synthetic study stays hidden until asked for.
  const [showCalibrated, setShowCalibrated] = useState(false);
  const [seriesIndex, setSeriesIndex] = useState(0);
  const [position, setPosition] = useState(0);
  const [ctWindow, setCtWindow] = useState<CtWindow>('soft');
  const [failed, setFailed] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const wheel = useRef(0);

  useEffect(() => {
    let live = true;
    setLoad({ status: 'loading' });
    source.load(studyInstanceUid).then(
      (set) => {
        if (!live) return;
        const shown = visibleSeries(set, false);
        const first = shown.length ? defaultSeriesIndex(shown) : 0;
        const count = shown[first] ? frames(shown[first]) : 0;
        setShowCalibrated(false);
        setSeriesIndex(first);
        // A CT opens mid-stack, where the anatomy is; other studies at their first image.
        setPosition(shown[first]?.modality === 'CT' ? Math.floor(count / 2) : 0);
        setLoad({ status: 'ready', set });
      },
      (error: Error) => live && setLoad({ status: 'error', message: error.message }),
    );
    return () => {
      live = false;
    };
  }, [studyInstanceUid, source, attempt]);

  const shown = load.status === 'ready' ? visibleSeries(load.set, showCalibrated) : [];
  const series = shown[seriesIndex];
  // One entry per displayable image: each frame of each instance, in instance order.
  const images = useMemo(
    () => series?.instances.flatMap((instance) => Array.from({ length: instance.numberOfFrames }, (_, f) => ({ instance, frame: f + 1 }))) ?? [],
    [series],
  );
  const isCt = series?.modality === 'CT';
  const urlAt = (index: number) => {
    const image = images[index];
    if (!series || !image) return '';
    const window = isCt ? CT_WINDOWS[ctWindow] : undefined;
    return source.imageUrl({
      studyInstanceUid,
      seriesInstanceUid: series.seriesInstanceUid,
      sopInstanceUid: image.instance.sopInstanceUid,
      frame: image.frame,
      ...(window ? { window: { center: window.center, width: window.width } } : {}),
    });
  };
  const current = Math.min(position, Math.max(images.length - 1, 0));
  const src = urlAt(current);

  // Warm the neighbours so stepping through a stack does not flash.
  useEffect(() => {
    for (const index of [current - 1, current + 1]) {
      const url = urlAt(index);
      if (url) new Image().src = url;
    }
    // urlAt is derived from the values below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [current, images, ctWindow]);

  if (load.status === 'loading') return <Frame><FrameText>Loading images from the WintEHR image archive…</FrameText></Frame>;
  if (load.status === 'error') {
    const offline = /unreachable|failed to fetch|network/i.test(load.message);
    return (
      <Frame>
        <Box component="div" sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 1 }}>
          <FrameText>{offline ? 'The WintEHR image archive is not reachable.' : 'The images could not be loaded.'}</FrameText>
          <Button size="small" variant="outlined" onClick={() => setAttempt((n) => n + 1)}>Retry</Button>
        </Box>
      </Frame>
    );
  }
  if (!series || images.length === 0) return <Frame><FrameText>The WintEHR image archive has no images for this study.</FrameText></Frame>;

  const step = (delta: number) => {
    setFailed(null);
    setPosition(Math.max(0, Math.min(images.length - 1, current + delta)));
  };
  const onWheel = (event: WheelEvent) => {
    if (images.length < 2) return;
    wheel.current += event.deltaY;
    const steps = Math.trunc(wheel.current / WHEEL_STEP);
    if (steps) {
      wheel.current -= steps * WHEEL_STEP;
      step(steps);
    }
  };
  const multiFrame = series.instances.length === 1 && images.length > 1;
  const counter = `${multiFrame ? 'Frame' : 'Image'} ${current + 1} / ${images.length}`;

  return (
    <Frame>
      <Box component="div" onWheel={onWheel} sx={{ position: 'absolute', inset: 0 }}>
        {failed === src ? (
          <Box component="div" sx={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', px: 2 }}>
            <FrameText>This image could not be loaded from the archive.</FrameText>
          </Box>
        ) : (
          <Box
            component="img"
            src={src}
            alt={`${description}, ${series.modality} ${counter.toLowerCase()}`}
            onError={() => setFailed(src)}
            sx={{ width: '100%', height: '100%', objectFit: 'contain', display: 'block' }}
          />
        )}
      </Box>

      {/* One row that scrolls sideways, so six echo views do not cover a 220 px frame; the CT window toggle keeps the top-right corner. */}
      {(shown.length > 1 || hasHiddenLayer(load.set)) && (
        <Box component="div" sx={{ ...overlaySx, top: 6, left: 6, maxWidth: isCt ? 'calc(100% - 150px)' : 'calc(100% - 12px)', display: 'flex', flexWrap: 'nowrap', overflowX: 'auto', gap: 0.5, p: 0.25, scrollbarWidth: 'none', '&::-webkit-scrollbar': { display: 'none' } }}>
          {shown.map((s, index) => (
            <Button
              key={s.seriesInstanceUid}
              size="small"
              variant={index === seriesIndex ? 'contained' : 'text'}
              title={s.description}
              onClick={() => {
                setFailed(null);
                setSeriesIndex(index);
                setPosition(0);
              }}
              sx={{ minWidth: 0, px: 1, py: 0, fontSize: 11, lineHeight: '20px', textTransform: 'none', flex: '0 0 auto', maxWidth: 96, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', display: 'block' }}
            >
              {seriesLabel(s, index)}
            </Button>
          ))}
          {hasHiddenLayer(load.set) && (
            <Button
              size="small"
              variant="text"
              onClick={() => {
                const next = !showCalibrated;
                const current = series?.seriesInstanceUid;
                const nextShown = visibleSeries(load.set, next);
                const keep = nextShown.findIndex((s) => s.seriesInstanceUid === current);
                setShowCalibrated(next);
                setSeriesIndex(keep >= 0 ? keep : defaultSeriesIndex(nextShown));
                if (keep < 0) setPosition(0);
                setFailed(null);
              }}
              sx={{ minWidth: 0, px: 1, py: 0, fontSize: 11, lineHeight: '20px', textTransform: 'none', color: muted, flex: '0 0 auto', whiteSpace: 'nowrap' }}
            >
              {showCalibrated ? 'Hide calibrated' : 'Show calibrated'}
            </Button>
          )}
        </Box>
      )}

      {isCt && (
        <ToggleButtonGroup
          size="small"
          exclusive
          value={ctWindow}
          onChange={(_, value: CtWindow | null) => value && setCtWindow(value)}
          aria-label="CT window"
          sx={{ ...overlaySx, top: 6, right: 6, '& .MuiToggleButton-root': { px: 1, py: 0, fontSize: 11, lineHeight: '20px', border: 0 } }}
        >
          {(Object.keys(CT_WINDOWS) as CtWindow[]).map((key) => (
            <ToggleButton key={key} value={key}>{CT_WINDOWS[key].label}</ToggleButton>
          ))}
        </ToggleButtonGroup>
      )}

      <Box component="div" sx={{ ...overlaySx, left: 6, right: 6, bottom: 6, display: 'flex', alignItems: 'center', gap: 1.5, px: 1.25 }}>
        <Typography variant="caption" sx={{ color: muted, whiteSpace: 'nowrap', minWidth: 92, textAlign: 'left' }}>{counter}</Typography>
        {layerCaption(series) && (
          <Typography variant="caption" sx={{ color: muted, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{layerCaption(series)}</Typography>
        )}
        {images.length > 1 && (
          <Slider
            size="small"
            min={0}
            max={images.length - 1}
            value={current}
            onChange={(_, value) => step((value as number) - current)}
            aria-label={multiFrame ? 'Frame' : 'Image'}
            sx={{ py: 1 }}
          />
        )}
      </Box>
    </Frame>
  );
}
