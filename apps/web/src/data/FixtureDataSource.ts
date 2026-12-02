import type {
  AgentRequest,
  AgentResponse,
  AgentSuggestions,
  DicomImageSet,
  ImagingEvidenceBundle,
  IngestResult,
  PatientContext,
  PatientState,
  SuggestedQuestion,
  SuggestionRequest,
} from '@patient4d/contracts';
import stateIndex from '@fixtures/patient-states/index.json';
import agentIndex from '@fixtures/agent-responses/index.json';
import { DataError, type DataSource, type DemoStep } from './DataSource';
import { ROLE_LEAD } from '../copilot/roles';

const stateFiles = import.meta.glob<PatientState>('@fixtures/patient-states/stage-*.json', { eager: true, import: 'default' });
const agentFiles = import.meta.glob<AgentResponse>('@fixtures/agent-responses/stage-*.json', { eager: true, import: 'default' });
const imagingFiles = import.meta.glob<ImagingEvidenceBundle>('@fixtures/imaging/*.evidence.json', { eager: true, import: 'default' });

const byName = <T,>(files: Record<string, T>, name: string): T | undefined =>
  Object.entries(files).find(([path]) => path.endsWith(`/${name}`))?.[1];

/** Same keyword routing as the backend mock agent, so both modes answer alike. */
export function intentOf(question: string, hasImaging: boolean): 'hypoxemia' | 'latest_study' | 'summary' {
  const q = question.toLowerCase();
  if (q.includes('hypox') || q.includes('oxygen')) return 'hypoxemia';
  if (hasImaging && ['contribut', 'add', 'new', 'change'].some((w) => q.includes(w))) return 'latest_study';
  return 'summary';
}

/**
 * Runs the whole demo from committed fixtures with no backend. The staged
 * snapshots are replayed in order: introducing the next step moves to the
 * next snapshot. Scripted agent answers are the committed mock responses.
 */
export class FixtureDataSource implements DataSource {
  readonly kind = 'fixtures' as const;
  private stage = 1;
  private stages = stateIndex.stages;

  private snapshot(stage: number): PatientState {
    const state = byName(stateFiles, this.stages[stage - 1].file);
    if (!state) throw new DataError('internal', `Missing fixture for stage ${stage}`);
    return state;
  }

  private check(patientId: string) {
    if (patientId !== stateIndex.patientId) throw new DataError('patient_not_found', `No fixture patient '${patientId}'`);
  }

  async getContext(params: { patient?: string | null; encounter?: string | null }): Promise<PatientContext> {
    const patientId = params.patient || stateIndex.patientId;
    this.check(patientId);
    return { patientId, source: 'fixture', ...(params.encounter ? { encounterId: params.encounter } : {}) };
  }

  async getState(patientId: string, at?: string | null): Promise<PatientState> {
    this.check(patientId);
    if (!at) return this.snapshot(this.stage);
    // Historical view: the latest released snapshot that existed at `at`.
    let chosen = 1;
    for (let s = 1; s <= this.stage; s += 1) if (this.snapshot(s).asOf <= at) chosen = s;
    return { ...this.snapshot(chosen), version: this.stage, isHistorical: chosen < this.stage };
  }

  async getSteps(patientId: string): Promise<DemoStep[]> {
    this.check(patientId);
    return this.stages.slice(1).map((s) => ({
      id: s.introduces as string,
      kind: (s.introduces as string).startsWith('img-') ? 'study' : 'event',
      label: s.label.replace(/^\d+\.\s*After\s*/, ''),
      available_at: s.asOf,
      released: s.stage <= this.stage,
    }));
  }

  async release(patientId: string, step: DemoStep): Promise<IngestResult> {
    this.check(patientId);
    const target = this.stages.find((s) => s.introduces === step.id);
    if (!target) throw new DataError('study_not_found', `'${step.id}' is not available for this patient`);
    if (target.stage <= this.stage) return { status: 'duplicate', studyId: step.id, patientStateVersion: this.stage };
    if (target.stage !== this.stage + 1) {
      // Snapshots are a fixed sequence; the API mode has no such restriction.
      throw new DataError('invalid_request', 'Fixture mode replays the stages in order. Introduce the next step first.');
    }
    this.stage = target.stage;
    return { status: 'ingested', studyId: step.id, patientStateVersion: this.stage };
  }

  async reset(patientId: string) {
    this.check(patientId);
    this.stage = 1;
  }

  async getImagingEvidence(patientId: string, studyId: string): Promise<ImagingEvidenceBundle> {
    this.check(patientId);
    const bundle = byName(imagingFiles, `${studyId}.evidence.json`);
    if (!bundle || !this.snapshot(this.stage).imagingStudies.some((s) => s.id === studyId)) {
      throw new DataError('study_not_found', `Study '${studyId}' has not been introduced`);
    }
    return bundle;
  }

  /** Scripted suggestions, mirroring the backend mock: the latest study, then the open clinical questions. */
  async suggest(request: SuggestionRequest): Promise<AgentSuggestions> {
    this.check(request.patientId);
    const state = await this.getState(request.patientId, request.selectedTimepoint);
    const questions: Omit<SuggestedQuestion, 'id'>[] = [];
    const latest = [...state.imagingStudies].sort((a, b) => b.availableAt.localeCompare(a.availableAt))[0];
    if (latest) {
      const study = latest.description.toLowerCase();
      const text = request.role ? ROLE_LEAD[request.role](study) : `What does the ${study} change, and what does it leave open?`;
      questions.push({ question: text, rationale: `${latest.description} is the most recent study in the record.`, priority: 'high', category: 'imaging', evidenceIds: (latest.evidenceIds ?? []).slice(0, 3) });
    }
    const rank: Record<string, number> = { high: 0, medium: 1, low: 2 };
    state.clinicalQuestions
      .filter((q) => q.status === 'unresolved' || q.status === 'partially_resolved')
      .sort((a, b) => (rank[a.priority] ?? 1) - (rank[b.priority] ?? 1))
      .forEach((q) => {
        const missing = q.missingInformation ?? [];
        questions.push({
          question: q.question,
          rationale: missing.length ? `Still open; missing: ${missing.join('; ')}.` : 'Still open in the record.',
          priority: q.priority,
          category: missing.length ? 'missing_information' : 'treatment',
          evidenceIds: (q.evidenceIds ?? []).slice(0, 3),
        });
      });
    // Same ordering as the backend guard: by priority, stable within a level.
    questions.sort((a, b) => (rank[a.priority] ?? 1) - (rank[b.priority] ?? 1));
    return {
      patientId: state.patientId,
      patientStateVersion: state.version,
      asOf: state.asOf,
      generatedAt: new Date().toISOString().replace(/\.\d{3}Z$/, 'Z'),
      mode: 'mock',
      ...(request.role ? { role: request.role } : {}),
      questions: questions.slice(0, 10).map((q, i) => ({ id: `sq-${i + 1}`, ...q })) as AgentSuggestions['questions'],
    };
  }

  async ask(request: AgentRequest): Promise<AgentResponse> {
    this.check(request.patientId);
    if (request.patientStateVersion !== this.stage) {
      throw new DataError('stale_state', 'The patient state changed since this question was asked.', {
        currentVersion: this.stage,
        requestVersion: request.patientStateVersion,
      });
    }
    const state = await this.getState(request.patientId, request.selectedTimepoint);
    const stage = this.stages.find((s) => s.asOf === state.asOf)?.stage ?? this.stage;
    const intent = intentOf(request.question, state.imagingStudies.length > 0);
    const entries = agentIndex.responses.filter((r) => r.stage === stage);
    const entry = entries.find((r) => r.intent === intent) ?? entries.find((r) => r.intent === 'summary');
    const response = entry && byName(agentFiles, entry.file);
    if (!response) throw new DataError('agent_unavailable', 'No scripted answer for this stage');
    return { ...response, id: `${response.id}-${Date.now()}`, patientStateVersion: this.stage, generatedAt: new Date().toISOString() };
  }

  async getDicomImageSet(): Promise<DicomImageSet> {
    throw new DataError('ehr_unavailable', 'No image archive in fixture mode. Fixture studies carry their own images.');
  }

  dicomImageUrl() {
    return '';
  }

  fileUrl(relative: string) {
    return /^https?:\/\//.test(relative) ? relative : `${import.meta.env.BASE_URL}${relative}`;
  }
}
