import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react';
import { Alert, Box, Button, Chip, CircularProgress, Fab, IconButton, Paper, Stack, ThemeProvider, Tooltip, Typography } from '@mui/material';
import ChatIcon from '@mui/icons-material/Chat';
import PersonOutlineIcon from '@mui/icons-material/PersonOutline';
import ForumOutlinedIcon from '@mui/icons-material/ForumOutlined';
import CloseIcon from '@mui/icons-material/Close';
import { anatomy, type VisualCommand } from '@patient4d/contracts';
import { PatientAvatar } from '../avatar/PatientAvatar';
import { ClinicalPanel } from '../clinical/ClinicalPanel';
import { CopilotPanel } from '../copilot/CopilotPanel';
import { getDataSource } from '../data';
import { ImagingPanel } from '../imaging/ImagingPanel';
import { diffStates, useWorkspace } from '../state/workspaceStore';
// import { TimelinePanel } from '../timeline/TimelinePanel'; // timeline hidden for now
import { EvidenceDialog } from './EvidenceDialog';
import { Splitter } from './Splitter';
import { SectionIconTile } from '../ui/SectionHeader';
import { cardSx, withWorkspaceStyle } from '../ui/theme';

const SUGGESTIONS = ['Summarize the patient\'s current condition.', 'What does the latest imaging study contribute?', 'Why is this patient still hypoxic despite diuresis?'];
const POLL_MS = 5000;

/** Resizable layout: column widths and copilot size in px, clamped to these limits and remembered per browser. */
const LAYOUT_KEY = 'p4d.workspace.layout';
const LAYOUT_DEFAULTS = { left: 300, imaging: 480, copilotWidth: 400, copilotHeight: 560 };
const LIMITS = { left: [220, 520], imaging: [280, 900], copilotWidth: [300, 720], copilotHeight: [280, 900] } as const;
const MIN_AVATAR = 320;
const GUTTER = 16;
type Layout = typeof LAYOUT_DEFAULTS;
function loadLayout(): Layout {
  try {
    const saved = JSON.parse(window.localStorage.getItem(LAYOUT_KEY) ?? '{}') as Partial<Layout>;
    return { ...LAYOUT_DEFAULTS, ...saved };
  } catch {
    return { ...LAYOUT_DEFAULTS };
  }
}
function saveLayout(layout: Layout) {
  try { window.localStorage.setItem(LAYOUT_KEY, JSON.stringify(layout)); } catch { /* storage unavailable: layout just isn't remembered */ }
}
const when = (iso: string) => new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });

/**
 * The integrated workspace (workstream 5). It owns layout and wiring only:
 * each panel is one workstream's component, fed from the shared store and
 * talking back through callbacks. Replacing a panel means changing one import.
 *
 * It takes the launch context as props and knows nothing about routing, so the
 * same component is the standalone page and the WintEHR chart tab.
 */
export interface WorkspacePageProps {
  patient?: string | null;
  encounter?: string | null;
  /** CSS height of the workspace. A host that embeds it passes the space it has. */
  height?: string;
  /** True inside a host EHR's chart: the link back to the chart is redundant there. */
  embedded?: boolean;
}

export function WorkspacePage(props: WorkspacePageProps) {
  // Workspace styling layered over the host's theme, so it looks the same standalone and inside WintEHR.
  return <ThemeProvider theme={withWorkspaceStyle}><Workspace {...props} /></ThemeProvider>;
}

function Workspace({ patient = null, encounter = null, height = '100vh', embedded = false }: WorkspacePageProps) {
  const ws = useWorkspace();
  // The copilot is a floating, toggleable panel for now; its final placement is still to be decided.
  const [copilotOpen, setCopilotOpen] = useState(false);
  const [layout, setLayoutState] = useState<Layout>(loadLayout);
  const setLayout = useCallback((patch: Partial<Layout>) => setLayoutState((prev) => { const next = { ...prev, ...patch }; saveLayout(next); return next; }), []);
  // Width of the workspace, so the columns can never squeeze the avatar below MIN_AVATAR.
  const [gridWidth, setGridWidth] = useState(0);
  const observer = useRef<ResizeObserver | null>(null);
  const gridRef = useCallback((node: HTMLDivElement | null) => {
    observer.current?.disconnect();
    observer.current = null;
    if (!node) return;
    setGridWidth(node.clientWidth);
    observer.current = new ResizeObserver(([entry]) => setGridWidth(entry.contentRect.width));
    observer.current.observe(node);
  }, []);
  const data = getDataSource();
  const { init, refresh } = ws;

  // A new launch context (different patient or encounter) restarts the workspace.
  useEffect(() => { void init({ patient, encounter }); }, [init, patient, encounter]);
  // Simple polling picks up evidence introduced elsewhere (another tab, a script). No sockets needed.
  useEffect(() => {
    const timer = window.setInterval(() => { if (document.visibilityState === 'visible') void refresh(); }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [refresh]);

  const lastCommand = useMemo(() => {
    const applied = ws.commandLog.filter((entry) => entry.status === 'applied');
    return (applied[applied.length - 1]?.command as VisualCommand | undefined) ?? null;
  }, [ws.commandLog]);
  const rejected = ws.commandLog.filter((entry) => entry.status === 'rejected').slice(-1)[0];
  const diff = useMemo(() => (ws.state && ws.compareState ? diffStates(ws.compareState, ws.state) : null), [ws.state, ws.compareState]);

  if (ws.status === 'error') {
    return (
      <Box component="div" sx={{ p: 4 }}>
        <Alert severity="error" action={<Button color="inherit" onClick={() => void init({ patient, encounter })}>Retry</Button>}>
          Patient4D could not load this patient. {ws.error}
        </Alert>
      </Box>
    );
  }
  if (!ws.state || !ws.context) {
    return <Stack alignItems="center" justifyContent="center" sx={{ height }}><CircularProgress /></Stack>;
  }

  const state = ws.state;
  const nextStep = ws.steps.find((step) => !step.released);
  const highlight = (anatomyIds: string[]) => ws.runCommands([{ id: `ui-${Date.now()}`, action: 'highlight_anatomy', anatomyIds }]);

  // Each column's upper limit also leaves room for the other columns and a usable avatar.
  const room = (other: number) => (gridWidth ? gridWidth - other - MIN_AVATAR - 2 * GUTTER : Infinity);
  const leftMax = Math.max(LIMITS.left[0], Math.min(LIMITS.left[1], room(layout.imaging)));
  const imagingMax = Math.max(LIMITS.imaging[0], Math.min(LIMITS.imaging[1], room(layout.left)));
  const leftWidth = Math.min(layout.left, leftMax);
  const imagingWidth = Math.min(layout.imaging, imagingMax);
  const clampTo = (value: number, [min, max]: readonly [number, number]) => Math.round(Math.min(max, Math.max(min, value)));
  // Copilot: dragging its top-left corner resizes it (it is anchored bottom-right).
  const resizeCopilot = (event: ReactPointerEvent<HTMLDivElement>) => {
    const handle = event.currentTarget;
    handle.setPointerCapture(event.pointerId);
    const start = { x: event.clientX, y: event.clientY, width: layout.copilotWidth, height: layout.copilotHeight };
    const move = (e: PointerEvent) => setLayout({
      copilotWidth: clampTo(start.width - (e.clientX - start.x), LIMITS.copilotWidth),
      copilotHeight: clampTo(start.height - (e.clientY - start.y), LIMITS.copilotHeight),
    });
    const up = () => { handle.removeEventListener('pointermove', move); handle.removeEventListener('pointerup', up); handle.removeEventListener('pointercancel', up); };
    handle.addEventListener('pointermove', move);
    handle.addEventListener('pointerup', up);
    handle.addEventListener('pointercancel', up);
  };

  return (
    <Box
      component="div"
      ref={gridRef}
      sx={{
        position: 'relative',
        display: 'grid',
        height,
        gridTemplateRows: 'auto minmax(0, 1fr)' /* was 'auto 1fr 132px' with a full-width header and the timeline row */,
        // clinical | handle | avatar | handle | imaging
        gridTemplateColumns: `${leftWidth}px ${GUTTER}px minmax(${MIN_AVATAR}px, 1fr) ${GUTTER}px ${imagingWidth}px`,
        rowGap: 2,
        p: 2,
        bgcolor: 'background.default',
      }}
    >
      {/* Header: patient, status tags and demo controls, stacked in the left column so the avatar can run full height */}
      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), gridColumn: '1', gridRow: '1', px: 2, py: 1.5, maxHeight: '45vh', overflow: 'auto' })}>
        <Stack spacing={1}>
          <Typography variant="overline" color="primary" sx={{ lineHeight: 1 }}>Patient4D</Typography>
          <Stack direction="row" spacing={1.5} alignItems="center">
            <SectionIconTile><PersonOutlineIcon /></SectionIconTile>
            <Box component="div" sx={{ minWidth: 0 }}>
            <Typography component="h1" sx={{ fontWeight: 700, fontSize: '1.125rem', letterSpacing: '-0.01em', lineHeight: 1.3 }}>{state.demographics.name}</Typography>
          <Typography variant="body2" color="text.secondary">
            {[state.demographics.ageYears != null ? `${state.demographics.ageYears} y` : null, state.demographics.sex, state.demographics.mrn].filter(Boolean).join(' · ')}
          </Typography>
            </Box>
          </Stack>
          <Stack direction="row" flexWrap="wrap" gap={0.5}>
            {state.encounterId && <Chip size="small" variant="outlined" label={`Encounter ${state.encounterId}`} />}
            {state.synthetic && <Chip size="small" color="warning" label="Synthetic patient" />}
            <Chip size="small" color={state.isHistorical ? 'warning' : 'default'} label={`${state.isHistorical ? 'Viewing as of' : 'As of'} ${when(state.asOf)}`} />
            <Tooltip title="Increases every time the derived patient state changes"><Chip size="small" variant="outlined" label={`State v${state.version}`} /></Tooltip>
            <Chip size="small" variant="outlined" label={data.kind === 'fixtures' ? 'Fixture mode (no backend)' : `Source: ${state.source ?? 'api'}`} />
          </Stack>
          <Stack direction="row" flexWrap="wrap" gap={0.75} alignItems="center" sx={{ pt: 1, borderTop: 1, borderColor: 'divider' }}>
            {nextStep ? (
              <Button size="small" variant="contained" disabled={ws.busy} onClick={() => void ws.release(nextStep)}>
                {ws.busy ? 'Processing…' : `Introduce: ${nextStep.label}`}
              </Button>
            ) : ws.steps.length > 0 ? (
              <Chip size="small" label="All demo evidence introduced" />
            ) : null}
            {ws.steps.some((step) => step.released) && <Button size="small" onClick={() => void ws.resetDemo()}>Reset demo</Button>}
            {ws.context.returnUrl && !embedded && <Button size="small" href={ws.context.returnUrl} target="_top">Back to WintEHR chart</Button>}
          </Stack>
        </Stack>
        {ws.notice && <Alert severity="warning" onClose={ws.dismissNotice} sx={{ mt: 1, py: 0 }}>{ws.notice}</Alert>}
        {rejected && <Alert severity="info" sx={{ mt: 1, py: 0 }}>A view command was ignored: {rejected.reason}</Alert>}
        {diff && (
          <Alert severity="info" sx={{ mt: 1, py: 0 }}>
            Changes since the comparison timepoint:{' '}
            {[
              ...diff.studies.map((s) => `new study ${s.description}`),
              ...diff.questions.map((q) => `“${q.question.question}” ${q.before?.replace('_', ' ')} → ${q.question.status.replace('_', ' ')}`),
              ...diff.organs.slice(0, 6).map((o) => `${anatomy.label(o.anatomyId)} ${o.from.severity} → ${o.to.severity}`),
            ].join('; ') || 'none'}
          </Alert>
        )}
      </Paper>

      {/* Left: clinical state, below the header */}
      {/* overflow stays visible so the cards' shadows are not clipped square at the corners;
          the lists inside scroll on their own. */}
      <Box component="div" sx={{ gridColumn: '1', gridRow: '2', minHeight: 0 }}>
        <ClinicalPanel patientState={state} selectedAnatomy={ws.view.selectedAnatomyId} onAnatomySelect={ws.selectAnatomy} onEvidenceSelect={ws.openEvidence} onHighlight={highlight} />
      </Box>

      <Splitter gridColumn="2" label="Resize clinical column" value={leftWidth} min={LIMITS.left[0]} max={leftMax} direction={1} onChange={(left) => setLayout({ left })} onReset={() => setLayout({ left: LAYOUT_DEFAULTS.left })} />

      {/* Centre: avatar, full height */}
      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), gridColumn: '3', gridRow: '1 / -1', minHeight: 0, overflow: 'hidden' })}>
        <PatientAvatar
          patientState={state}
          selectedAnatomy={ws.view.selectedAnatomyId}
          visualLayer={ws.view.layer}
          highlightedAnatomy={ws.view.highlightedAnatomyIds}
          visualCommand={lastCommand}
          onAnatomySelect={ws.selectAnatomy}
          onEvidenceSelect={ws.openEvidence}
          onLayerChange={ws.setLayer}
          resolveAssetUrl={(relative) => data.fileUrl(relative)}
        />
      </Paper>

      <Splitter gridColumn="4" label="Resize imaging column" value={imagingWidth} min={LIMITS.imaging[0]} max={imagingMax} direction={-1} onChange={(imaging) => setLayout({ imaging })} onReset={() => setLayout({ imaging: LAYOUT_DEFAULTS.imaging })} />

      {/* Right: imaging, full height */}
      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), gridColumn: '5', gridRow: '1 / -1', minHeight: 0, overflow: 'hidden' })}>
        <ImagingPanel patientState={state} activeStudyId={ws.view.activeStudyId} onStudySelect={ws.openStudy} onEvidenceSelect={ws.openEvidence} onHighlight={highlight} resolveAssetUrl={(relative) => data.fileUrl(relative)} />
      </Paper>

      {/* Copilot: floating panel toggled by the button in the bottom-right corner.
          Kept mounted while closed so a half-typed question survives. */}
      <Paper
        elevation={0}
        sx={{ border: 1, borderColor: 'divider', borderRadius: 2.25, boxShadow: 8, display: copilotOpen ? 'flex' : 'none', flexDirection: 'column', position: 'absolute', right: 16, bottom: 80, width: layout.copilotWidth, height: layout.copilotHeight, maxWidth: 'calc(100% - 32px)', maxHeight: 'calc(100% - 96px)', zIndex: 10, overflow: 'hidden' }}
      >
        <Box
          component="div"
          role="separator"
          aria-label="Resize copilot"
          title="Drag to resize, double-click to reset"
          onPointerDown={resizeCopilot}
          onDoubleClick={() => setLayout({ copilotWidth: LAYOUT_DEFAULTS.copilotWidth, copilotHeight: LAYOUT_DEFAULTS.copilotHeight })}
          sx={{ position: 'absolute', top: 0, left: 0, width: 16, height: 16, cursor: 'nwse-resize', touchAction: 'none', zIndex: 1, borderTop: 3, borderLeft: 3, borderColor: 'divider', borderTopLeftRadius: 4, '&:hover': { borderColor: 'primary.main' } }}
        />
        <Stack direction="row" alignItems="center" spacing={1.5} sx={{ pl: 2.5, pr: 1.5, py: 1.5, borderBottom: 1, borderColor: 'divider' }}>
          <SectionIconTile size={32}><ForumOutlinedIcon /></SectionIconTile>
          <Typography component="h2" sx={{ flex: 1, fontWeight: 700, fontSize: '1rem', letterSpacing: '-0.01em' }}>Copilot</Typography>
          <IconButton size="small" aria-label="Close copilot" onClick={() => setCopilotOpen(false)}><CloseIcon fontSize="small" /></IconButton>
        </Stack>
        <Box component="div" sx={{ flex: 1, minHeight: 0, overflow: 'hidden' }}>
          <CopilotPanel messages={ws.messages} currentVersion={ws.latestVersion} asking={ws.asking} suggestions={SUGGESTIONS} onAsk={(q) => void ws.ask(q)} onEvidenceSelect={ws.openEvidence} onRunCommands={ws.runCommands} />
        </Box>
      </Paper>
      <Tooltip title={copilotOpen ? 'Hide copilot' : 'Ask the copilot'}>
        <Fab color="primary" size="medium" aria-label={copilotOpen ? 'Hide copilot' : 'Open copilot'} onClick={() => setCopilotOpen((open) => !open)} sx={{ position: 'absolute', right: 16, bottom: 16, zIndex: 11 }}>
          {copilotOpen ? <CloseIcon /> : <ChatIcon />}
        </Fab>
      </Tooltip>

      {/* Bottom: timeline. Hidden for now; may be moved or replaced later.
      <Paper variant="outlined" sx={{ gridColumn: '1 / -1', minHeight: 0, overflow: 'hidden' }}>
        <TimelinePanel events={ws.timeline} timepoint={ws.view.timepoint} compareTimepoint={ws.view.compareTimepoint} onTimepointChange={(t, c) => void ws.setTimepoint(t, c)} onStudySelect={ws.openStudy} />
      </Paper>
      */}

      <EvidenceDialog state={state} evidenceIds={ws.view.activeEvidenceIds} chartUrl={ws.context.returnUrl} onClose={() => ws.openEvidence([])} onOpenStudy={ws.openStudy} />
    </Box>
  );
}
