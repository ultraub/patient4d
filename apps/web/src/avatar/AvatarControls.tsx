import type { ReactNode } from 'react';
import { Chip, ToggleButton, ToggleButtonGroup, Tooltip, Typography, useTheme } from '@mui/material';
import { anatomy, type PatientState, type VisualLayer } from '@patient4d/contracts';
import { LISTED_IDS } from './anatomyModel';
import { LEGENDS, markerLegend, organStyle, outlineLegend, swatchStyle } from './colors';
import { SNAP_ITEM, SNAP_LIST } from '../ui/useSnapToItems';
import { referenceCaption } from './referenceModel';

export type AvatarMode = 'avatar' | 'reconstruction';

export interface AvatarControlsProps {
  patientState: PatientState;
  mode: AvatarMode;
  onModeChange: (mode: AvatarMode) => void;
  visualLayer: VisualLayer;
  onLayerChange?: (layer: VisualLayer) => void;
  selectedAnatomy: string | null;
  highlightedAnatomy?: string[];
  onAnatomySelect: (anatomyId: string | null) => void;
}

const LEGEND_ROW = { display: 'flex', flexWrap: 'wrap', alignItems: 'center', columnGap: 14, rowGap: 6 } as const;

/** One legend item: the swatch centred in a fixed-width slot, then its label. */
function LegendEntry({ label, children }: { label: string; children: ReactNode }) {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, whiteSpace: 'nowrap' }}>
      <span style={{ display: 'inline-flex', justifyContent: 'center', minWidth: 14 }}>{children}</span>
      <Typography variant="caption" color="text.secondary" sx={{ lineHeight: 1.2 }}>{label}</Typography>
    </span>
  );
}

/**
 * The avatar's controls, drawn outside the 3D view so the model gets the whole centre panel: view mode,
 * overlay layer, legend and the structure list (keyboard-accessible selection, and the fallback when
 * WebGL is unavailable). A pure view like PatientAvatar: state in, callbacks out.
 */
export function AvatarControls({
  patientState,
  mode,
  visualLayer,
  onLayerChange,
  selectedAnatomy,
  highlightedAnatomy = [],
  onAnatomySelect,
}: AvatarControlsProps) {
  // Plain divs, not MUI Box: see PatientAvatar (TypeScript union limit with react-three-fiber's JSX types).
  const theme = useTheme();

  return (
    <div style={{ display: 'flex', flexDirection: 'column', flex: 1, minHeight: 0 }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, padding: '10px 12px', flexShrink: 0 }}>
        {/* The Avatar / Imaging-derived toggle is hidden until real CT-derived meshes exist (the current ones
            are placeholders). ReconstructionView and the mode plumbing stay; re-add the toggle here with
            onModeChange. */}
        {mode === 'avatar' && (
          <ToggleButtonGroup size="small" exclusive fullWidth value={visualLayer} onChange={(_, v) => v && onLayerChange?.(v)} aria-label="overlay layer">
            <ToggleButton value="severity">Severity</ToggleButton>
            <ToggleButton value="trajectory">Trajectory</ToggleButton>
            <ToggleButton value="uncertainty">Uncertainty</ToggleButton>
          </ToggleButtonGroup>
        )}
      </div>

      {/* Legend, structure list and caption scroll together below the layer toggle, so nothing is cut off
          when the column is short. */}
      <div {...SNAP_LIST} style={{ flex: 1, minHeight: 0, overflowY: 'auto', borderTop: `1px solid ${theme.palette.divider}` }}>
        {/* Legend: fills first, then outlines and markers. */}
        {mode === 'avatar' && (
          <div {...SNAP_ITEM} aria-label="legend" style={{ display: 'flex', flexDirection: 'column', gap: 6, padding: '10px 16px' }}>
            <div style={LEGEND_ROW}>
              {LEGENDS[visualLayer].map((item) => (
                <LegendEntry key={item.label} label={item.label}>
                  <span aria-hidden style={swatchStyle(item.color, item.pattern)} />
                </LegendEntry>
              ))}
            </div>
            <div style={LEGEND_ROW}>
              {[...outlineLegend(), ...markerLegend(visualLayer)].map((item) => (
                <LegendEntry key={item.label} label={item.label}>
                  <span aria-hidden style={item.swatch}>{item.text}</span>
                </LegendEntry>
              ))}
            </div>
          </div>
        )}

        {/* Structure list: chips wrap to the column's width. */}
        <div
          aria-label="anatomical structures"
          style={{ display: 'flex', flexWrap: 'wrap', alignContent: 'flex-start', gap: 4, padding: '10px 12px', borderTop: `1px solid ${theme.palette.divider}` }}
        >
          {LISTED_IDS.map((id) => {
            const style = organStyle(patientState.organs[id], visualLayer);
            const questions = patientState.organs[id]?.unresolvedQuestionIds.length ?? 0;
            return (
              <Tooltip key={id} title={`${style.label}${questions ? `, ${questions} open question(s)` : ''}`}>
                <Chip
                  {...SNAP_ITEM}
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
        </div>

        {/* The generic-anatomy label sits here, out of the 3D view, so it never covers the model. */}
        {mode === 'avatar' && (
          <Typography {...SNAP_ITEM} variant="caption" color="text.secondary" component="div" sx={{ px: 2, pt: 0.75, pb: 1.25, lineHeight: 1.3, borderTop: 1, borderColor: 'divider' }}>
            {referenceCaption(patientState.demographics?.sex)}
          </Typography>
        )}
      </div>
    </div>
  );
}
