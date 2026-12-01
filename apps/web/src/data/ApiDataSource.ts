import {
  contractErrors,
  type AgentRequest,
  type AgentResponse,
  type AgentSuggestions,
  type ContractName,
  type DicomImageSet,
  type ImagingEvidenceBundle,
  type IngestResult,
  type PatientContext,
  type PatientState,
  type SuggestionRequest,
} from '@patient4d/contracts';
import { DataError, type DataSource, type DemoStep, type DicomFrameRef } from './DataSource';

/** Talks to the Patient4D API. The base is relative, so it works standalone and under a proxy sub-path. */
export class ApiDataSource implements DataSource {
  readonly kind = 'api' as const;

  constructor(private base: string = `${import.meta.env.BASE_URL}api`) {}

  private async request<T>(path: string, init?: RequestInit, contract?: ContractName): Promise<T> {
    let response: Response;
    try {
      response = await fetch(`${this.base}${path}`, {
        ...init,
        headers: { 'Content-Type': 'application/json', ...init?.headers },
      });
    } catch {
      throw new DataError('network', 'Patient4D API is not reachable. Is it running on port 8010?');
    }
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      const error = body?.error;
      throw new DataError(error?.code ?? 'internal', error?.message ?? `Request failed (${response.status})`, error?.details);
    }
    if (contract) {
      const problems = contractErrors(contract, body);
      if (problems.length) throw new DataError('contract', `API response violates ${contract}: ${problems[0]}`);
    }
    return body as T;
  }

  getContext(params: { patient?: string | null; encounter?: string | null }) {
    const query = new URLSearchParams();
    if (params.patient) query.set('patient', params.patient);
    if (params.encounter) query.set('encounter', params.encounter);
    return this.request<PatientContext>(`/context?${query}`, undefined, 'PatientContext');
  }

  getState(patientId: string, at?: string | null) {
    const query = at ? `?at=${encodeURIComponent(at)}` : '';
    return this.request<PatientState>(`/patients/${encodeURIComponent(patientId)}/state${query}`, undefined, 'PatientState');
  }

  getSteps(patientId: string) {
    return this.request<DemoStep[]>(`/demo/steps?patientId=${encodeURIComponent(patientId)}`);
  }

  release(patientId: string, step: DemoStep) {
    return step.kind === 'study'
      ? this.request<IngestResult>('/imaging/ingest', { method: 'POST', body: JSON.stringify({ patientId, studyId: step.id }) }, 'IngestResult')
      : this.request<IngestResult>('/demo/release', { method: 'POST', body: JSON.stringify({ patientId, stepId: step.id }) }, 'IngestResult');
  }

  async reset(patientId: string) {
    await this.request('/demo/reset', { method: 'POST', body: JSON.stringify({ patientId }) });
  }

  getImagingEvidence(patientId: string, studyId: string) {
    return this.request<ImagingEvidenceBundle>(
      `/imaging/${encodeURIComponent(studyId)}/evidence?patientId=${encodeURIComponent(patientId)}`,
      undefined,
      'ImagingEvidenceBundle',
    );
  }

  ask(request: AgentRequest) {
    return this.request<AgentResponse>('/agent/chat', { method: 'POST', body: JSON.stringify(request) }, 'AgentResponse');
  }

  suggest(request: SuggestionRequest) {
    return this.request<AgentSuggestions>('/agent/suggestions', { method: 'POST', body: JSON.stringify(request) }, 'AgentSuggestions');
  }

  getDicomImageSet(studyInstanceUid: string) {
    return this.request<DicomImageSet>(`/dicom/studies/${encodeURIComponent(studyInstanceUid)}`, undefined, 'DicomImageSet');
  }

  dicomImageUrl({ studyInstanceUid, seriesInstanceUid, sopInstanceUid, frame, window }: DicomFrameRef) {
    const query = new URLSearchParams({ frame: String(frame) });
    if (window) {
      query.set('windowCenter', String(Math.round(window.center)));
      query.set('windowWidth', String(Math.round(window.width)));
    }
    const path = [studyInstanceUid, 'series', seriesInstanceUid, 'instances', sopInstanceUid].map(encodeURIComponent).join('/');
    return `${this.base}/dicom/studies/${path}/image?${query}`;
  }

  fileUrl(relative: string) {
    return /^https?:\/\//.test(relative) ? relative : `${this.base}/files/${relative}`;
  }
}
