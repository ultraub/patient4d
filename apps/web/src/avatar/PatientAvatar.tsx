import { Component, useEffect, useState, type ReactNode } from 'react';
import { Canvas } from '@react-three/fiber';
import { Alert, Chip, Stack, ToggleButton, ToggleButtonGroup, Tooltip, Typography, useTheme } from '@mui/material';
import { anatomy, type PatientState, type VisualCommand, type VisualLayer } from '@patient4d/contracts';
import { AvatarScene } from './AvatarScene';
import { LEGENDS, organStyle } from './colors';
import { ReconstructionView } from './ReconstructionView';
import { SCHEMATIC_PARTS } from './schematicLayout';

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

class WebGLBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <Alert severity="warning" sx={{ m: 2 }}>3D view unavailable in this browser. Use the structure list below.</Alert>
    ) : this.props.children;
  }
}

const DRAWN = [...new Set(SCHEMATIC_PARTS.filter((p) => !p.container).map((p) => p.anatomyId))];

/**
 * The avatar. A pure view: patient state and selection in, callbacks out. It
 * never fetches data and never calls the agent (lint-enforced).
 */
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

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ px: 1, py: 0.5, flexWrap: 'wrap', rowGap: 0.5 }}>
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
        {mode === 'avatar' && (
          <Stack direction="row" spacing={1} sx={{ ml: 'auto', flexWrap: 'wrap' }}>
            {LEGENDS[visualLayer].map((item) => (
              <Stack key={item.label} direction="row" spacing={0.5} alignItems="center">
                <span style={{ width: 10, height: 10, borderRadius: '50%', background: item.color, display: 'inline-block' }} />
                <Typography variant="caption">{item.label}</Typography>
              </Stack>
            ))}
          </Stack>
        )}
      </Stack>

      <div style={{ flex: 1, minHeight: 0, position: 'relative' }}>
        <WebGLBoundary>
          {mode === 'avatar' ? (
            <>
              <Canvas camera={{ position: [0, 0.25, 3.1], fov: 40 }} onPointerMissed={() => onAnatomySelect(null)}>
                <AvatarScene
                  patientState={patientState}
                  layer={visualLayer}
                  selectedAnatomyId={selectedAnatomy}
                  highlightedAnatomyIds={highlightedAnatomy}
                  focusAnatomyIds={focus}
                  onAnatomySelect={onAnatomySelect}
                />
              </Canvas>
              <Typography variant="caption" color="text.secondary" sx={{ position: 'absolute', left: 8, bottom: 6 }}>
                Schematic diagram, not patient anatomy. Viewer&apos;s right is the patient&apos;s left.
              </Typography>
            </>
          ) : (
            <ReconstructionView patientState={patientState} resolveAssetUrl={resolveAssetUrl} />
          )}
        </WebGLBoundary>
      </div>

      {/* Structure list: keyboard-accessible selection and the fallback when WebGL is unavailable. */}
      <Stack direction="row" spacing={0.5} sx={{ px: 1, py: 0.5, flexWrap: 'wrap', rowGap: 0.5 }} aria-label="anatomical structures">
        {DRAWN.map((id) => {
          const style = organStyle(patientState.organs[id], visualLayer);
          const questions = patientState.organs[id]?.unresolvedQuestionIds.length ?? 0;
          return (
            <Tooltip key={id} title={`${style.label}${questions ? `, ${questions} open question(s)` : ''}`}>
              <Chip
                size="small"
                label={`${anatomy.label(id)}${questions ? ' ?' : ''}`}
                variant={selectedAnatomy === id ? 'filled' : 'outlined'}
                color={highlightedAnatomy.includes(id) ? 'warning' : 'default'}
                onClick={() => onAnatomySelect(selectedAnatomy === id ? null : id)}
                icon={<span style={{ width: 10, height: 10, borderRadius: '50%', background: style.solid ? style.color : 'transparent', border: `2px solid ${style.color}`, marginLeft: 6, boxSizing: 'border-box', display: 'inline-block' }} />}
              />
            </Tooltip>
          );
        })}
      </Stack>

      {selectedAnatomy && (
        <div style={{ padding: '8px 12px', borderTop: `1px solid ${theme.palette.divider}`, maxHeight: 150, overflow: 'auto' }}>
          <Typography variant="subtitle2">{anatomy.label(selectedAnatomy)}</Typography>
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
      )}
    </div>
  );
}
