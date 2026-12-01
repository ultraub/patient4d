import type {
  AgentRequest,
  AgentResponse,
  AgentStreamEvent,
  AgentSuggestions,
  DicomImageSet,
  ImagingEvidenceBundle,
  IngestResult,
  PatientContext,
  PatientState,
  SuggestionRequest,
} from '@patient4d/contracts';

/** One piece of evidence the demo can introduce (a study or a clinical event). */
export interface DemoStep {
  id: string;
  kind: 'study' | 'event';
  label: string;
  available_at: string;
  released: boolean;
}

/** One frame of one instance in the host EHR's image archive. */
export interface DicomFrameRef {
  studyInstanceUid: string;
  seriesInstanceUid: string;
  sopInstanceUid: string;
  /** 1-based. */
  frame: number;
  window?: { center: number; width: number };
}

/** Error carrying an ApiError code so the UI can react to specific failures. */
export class DataError extends Error {
  constructor(
    public code: string,
    message: string,
    public details: Record<string, unknown> = {},
  ) {
    super(message);
  }
}

/**
 * Everything the workspace needs from "the backend". Two implementations with
 * identical behaviour as far as the UI can tell:
 *  - ApiDataSource: the Patient4D API (which itself runs in fixture or WintEHR mode)
 *  - FixtureDataSource: committed fixtures, entirely in the browser
 */
export interface DataSource {
  readonly kind: 'api' | 'fixtures';
  getContext(params: { patient?: string | null; encounter?: string | null }): Promise<PatientContext>;
  getState(patientId: string, at?: string | null): Promise<PatientState>;
  getSteps(patientId: string): Promise<DemoStep[]>;
  /** Introduce a study or event. Idempotent. */
  release(patientId: string, step: DemoStep): Promise<IngestResult>;
  reset(patientId: string): Promise<void>;
  getImagingEvidence(patientId: string, studyId: string): Promise<ImagingEvidenceBundle>;
  ask(request: AgentRequest): Promise<AgentResponse>;
  /** The same answer, streamed: `onEvent` receives the model's thinking and each step as they happen (workstream 1).
   *  Optional: a source without it is asked with `ask`. */
  askStream?(request: AgentRequest, onEvent: (event: AgentStreamEvent) => void): Promise<AgentResponse>;
  /** Questions the agent suggests the clinician consider at this timepoint (workstream 1). */
  suggest(request: SuggestionRequest): Promise<AgentSuggestions>;
  /** The images of a study in the host EHR's image archive. Rejects with ehr_unavailable when there is none. */
  getDicomImageSet(studyInstanceUid: string): Promise<DicomImageSet>;
  /** URL of one frame of an archive image, for an <img>. Window values apply to grayscale single-frame images. */
  dicomImageUrl(ref: DicomFrameRef): string;
  /** Resolve a relative asset path (mesh, image) from a contract to a URL the browser can load. */
  fileUrl(relative: string): string;
}
