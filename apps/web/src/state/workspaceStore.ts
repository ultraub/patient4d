import { create } from 'zustand';
import type { AgentResponse, ClinicalEvent, ClinicianRole, PatientContext, PatientState, VisualLayer } from '@patient4d/contracts';
import { loadRole, saveRole } from '../copilot/roles';
import { DataError, getDataSource, type DemoStep } from '../data';
import { initialView, runCommands, type CommandLogEntry, type ViewState } from './visualCommands';

export interface ChatMessage {
  id: string;
  role: 'clinician' | 'agent' | 'system';
  text: string;
  response?: AgentResponse;
  /** State version the message was produced against; older than the current version means stale. */
  version: number;
  /** Streamed answers (workstream 1): the model's thinking summary and the steps it took, shown while it works. */
  thinking?: string;
  steps?: string[];
  /** True while the answer is still streaming in. */
  pending?: boolean;
}

interface WorkspaceState {
  context: PatientContext | null;
  /** The state being displayed (possibly historical). */
  state: PatientState | null;
  compareState: PatientState | null;
  /** Events of the latest state: navigation for the timeline even while a past timepoint is displayed. */
  timeline: ClinicalEvent[];
  /** Version of the newest state, regardless of which timepoint is displayed. */
  latestVersion: number;
  status: 'idle' | 'loading' | 'ready' | 'error';
  error: string | null;
  notice: string | null;
  steps: DemoStep[];
  busy: boolean;
  asking: boolean;
  view: ViewState;
  commandLog: CommandLogEntry[];
  messages: ChatMessage[];
  /** Who is using the copilot (asked once, remembered in this browser). Tailors suggestions and answers. */
  role: ClinicianRole | null;

  setRole(role: ClinicianRole | null): void;
  init(params: { patient?: string | null; encounter?: string | null }): Promise<void>;
  refresh(): Promise<void>;
  release(step: DemoStep): Promise<void>;
  resetDemo(): Promise<void>;
  ask(question: string): Promise<void>;
  runCommands(commands: unknown[]): void;
  selectAnatomy(id: string | null): void;
  setLayer(layer: VisualLayer): void;
  openStudy(id: string | null): void;
  openEvidence(ids: string[]): void;
  setTimepoint(timepoint: string | null, compare?: string | null): Promise<void>;
  dismissNotice(): void;
}

const describe = (error: unknown) => (error instanceof Error ? error.message : 'Unexpected error');
let messageSeq = 0;
const nextId = () => `m-${(messageSeq += 1)}`;

/** The study performed last (then made available last), or null when the state has none. */
export function latestStudyId(state: Pick<PatientState, 'imagingStudies'> | null): string | null {
  const studies = state?.imagingStudies ?? [];
  if (!studies.length) return null;
  const later = (a: (typeof studies)[number], b: (typeof studies)[number]) =>
    Date.parse(b.performedAt) - Date.parse(a.performedAt) || Date.parse(b.availableAt) - Date.parse(a.availableAt);
  return studies.reduce((a, b) => (later(a, b) > 0 ? b : a)).id;
}

export const useWorkspace = create<WorkspaceState>((set, get) => {
  /** True while `patientId` is still the patient on screen; guards against late responses after a switch. */
  const current = (patientId: string) => get().context?.patientId === patientId;

  const load = async () => {
    const { context, view } = get();
    if (!context) return;
    const data = getDataSource();
    const patientId = context.patientId;
    const [state, steps, compareState] = await Promise.all([
      data.getState(patientId, view.timepoint),
      data.getSteps(patientId),
      view.compareTimepoint ? data.getState(patientId, view.compareTimepoint) : Promise.resolve(null),
    ]);
    if (!current(patientId)) return;
    // Selections that point at things absent from this state (e.g. a study not yet available at a past timepoint) are dropped.
    const studyOk = state.imagingStudies.some((s) => s.id === get().view.activeStudyId);
    const evidenceIds = new Set(state.evidence.map((e) => e.id));
    set({
      state,
      steps,
      compareState,
      latestVersion: state.version,
      timeline: state.isHistorical ? get().timeline : state.timeline,
      status: 'ready',
      error: null,
      view: {
        ...get().view,
        activeStudyId: studyOk ? get().view.activeStudyId : null,
        activeEvidenceIds: get().view.activeEvidenceIds.filter((id) => evidenceIds.has(id)),
      },
    });
  };

  return {
    context: null,
    state: null,
    compareState: null,
    timeline: [],
    latestVersion: 0,
    status: 'idle',
    error: null,
    notice: null,
    steps: [],
    busy: false,
    asking: false,
    view: initialView,
    commandLog: [],
    messages: [],
    role: loadRole(),

    setRole(role) {
      saveRole(role);
      set({ role });
    },

    async init(params) {
      // A new launch context is a new patient: nothing carries over.
      set({ context: null, state: null, compareState: null, timeline: [], latestVersion: 0, status: 'loading', error: null, notice: null, steps: [], view: initialView, commandLog: [], messages: [] });
      try {
        const context = await getDataSource().getContext(params);
        set({ context });
        await load();
        // Opening a patient shows their most recent study, if they have any. Only here: refreshes keep the
        // clinician's own choice, including no study.
        const latest = latestStudyId(get().state);
        if (latest && !get().view.activeStudyId) set({ view: { ...get().view, activeStudyId: latest } });
      } catch (error) {
        set({ status: 'error', error: describe(error) });
      }
    },

    async refresh() {
      try {
        await load();
      } catch (error) {
        // Keep showing the last good state; report the problem without blanking the workspace.
        set(get().state ? { notice: `Could not refresh: ${describe(error)}` } : { status: 'error', error: describe(error) });
      }
    },

    async release(step) {
      const patientId = get().context?.patientId;
      if (!patientId || get().busy) return;
      set({ busy: true });
      try {
        const result = await getDataSource().release(patientId, step);
        if (!current(patientId)) return;
        if (result.status === 'failed') {
          set({ notice: `${step.label}: processing failed. ${result.message ?? ''} The patient state is unchanged.` });
        } else {
          const note = result.status === 'duplicate' ? `${step.label} was already introduced.` : (result.warnings?.join(' ') ?? null);
          // New evidence is shown at the latest timepoint.
          set({ view: { ...get().view, timepoint: null, compareTimepoint: null, ...(step.kind === 'study' ? { activeStudyId: step.id } : {}) }, notice: note });
          await load();
        }
      } catch (error) {
        set({ notice: describe(error) });
      } finally {
        set({ busy: false });
      }
    },

    async resetDemo() {
      const patientId = get().context?.patientId;
      if (!patientId) return;
      await getDataSource().reset(patientId);
      set({ view: initialView, messages: [], commandLog: [], notice: null, latestVersion: 0 });
      await get().refresh();
    },

    async ask(question) {
      const { context, state, view, latestVersion, messages } = get();
      if (!context || !state || get().asking) return;
      const patientId = context.patientId;
      const asked: ChatMessage = { id: nextId(), role: 'clinician', text: question, version: latestVersion };
      set({ asking: true, messages: [...messages, asked] });
      const request = {
        patientId,
        patientStateVersion: latestVersion,
        question,
        ...(view.selectedAnatomyId ? { selectedAnatomyId: view.selectedAnatomyId } : {}),
        ...(view.timepoint ? { selectedTimepoint: view.timepoint } : {}),
        ...(get().role ? { role: get().role! } : {}),
        conversation: messages.filter((m) => m.role !== 'system').slice(-10).map((m) => ({ role: m.role as 'clinician' | 'agent', text: m.text })),
      };
      // Streaming sources show the answer forming: one pending agent message, updated as events arrive.
      const pendingId = nextId();
      const updatePending = (change: (m: ChatMessage) => ChatMessage) =>
        set({ messages: get().messages.map((m) => (m.id === pendingId ? change(m) : m)) });
      try {
        const data = getDataSource();
        let response;
        if (data.askStream) {
          set({ messages: [...get().messages, { id: pendingId, role: 'agent', text: '', version: latestVersion, thinking: '', steps: [], pending: true }] });
          response = await data.askStream(request, (event) => {
            if (!current(patientId)) return;
            if (event.type === 'thinking' && event.text) updatePending((m) => ({ ...m, thinking: (m.thinking ?? '') + event.text }));
            if (event.type === 'step' && event.label) updatePending((m) => ({ ...m, steps: [...(m.steps ?? []), event.label!] }));
          });
        } else {
          response = await data.ask(request);
        }
        if (!current(patientId)) return;
        const pending = get().messages.find((m) => m.id === pendingId);
        const answer: ChatMessage = { id: nextId(), role: 'agent', text: response.assessment, response, version: response.patientStateVersion,
          ...(pending ? { thinking: pending.thinking, steps: pending.steps } : {}) };
        set({ messages: [...get().messages.filter((m) => m.id !== pendingId), answer] });
        // Only the answer's first, most relevant view action runs automatically, and only when the answer still
        // matches what is on screen. The others are buttons under the answer for the clinician to apply.
        if (response.patientStateVersion === get().latestVersion) get().runCommands(response.visualCommands.slice(0, 1));
      } catch (error) {
        if (!current(patientId)) return;
        set({ messages: get().messages.filter((m) => m.id !== pendingId) });
        const stale = error instanceof DataError && error.code === 'stale_state';
        if (stale) await get().refresh();
        const text = stale ? 'The patient record changed while you were asking. The view has been updated; please ask again.' : `The copilot could not answer: ${describe(error)}`;
        set({ messages: [...get().messages, { id: nextId(), role: 'system', text, version: get().latestVersion }] });
      } finally {
        set({ asking: false });
      }
    },

    runCommands(commands) {
      const before = get().view;
      const { view, log } = runCommands(before, commands, get().state);
      set({ view, commandLog: [...get().commandLog, ...log].slice(-50) });
      if (view.timepoint !== before.timepoint || view.compareTimepoint !== before.compareTimepoint) void get().refresh();
    },

    selectAnatomy(id) {
      set({ view: { ...get().view, selectedAnatomyId: id } });
    },
    setLayer(layer) {
      set({ view: { ...get().view, layer } });
    },
    openStudy(id) {
      set({ view: { ...get().view, activeStudyId: id } });
    },
    openEvidence(ids) {
      set({ view: { ...get().view, activeEvidenceIds: ids } });
    },
    async setTimepoint(timepoint, compare = null) {
      set({ view: { ...get().view, timepoint, compareTimepoint: compare } });
      await get().refresh();
    },
    dismissNotice() {
      set({ notice: null });
    },
  };
});

/** Organs and questions that differ between two states, for the comparison strip. */
export function diffStates(from: PatientState, to: PatientState) {
  const organs = Object.keys(to.organs)
    .filter((id) => from.organs[id] && (from.organs[id].severity !== to.organs[id].severity || from.organs[id].assessment !== to.organs[id].assessment))
    .map((id) => ({ anatomyId: id, from: from.organs[id], to: to.organs[id] }));
  const questions = to.clinicalQuestions
    .map((q) => ({ question: q, before: from.clinicalQuestions.find((p) => p.id === q.id)?.status }))
    .filter((q) => q.before && q.before !== q.question.status);
  const studies = to.imagingStudies.filter((s) => !from.imagingStudies.some((p) => p.id === s.id));
  return { organs, questions, studies };
}
