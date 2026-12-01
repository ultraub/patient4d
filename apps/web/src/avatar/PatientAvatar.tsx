import { Component, Suspense, useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Canvas } from '@react-three/fiber';
import CenterFocusStrongIcon from '@mui/icons-material/CenterFocusStrong';
import { Alert, Chip, CircularProgress, IconButton, Stack, ToggleButton, ToggleButtonGroup, Tooltip, Typography, useTheme } from '@mui/material';
import { anatomy, type PatientState, type VisualCommand, type VisualLayer } from '@patient4d/contracts';
import { AvatarScene, CAMERA_FOV, HOME_CAMERA_POSITION, ModelBoundary } from './AvatarScene';
import { LISTED_IDS, type AnatomyModel } from './anatomyModel';
import { heartOutlineStyle, INK_COLOR, LEGENDS, markerLegend, organStyle, outlineLegend, swatchStyle } from './colors';
import { ReconstructionView } from './ReconstructionView';

export interface PatientAvatarProps {
  patientState: PatientState;
  selectedAnatomy: string | null;
  visualLayer: VisualLayer;
  /** Structures to pulse (from the user or from a validated agent command). */
  highlightedAnatomy?: string[];
  /** The most recent validated command. The avatar reacts to focus_anatomy / show_relationships / reset_view. */
  visualCommand?: VisualCommand | null;
  onAnatomySelect: (anatomyId: string | null) => void;
  onEvidenceSelect: (evidenceIds: string[]) => void;
  onLayerChange?: (layer: VisualLayer) => void;
  /** Turns a relative asset path from the contract into a loadable URL. */
  resolveAssetUrl?: (relative: string) => string;
}

/**
 * DEVELOPMENT ONLY: invented severities and trajectories for the heart's parts, to see how the
 * colour encoding looks. Never patient data; the toggle does not exist in a production build.
 */
const PREVIEW_HEART: Record<string, Pick<PatientState['organs'][string], 'severity' | 'trajectory' | 'assessment'>> = {
  'heart.left_ventricle': { severity: 'severe', trajectory: 'worsening', assessment: 'assessed' },
  'heart.right_ventricle': { severity: 'mild', trajectory: 'stable', assessment: 'partially_assessed' },
  'heart.left_atrium': { severity: 'moderate', trajectory: 'worsening', assessment: 'partially_assessed' },
  'heart.right_atrium': { severity: 'normal', trajectory: 'stable', assessment: 'assessed' },
  'heart.mitral_valve': { severity: 'moderate', trajectory: 'improving', assessment: 'partially_assessed' },
  'heart.aortic_valve': { severity: 'unknown', trajectory: 'unknown', assessment: 'partially_assessed' },
};
function withPreviewHeart(state: PatientState): PatientState {
  const organs = { ...state.organs };
  for (const [id, preview] of Object.entries(PREVIEW_HEART)) {
    const base = organs[id] ?? { anatomyId: id, findingIds: [], unresolvedQuestionIds: [], severity: 'unknown', trajectory: 'unknown', assessment: 'not_assessed' };
    organs[id] = { ...base, ...preview, findingIds: base.findingIds.length ? base.findingIds : ['colour-preview'] };
  }
  return { ...state, organs };
}

class WebGLBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <Alert severity="warning" sx={{ m: 2 }}>3D view unavailable in this browser. Use the structure list on the right.</Alert>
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
  highlightedAnatomy = [],
  visualCommand = null,
  onAnatomySelect,
  onEvidenceSelect,
  onLayerChange,
  resolveAssetUrl = (relative) => relative,
}: PatientAvatarProps) {
  // Plain divs, not MUI Box, in this file: Box's polymorphic props combined with
  // react-three-fiber's JSX element types exceed TypeScript's union limit.
  const theme = useTheme();
  const [mode, setMode] = useState<'avatar' | 'reconstruction'>('avatar');
  const [focus, setFocus] = useState<string[]>([]);
  const [resetToken, setResetToken] = useState(0);
  // Selected-structure findings: fade the bottom edge only while more rows are scrolled out of view.
  const findingsList = useRef<HTMLDivElement>(null);
  const [moreBelow, setMoreBelow] = useState(false);
  const updateMoreBelow = useCallback(() => {
    const el = findingsList.current;
    setMoreBelow(!!el && el.scrollHeight - el.scrollTop - el.clientHeight > 2);
  }, []);
  const resetView = useCallback(() => { setFocus([]); setResetToken((n) => n + 1); }, []);
  const [model, setModel] = useState<AnatomyModel | null>(null);
  const [modelFailed, setModelFailed] = useState(false);
  const [colourPreview, setColourPreview] = useState(false);
  const edgeCue = useRef<HTMLDivElement>(null);
  const markers = useRef<HTMLDivElement>(null);
  const shownState = useMemo(() => (import.meta.env.DEV && colourPreview ? withPreviewHeart(patientState) : patientState), [colourPreview, patientState]);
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
      setMode('avatar');
    }
    if (visualCommand.action === 'reset_view') setFocus([]);
  }, [visualCommand]);

  const meshCount = Object.values(patientState.organs).filter((o) => o.geometry?.type === 'patient_specific').length;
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
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ px: 1.5, py: 1.5, flexWrap: 'wrap', rowGap: 1 }}>
        <ToggleButtonGroup size="small" exclusive value={mode} onChange={(_, v) => v && setMode(v)}>
          <ToggleButton value="avatar">Avatar</ToggleButton>
          <ToggleButton value="reconstruction" disabled={!meshCount}>Imaging-derived ({meshCount})</ToggleButton>
        </ToggleButtonGroup>
        {mode === 'avatar' && (
          <ToggleButtonGroup size="small" exclusive value={visualLayer} onChange={(_, v) => v && onLayerChange?.(v)} aria-label="overlay layer">
            <ToggleButton value="severity">Severity</ToggleButton>
            <ToggleButton value="trajectory">Trajectory</ToggleButton>
            <ToggleButton value="uncertainty">Uncertainty</ToggleButton>
          </ToggleButtonGroup>
        )}
        {import.meta.env.DEV && mode === 'avatar' && (
          <Tooltip title="Development only: paints the heart's parts with invented values to preview the colours">
            <ToggleButton size="small" value="preview" selected={colourPreview} color="warning" onChange={() => setColourPreview((on) => !on)}>
              Colour preview
            </ToggleButton>
          </Tooltip>
        )}
        {mode === 'avatar' && (
          <Stack direction="row" spacing={1} sx={{ ml: 'auto', flexWrap: 'wrap', rowGap: 0 }}>
            {LEGENDS[visualLayer].map((item) => (
              <Stack key={item.label} direction="row" spacing={0.5} alignItems="center">
                <span aria-hidden style={swatchStyle(item.color, item.pattern)} />
                <Typography variant="caption">{item.label}</Typography>
              </Stack>
            ))}
            {[...outlineLegend(heartOutlineStyle(shownState.organs.heart, visualLayer)), ...markerLegend(visualLayer)].map((item) => (
              <Stack key={item.label} direction="row" spacing={0.5} alignItems="center">
                <span aria-hidden style={item.swatch}>{item.text}</span>
                <Typography variant="caption">{item.label}</Typography>
              </Stack>
            ))}
          </Stack>
        )}
      </Stack>

      {/* Canvas and structure list side by side, so the 3D view gets the panel's full height. */}
      <div style={{ flex: 1, minHeight: 0, display: 'flex', borderTop: `1px solid ${theme.palette.divider}` }}>
      <div style={{ flex: 1, minWidth: 0, minHeight: 0, position: 'relative' }}>
        <WebGLBoundary>
          {mode === 'avatar' ? (
            <>
              <Canvas camera={{ position: HOME_CAMERA_POSITION, fov: CAMERA_FOV, near: 0.01, far: 50 }} gl={{ stencil: true }} onPointerMissed={() => onAnatomySelect(null)}>
                <ModelBoundary onError={onModelError}>
                  <Suspense fallback={null}>
                    <AvatarScene
                      patientState={shownState}
                      layer={visualLayer}
                      selectedAnatomyId={selectedAnatomy}
                      highlightedAnatomyIds={highlightedAnatomy}
                      focusAnatomyIds={focus}
                      resetToken={resetToken}
                      onAnatomySelect={onAnatomySelect}
                      onModelReady={onModelReady}
                      edgeCue={edgeCue}
                      markers={markers}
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
              {import.meta.env.DEV && colourPreview && (
                <Alert severity="warning" sx={{ position: 'absolute', bottom: 8, left: 8, right: 8, py: 0, pointerEvents: 'none' }}>
                  Colour preview: heart colours are invented, not patient data.
                </Alert>
              )}
              {modelFailed && (
                <Alert severity="error" sx={{ position: 'absolute', top: 8, left: 8, right: 8 }}>
                  Could not load the anatomy model. Use the structure list on the right.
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

      {/* Structure list: keyboard-accessible selection and the fallback when WebGL is unavailable. */}
      <Stack spacing={0.5} alignItems="flex-start" sx={{ width: 170, flexShrink: 0, overflowY: 'auto', px: 1, pt: 0.5, pb: 1.5, borderLeft: 1, borderColor: 'divider' }} aria-label="anatomical structures">
        {LISTED_IDS.map((id) => {
          const style = organStyle(shownState.organs[id], visualLayer);
          const questions = shownState.organs[id]?.unresolvedQuestionIds.length ?? 0;
          return (
            <Tooltip key={id} title={`${style.label}${questions ? `, ${questions} open question(s)` : ''}`}>
              <Chip
                size="small"
                label={`${anatomy.label(id)}${questions ? ' ?' : ''}`}
                variant={selectedAnatomy === id ? 'filled' : 'outlined'}
                color={highlightedAnatomy.includes(id) ? 'warning' : 'default'}
                onClick={() => onAnatomySelect(selectedAnatomy === id ? null : id)}
                icon={<span aria-hidden style={{ ...swatchStyle(style.color, style.pattern, 10), marginLeft: 6 }} />}
              />
            </Tooltip>
          );
        })}
        {/* The generic-anatomy label sits here, out of the 3D view, so it never covers the model. */}
        {mode === 'avatar' && (
          <Typography variant="caption" color="text.secondary" sx={{ mt: 'auto !important', pt: 1, lineHeight: 1.3 }}>
            Generic reference anatomy, not this patient&apos;s. Anatomy: HRA 3D Reference Object Library (male v1.9), CC BY 4.0, modified. Viewer&apos;s right is the patient&apos;s left.
          </Typography>
        )}
      </Stack>
      </div>
    </div>
  );
}
