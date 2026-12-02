import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react';
import { Alert, Box, Button, CircularProgress, Fab, IconButton, Paper, Stack, ThemeProvider, Tooltip, Typography } from '@mui/material';
import ChatIcon from '@mui/icons-material/Chat';
import ForumOutlinedIcon from '@mui/icons-material/ForumOutlined';
import CloseIcon from '@mui/icons-material/Close';
import { anatomy, type VisualCommand } from '@patient4d/contracts';
import { AvatarControls, type AvatarMode } from '../avatar/AvatarControls';
import { PatientAvatar } from '../avatar/PatientAvatar';
import { ClinicalPanel } from '../clinical/ClinicalPanel';
import { CopilotPanel } from '../copilot/CopilotPanel';
import { getDataSource } from '../data';
import { ImagingPanel } from '../imaging/ImagingPanel';
import { diffStates, useWorkspace } from '../state/workspaceStore';
// import { TimelinePanel } from '../timeline/TimelinePanel'; // timeline hidden for now
import { EvidenceDialog } from './EvidenceDialog';
import { Splitter } from './Splitter';
import { MIN_FILL_HEIGHT, useFillHeight } from './useFillHeight';
import { SectionIconTile } from '../ui/SectionHeader';
import { cardSx, withWorkspaceStyle } from '../ui/theme';

const SUGGESTIONS = ['Summarize the patient\'s current condition.', 'What does the latest imaging study contribute?', 'Why is this patient still hypoxic despite diuresis?'];
const POLL_MS = 5000;

/** Resizable layout: column widths and copilot size in px, clamped to these limits and remembered per browser. */
const LAYOUT_KEY = 'p4d.workspace.layout';
const LAYOUT_DEFAULTS = { left: 300, imaging: 480, copilotWidth: 400, copilotHeight: 560 };
const LIMITS = { left: [220, 520], imaging: [280, 900], copilotWidth: [300, 720], copilotHeight: [280, 900] } as const;
const MIN_AVATAR = 320;
const GUTTER = 8;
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
  /**
   * CSS height of the workspace, or 'fill': fill the visible part of the host's scroll area below
   * where the workspace starts (for hosts whose page scrolls at natural height, like WintEHR's chart).
   */
  height?: string;
  /** True inside a host EHR's chart: the link back to the chart is redundant there. */
  embedded?: boolean;
}

export function WorkspacePage({ height = '100%', ...props }: WorkspacePageProps) {
  const fill = height === 'fill';
  const [fillRef, fillHeight] = useFillHeight(fill);
  // Workspace styling layered over the host's theme, so it looks the same standalone and inside WintEHR.
  const workspace = <ThemeProvider theme={withWorkspaceStyle}><Workspace {...props} height={fill ? '100%' : height} /></ThemeProvider>;
  if (!fill) return workspace;
  return <div ref={fillRef} style={{ height: fillHeight ?? MIN_FILL_HEIGHT }}>{workspace}</div>;
}

function Workspace({ patient = null, encounter = null, height = '100%', embedded = false }: WorkspacePageProps) {
  const ws = useWorkspace();
  // The copilot is a floating, toggleable panel for now; its final placement is still to be decided.
  const [copilotOpen, setCopilotOpen] = useState(false);
  const [avatarMode, setAvatarMode] = useState<AvatarMode>('avatar');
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
  // Stable, so the image viewer does not reload a study on every poll.
  const dicom = useMemo(() => ({ load: (uid: string) => data.getDicomImageSet(uid), imageUrl: data.dicomImageUrl.bind(data) }), [data]);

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
  const returnUrl = embedded ? null : ws.context.returnUrl;
  const showBackLink = !!returnUrl;
  const hasControls = showBackLink || !!ws.notice || !!rejected || !!diff;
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
        gridTemplateRows: 'auto minmax(0, 1fr)',
        // clinical | handle | avatar | handle | imaging
        gridTemplateColumns: `${leftWidth}px ${GUTTER}px minmax(${MIN_AVATAR}px, 1fr) ${GUTTER}px ${imagingWidth}px`,
        rowGap: 1,
        p: 1,
        bgcolor: 'background.default',
      }}
    >
      {/* Notices only. Patient identity and encounter context belong to the host EHR's own banner, and new
          evidence arrives from the record (in the demo: tools/demo_feed.py), so there are no controls here. */}
      {hasControls && (
        <Paper elevation={0} sx={(t) => ({ ...cardSx(t), gridColumn: '1', gridRow: '1', px: 2, py: 1.5 })}>
          <Stack spacing={1}>
          {returnUrl && <Box component="div"><Button size="small" href={returnUrl} target="_top">Back to WintEHR chart</Button></Box>}
          {ws.notice && <Alert severity="warning" onClose={ws.dismissNotice} sx={{ py: 0 }}>{ws.notice}</Alert>}
          {rejected && <Alert severity="info" sx={{ py: 0 }}>A view command was ignored: {rejected.reason}</Alert>}
          {diff && (
            <Alert severity="info" sx={{ py: 0 }}>
              Changes since the comparison timepoint:{' '}
              {[
                ...diff.studies.map((s) => `new study ${s.description}`),
                ...diff.questions.map((q) => `“${q.question.question}” ${q.before?.replace('_', ' ')} → ${q.question.status.replace('_', ' ')}`),
                ...diff.organs.slice(0, 6).map((o) => `${anatomy.label(o.anatomyId)} ${o.from.severity} → ${o.to.severity}`),
              ].join('; ') || 'none'}
            </Alert>
          )}
          </Stack>
        </Paper>
      )}

      {/* Left: clinical state, below the header */}
      {/* overflow stays visible so the cards' shadows are not clipped square at the corners;
          the lists inside scroll on their own. */}
      <Box component="div" sx={{ gridColumn: '1', gridRow: hasControls ? '2' : '1 / -1', minHeight: 0 }}>
        <ClinicalPanel patientState={state} selectedAnatomy={ws.view.selectedAnatomyId} onAnatomySelect={ws.selectAnatomy} onEvidenceSelect={ws.openEvidence} onHighlight={highlight}>
          {/* The avatar's controls sit in this column so the 3D view gets the whole centre panel. */}
          <Paper elevation={0} sx={(t) => ({ ...cardSx(t), flex: '1 1 0', minHeight: 200, display: 'flex', flexDirection: 'column', overflow: 'hidden' })}>
            <AvatarControls
              patientState={state}
              mode={avatarMode}
              onModeChange={setAvatarMode}
              visualLayer={ws.view.layer}
              onLayerChange={ws.setLayer}
              selectedAnatomy={ws.view.selectedAnatomyId}
              highlightedAnatomy={ws.view.highlightedAnatomyIds}
              onAnatomySelect={ws.selectAnatomy}
            />
          </Paper>
        </ClinicalPanel>
      </Box>

      <Splitter gridColumn="2" label="Resize clinical column" value={leftWidth} min={LIMITS.left[0]} max={leftMax} direction={1} onChange={(left) => setLayout({ left })} onReset={() => setLayout({ left: LAYOUT_DEFAULTS.left })} />

      {/* Centre: avatar, full height */}
      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), gridColumn: '3', gridRow: '1 / -1', minHeight: 0, overflow: 'hidden', position: 'relative' })}>
        {/* Copilot toggle: top-left of the 3D view (the re-centre button has top-right). Not in a corner of the
            workspace: host EHRs pin their own buttons there (WintEHR's decision-support pill, bottom-right). */}
        <Tooltip title={copilotOpen ? 'Hide copilot' : 'Ask the copilot'} placement="right">
          <Fab color="primary" size="medium" aria-label={copilotOpen ? 'Hide copilot' : 'Open copilot'} onClick={() => setCopilotOpen((open) => !open)} sx={{ position: 'absolute', left: 8, top: 8, zIndex: 3 }}>
            {copilotOpen ? <CloseIcon /> : <ChatIcon />}
          </Fab>
        </Tooltip>
        <PatientAvatar
          patientState={state}
          selectedAnatomy={ws.view.selectedAnatomyId}
          visualLayer={ws.view.layer}
          highlightedAnatomy={ws.view.highlightedAnatomyIds}
          visualCommand={lastCommand}
          onAnatomySelect={ws.selectAnatomy}
          onEvidenceSelect={ws.openEvidence}
          mode={avatarMode}
          onModeChange={setAvatarMode}
          resolveAssetUrl={(relative) => data.fileUrl(relative)}
        />
      </Paper>

      <Splitter gridColumn="4" label="Resize imaging column" value={imagingWidth} min={LIMITS.imaging[0]} max={imagingMax} direction={-1} onChange={(imaging) => setLayout({ imaging })} onReset={() => setLayout({ imaging: LAYOUT_DEFAULTS.imaging })} />

      {/* Right: imaging, full height */}
      <Paper elevation={0} sx={(t) => ({ ...cardSx(t), gridColumn: '5', gridRow: '1 / -1', minHeight: 0, overflow: 'hidden' })}>
        <ImagingPanel patientState={state} activeStudyId={ws.view.activeStudyId} onStudySelect={ws.openStudy} onEvidenceSelect={ws.openEvidence} onHighlight={highlight} resolveAssetUrl={(relative) => data.fileUrl(relative)} dicom={dicom} />
      </Paper>

      {/* Copilot: floating panel, toggled by the button at the top-left of the avatar view. Its bottom stays
          clear of the host's corner buttons.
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

      {/* Bottom: timeline. Hidden for now; may be moved or replaced later.
      <Paper variant="outlined" sx={{ gridColumn: '1 / -1', minHeight: 0, overflow: 'hidden' }}>
        <TimelinePanel events={ws.timeline} timepoint={ws.view.timepoint} compareTimepoint={ws.view.compareTimepoint} onTimepointChange={(t, c) => void ws.setTimepoint(t, c)} onStudySelect={ws.openStudy} />
      </Paper>
      */}

      <EvidenceDialog state={state} evidenceIds={ws.view.activeEvidenceIds} chartUrl={ws.context.returnUrl} onClose={() => ws.openEvidence([])} onOpenStudy={ws.openStudy} />
    </Box>
  );
}
