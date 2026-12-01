import { Component, Suspense, useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { Canvas } from '@react-three/fiber';
import CenterFocusStrongIcon from '@mui/icons-material/CenterFocusStrong';
import { alpha, Alert, Chip, CircularProgress, IconButton, Stack, Tooltip, Typography, useTheme } from '@mui/material';
import { anatomy, type PatientState, type VisualCommand, type VisualLayer } from '@patient4d/contracts';
import { AvatarScene, CAMERA_FOV, HOME_CAMERA_POSITION, ModelBoundary } from './AvatarScene';
import type { AnatomyModel } from './anatomyModel';
import type { AvatarMode } from './AvatarControls';
import { INK_COLOR } from './colors';
import { ReconstructionView } from './ReconstructionView';

export interface PatientAvatarProps {
  patientState: PatientState;
  selectedAnatomy: string | null;
  visualLayer: VisualLayer;
  /** Avatar or imaging-derived meshes; switched from AvatarControls, and to 'avatar' by a focus command. */
  mode: AvatarMode;
  onModeChange: (mode: AvatarMode) => void;
  /** Structures to highlight (from the user or from a validated agent command). */
  highlightedAnatomy?: string[];
  /** The most recent validated command. The avatar reacts to focus_anatomy / show_relationships / reset_view. */
  visualCommand?: VisualCommand | null;
  onAnatomySelect: (anatomyId: string | null) => void;
  onEvidenceSelect: (evidenceIds: string[]) => void;
  /** Turns a relative asset path from the contract into a loadable URL. */
  resolveAssetUrl?: (relative: string) => string;
}

class WebGLBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <Alert severity="warning" sx={{ m: 2 }}>3D view unavailable in this browser. Use the structure list in the left column.</Alert>
    ) : this.props.children;
  }
}


/**
 * The avatar. A pure view: patient state and selection in, callbacks out. It
 * never fetches data and never calls the agent (lint-enforced).
 */
/** Fades the last rows of a scrollable list to show that more are below. */
const FADE_BOTTOM = 'linear-gradient(to bottom, #000 calc(100% - 28px), transparent)';

export function PatientAvatar({
  patientState,
  selectedAnatomy,
  visualLayer,
  mode,
  onModeChange,
  highlightedAnatomy = [],
  visualCommand = null,
  onAnatomySelect,
  onEvidenceSelect,
  resolveAssetUrl = (relative) => relative,
}: PatientAvatarProps) {
  // Plain divs, not MUI Box, in this file: Box's polymorphic props combined with
  // react-three-fiber's JSX element types exceed TypeScript's union limit.
  const theme = useTheme();
  const dark = theme.palette.mode === 'dark';
  const [focus, setFocus] = useState<string[]>([]);
  const [resetToken, setResetToken] = useState(0);
  // Selected-structure findings: fade the bottom edge only while more rows are scrolled out of view.
  const findingsList = useRef<HTMLDivElement>(null);
  const [moreBelow, setMoreBelow] = useState(false);
  const updateMoreBelow = useCallback(() => {
    const el = findingsList.current;
    setMoreBelow(!!el && el.scrollHeight - el.scrollTop - el.clientHeight > 2);
  }, []);
  // The reset button returns to a clean front view: it also clears the selection, which closes the findings popup.
  const resetView = useCallback(() => { setFocus([]); setResetToken((n) => n + 1); onAnatomySelect(null); }, [onAnatomySelect]);
  const [model, setModel] = useState<AnatomyModel | null>(null);
  const [modelFailed, setModelFailed] = useState(false);
  const edgeCue = useRef<HTMLDivElement>(null);
  const markers = useRef<HTMLDivElement>(null);
  const onModelReady = useCallback((loaded: AnatomyModel) => setModel(loaded), []);
  const onModelError = useCallback(() => setModelFailed(true), []);
  // Badges and tags float over the canvas as HTML. A wheel or pinch over one would otherwise scroll or
  // zoom the page; hand it to the canvas instead so the 3D view zooms as it does everywhere else.
  useEffect(() => {
    const layer = markers.current;
    if (!layer || mode !== 'avatar') return;
    const forward = (event: WheelEvent) => {
      const canvas = layer.parentElement?.querySelector('canvas');
      if (!canvas) return;
      event.preventDefault();
      canvas.dispatchEvent(new WheelEvent('wheel', event));
    };
    layer.addEventListener('wheel', forward, { passive: false });
    return () => layer.removeEventListener('wheel', forward);
  }, [mode]);
  useEffect(() => {
    if (!visualCommand) return;
    if (visualCommand.action === 'focus_anatomy' || visualCommand.action === 'show_relationships') {
      setFocus(visualCommand.anatomyIds ?? []);
      onModeChange('avatar');
    }
    if (visualCommand.action === 'reset_view') setFocus([]);
  }, [visualCommand, onModeChange]);

  const selectedOrgan = selectedAnatomy ? patientState.organs[selectedAnatomy] : undefined;
  const selectedFindings = patientState.findings.filter((f) => selectedOrgan?.findingIds.includes(f.id));
  useEffect(() => {
    const el = findingsList.current;
    updateMoreBelow();
    if (!el) return;
    const observer = new ResizeObserver(updateMoreBelow);
    observer.observe(el);
    return () => observer.disconnect();
  }, [selectedAnatomy, selectedFindings.length, updateMoreBelow]);

  return (
    <div style={{ display: 'flex', height: '100%', minHeight: 0 }}>
      <div style={{ flex: 1, minWidth: 0, minHeight: 0, position: 'relative', background: dark ? `radial-gradient(ellipse at 50% 40%, ${alpha(theme.palette.primary.light, 0.1)} 0%, transparent 70%)` : undefined }}>
        <WebGLBoundary>
          {mode === 'avatar' ? (
            <>
              <Canvas camera={{ position: HOME_CAMERA_POSITION, fov: CAMERA_FOV, near: 0.01, far: 50 }} gl={{ stencil: true }} onPointerMissed={() => onAnatomySelect(null)}>
                <ModelBoundary onError={onModelError}>
                  <Suspense fallback={null}>
                    <AvatarScene
                      patientState={patientState}
                      layer={visualLayer}
                      selectedAnatomyId={selectedAnatomy}
                      highlightedAnatomyIds={highlightedAnatomy}
                      focusAnatomyIds={focus}
                      resetToken={resetToken}
                      onAnatomySelect={onAnatomySelect}
                      onModelReady={onModelReady}
                      edgeCue={edgeCue}
                      markers={markers}
                      dark={dark}
                    />
                  </Suspense>
                </ModelBoundary>
              </Canvas>
              {model && (
                <Tooltip title="Reset view: front view, default zoom" placement="left">
                  <IconButton
                    size="small"
                    aria-label="Reset view"
                    onClick={resetView}
                    sx={{ position: 'absolute', top: 8, right: 8, zIndex: 1, bgcolor: 'background.paper', border: 1, borderColor: 'divider', '&:hover': { bgcolor: 'background.paper' } }}
                  >
                    <CenterFocusStrongIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              )}
              {/* Information-gap badges and trajectory tags, positioned by the scene. Only the badges take clicks. */}
              <div ref={markers} style={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }} />
              {/* Shown by the scene at the canvas edge when the selected structure is off screen; the arrow points to it. */}
              <div
                ref={edgeCue}
                role="status"
                style={{ display: 'none', position: 'absolute', alignItems: 'center', gap: 4, padding: '2px 8px', borderRadius: 12, background: '#ffffff', border: `2px solid ${INK_COLOR}`, color: INK_COLOR, fontSize: 12, whiteSpace: 'nowrap', pointerEvents: 'none' }}
              >
                <span aria-hidden style={{ display: 'inline-block', transform: 'rotate(var(--p4d-cue-angle, 0rad))' }}>➜</span>
                {selectedAnatomy ? `${anatomy.label(selectedAnatomy)} (off screen)` : ''}
              </div>
              {!model && !modelFailed && (
                <Stack direction="row" spacing={1} alignItems="center" role="status" sx={{ position: 'absolute', inset: 0, justifyContent: 'center', pointerEvents: 'none' }}>
                  <CircularProgress size={20} />
                  <Typography variant="body2" color="text.secondary">Loading anatomy model…</Typography>
                </Stack>
              )}
              {modelFailed && (
                <Alert severity="error" sx={{ position: 'absolute', top: 8, left: 8, right: 8 }}>
                  Could not load the anatomy model. Use the structure list in the left column.
                </Alert>
              )}
            </>
          ) : (
            <ReconstructionView patientState={patientState} resolveAssetUrl={resolveAssetUrl} />
          )}
        </WebGLBoundary>
              {selectedAnatomy && (
                // Floats over the bottom of the 3D view so opening it never resizes the canvas. Sized to its
                // findings (up to 40%); padding outside the scroll area; the list fades out when more rows are below.
                <div onPointerDown={(e) => e.stopPropagation()} style={{ position: 'absolute', left: 8, right: 8, bottom: 8, zIndex: 2, padding: '8px 12px 12px', maxHeight: '40%', display: 'flex', flexDirection: 'column', background: theme.palette.background.paper, border: `1px solid ${theme.palette.divider}`, borderRadius: 8, boxShadow: theme.shadows[3] }}>
                  <Typography variant="subtitle2">{anatomy.label(selectedAnatomy)}</Typography>
                  <div
                    ref={findingsList}
                    onScroll={updateMoreBelow}
                    style={{ minHeight: 0, overflow: 'auto', ...(moreBelow ? { maskImage: FADE_BOTTOM, WebkitMaskImage: FADE_BOTTOM } : {}) }}
                  >
                  {!selectedFindings.length ? (
                    <Typography variant="body2" color="text.secondary">No findings recorded. Not assessed is not the same as normal.</Typography>
                  ) : (
                    selectedFindings.map((finding) => (
                      <Stack key={finding.id} direction="row" spacing={1} alignItems="center" sx={{ py: 0.25 }}>
                        <Chip size="small" variant="outlined" label={finding.evidenceStatus.replace('_', ' ')} />
                        <Typography variant="body2" sx={{ flex: 1 }}>{finding.label}</Typography>
                        <Chip size="small" label="Source" onClick={() => onEvidenceSelect(finding.evidenceIds)} clickable />
                      </Stack>
                    ))
                  )}
                  </div>
                </div>
              )}
      </div>

    </div>
  );
}
