/* eslint-disable */
// GENERATED from schemas/patient4d.schema.json by scripts/generate.mjs.
// Do not edit. Change the schema, then run: npm run contracts:generate
export const SCHEMA_VERSION = '0.1.0';

/**
 * Stable anatomical identifier. Must exist in packages/contracts/anatomy/registry.json (checked by validators, not by this pattern).
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "AnatomyId".
 */
export type AnatomyId = string;
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "Timestamp".
 */
export type Timestamp = string;
/**
 * Clinical severity. 'unknown' means not assessed; it never means normal.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "Severity".
 */
export type Severity = 'normal' | 'mild' | 'moderate' | 'severe' | 'unknown';
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "Trajectory".
 */
export type Trajectory = 'improving' | 'stable' | 'worsening' | 'unknown';
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "Assertion".
 */
export type Assertion = 'present' | 'absent' | 'suspected' | 'unknown';
/**
 * How a finding is known. measured = instrument/lab value; documented = clinician-recorded; imaging_derived = from an imaging study; inferred = derived by a rule from other findings; unknown = provenance not established.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "EvidenceStatus".
 */
export type EvidenceStatus = 'measured' | 'documented' | 'imaging_derived' | 'inferred' | 'unknown';
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "VisualLayer".
 */
export type VisualLayer = 'severity' | 'trajectory' | 'uncertainty';
/**
 * A request to change the view. Interpreted by the workspace after validation; never executed as code.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "VisualCommand".
 */
export type VisualCommand = {
  [k: string]: unknown;
} & {
  id: string;
  action:
    | 'highlight_anatomy'
    | 'focus_anatomy'
    | 'show_relationships'
    | 'open_study'
    | 'open_evidence'
    | 'set_layer'
    | 'set_timepoint'
    | 'compare_timepoints'
    | 'reset_view';
  /**
   * @maxItems 24
   */
  anatomyIds?: AnatomyId[];
  studyId?: string;
  /**
   * @maxItems 24
   */
  evidenceIds?: string[];
  layer?: VisualLayer;
  timepoint?: Timestamp;
  comparisonTimepoint?: Timestamp;
};
/**
 * Who is using the copilot, chosen once in the copilot. Tailors suggested questions and answer framing; never changes the rules.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ClinicianRole".
 */
export type ClinicianRole = 'radiologist' | 'primary_care' | 'emergency' | 'hospitalist';

/**
 * Single source of truth for every payload exchanged between Patient4D modules. TypeScript types are GENERATED from this file (npm run contracts:generate); Python validates against it directly. Change procedure: CONTRIBUTING.md, Contract changes.
 */
export interface Patient4DContractsRoot {}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "Coding".
 */
export interface Coding {
  /**
   * Code system URI. The systems Patient4D uses are listed in packages/contracts/terminology/code-systems.json.
   */
  system: string;
  code: string;
  display?: string;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "Measurement".
 */
export interface Measurement {
  value: number;
  unit: string;
  label?: string;
  code?: Coding;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "DicomReference".
 */
export interface DicomReference {
  /**
   * Bare OID, no urn:oid: prefix.
   */
  studyInstanceUid: string;
  seriesInstanceUid?: string;
  sopInstanceUid?: string;
  frameNumber?: number;
}
/**
 * The images of one DICOM study in the WintEHR image archive, grouped by series, as the image viewer pages through them. Image instances only (no SR or SEG). Pixel data is fetched per instance and frame.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "DicomImageSet".
 */
export interface DicomImageSet {
  /**
   * Bare OID, no urn:oid: prefix.
   */
  studyInstanceUid: string;
  series: {
    seriesInstanceUid: string;
    /**
     * DICOM modality code, e.g. CT, CR, DX, US.
     */
    modality: string;
    /**
     * In instance-number order.
     */
    instances: {
      sopInstanceUid: string;
      instanceNumber: number;
      /**
       * More than 1 for multi-frame objects such as echo cine loops.
       */
      numberOfFrames: number;
    }[];
    /**
     * DICOM series number, from the ImagingStudy when it lists this series.
     */
    seriesNumber?: number;
    /**
     * Series description from the ImagingStudy, when it lists this series.
     */
    description?: string;
    /**
     * Which layer of a synthetic study this series is: `realism` = AI-generated stills for display only (uncalibrated); `computational` = the phantom images that measurements, segmentations and meshes come from. Absent for a real archive series.
     */
    layer?: 'realism' | 'computational';
    /**
     * The study's author marked this series as the one to show first.
     */
    displayDefault?: boolean;
    /**
     * False when the pixels carry no calibrated geometry (measurement tools should be off).
     */
    measurementCalibrated?: boolean;
  }[];
}
/**
 * Pointer to the source of a finding. Every evidenceId used anywhere in a PatientState resolves to one of these in PatientState.evidence.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "EvidenceReference".
 */
export interface EvidenceReference {
  id: string;
  kind:
    | 'fhir_resource'
    | 'diagnostic_report'
    | 'document_span'
    | 'dicom'
    | 'segmentation'
    | 'derived_asset'
    | 'external';
  label: string;
  fhir?: {
    resourceType: string;
    id: string;
  };
  /**
   * Quoted span inside a report or document (fhir identifies the document).
   */
  span?: {
    text: string;
    start?: number;
    end?: number;
  };
  dicom?: DicomReference;
  /**
   * Patient4D ImagingStudy.id this evidence belongs to.
   */
  studyId?: string;
  /**
   * MeshAssetManifest.assetId or segmentation object id.
   */
  assetId?: string;
  url?: string;
  /**
   * For kind=external: guideline / criteria citation.
   */
  citation?: string;
  observedAt?: Timestamp;
  availableAt?: Timestamp;
  /**
   * True for demonstration data that is not from a real record.
   */
  synthetic?: boolean;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "PatientDemographics".
 */
export interface PatientDemographics {
  name: string;
  sex: 'female' | 'male' | 'other' | 'unknown';
  birthDate?: string;
  ageYears?: number;
  mrn?: string;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ClinicalObservation".
 */
export interface ClinicalObservation {
  id: string;
  concept: string;
  label: string;
  code?: Coding;
  value?: number;
  valueText?: string;
  unit?: string;
  interpretation?: 'normal' | 'abnormal' | 'critical' | 'unknown';
  observedAt: Timestamp;
  availableAt: Timestamp;
  evidenceIds: string[];
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ClinicalFinding".
 */
export interface ClinicalFinding {
  id: string;
  /**
   * snake_case concept key, e.g. lv_systolic_dysfunction.
   */
  concept: string;
  label: string;
  /**
   * Standard codes for the concept, taken from packages/contracts/terminology/concept-map.csv: SNOMED CT first (primary), then RadLex, RadElement and LOINC when mapped. Absent while the concept has no reviewed mapping.
   */
  codes?: Coding[];
  anatomyIds: AnatomyId[];
  assertion: Assertion;
  evidenceStatus: EvidenceStatus;
  severity?: Severity;
  trajectory?: Trajectory;
  measurement?: Measurement;
  observedAt?: Timestamp;
  availableAt?: Timestamp;
  /**
   * Set when the finding comes from an imaging study.
   */
  studyId?: string;
  /**
   * Ids of earlier findings this one replaces in the current view (they remain visible at earlier timepoints).
   */
  supersedes?: string[];
  evidenceIds: string[];
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ClinicalProblem".
 */
export interface ClinicalProblem {
  id: string;
  label: string;
  code?: Coding;
  status: 'active' | 'suspected' | 'resolved';
  onsetAt?: Timestamp;
  availableAt?: Timestamp;
  findingIds: string[];
  evidenceIds: string[];
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "OrganGeometry".
 */
export interface OrganGeometry {
  assetId: string;
  assetUrl: string;
  type: 'generic' | 'patient_specific';
  sourceStudyId?: string;
  acquisitionTime?: Timestamp;
  /**
   * False = must be shown as an isolated reconstruction, never placed inside the generic avatar.
   */
  registeredToAvatar?: boolean;
  /**
   * True when the mesh is a stand-in shape, not a reconstruction.
   */
  placeholder?: boolean;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "OrganState".
 */
export interface OrganState {
  anatomyId: AnatomyId;
  severity: Severity;
  trajectory: Trajectory;
  /**
   * How much is known about this structure, independent of severity. Drives the uncertainty layer.
   */
  assessment: 'assessed' | 'partially_assessed' | 'not_assessed';
  findingIds: string[];
  unresolvedQuestionIds: string[];
  geometry?: OrganGeometry;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ImagingStudy".
 */
export interface ImagingStudy {
  id: string;
  /**
   * DICOM modality code (CR, DX, US, CT, MR ...).
   */
  modality: string;
  description: string;
  performedAt: Timestamp;
  availableAt: Timestamp;
  status: 'available' | 'processing' | 'failed';
  statusMessage?: string;
  anatomyIds?: AnatomyId[];
  fhirImagingStudyId?: string;
  fhirDiagnosticReportId?: string;
  dicom?: DicomReference;
  reportText?: string;
  /**
   * How the source images can be inspected. static = pre-rendered image URLs; wintehr_dicom = WintEHR /api/dicom proxy; none = report only.
   */
  viewer?: {
    kind: 'static' | 'wintehr_dicom' | 'none';
    imageUrls?: string[];
    note?: string;
  };
  /**
   * ImagingEvidence ids produced from this study.
   */
  evidenceIds: string[];
  meshAssetIds: string[];
  synthetic?: boolean;
}
/**
 * Output contract of the imaging engine (semantic pipeline). One structured finding from one study.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ImagingEvidence".
 */
export interface ImagingEvidence {
  id: string;
  patientId: string;
  studyId: string;
  modality: string;
  anatomyIds: AnatomyId[];
  concept: string;
  label: string;
  assertion: Assertion;
  severity?: Severity;
  /**
   * Only when the source states a change against a prior study.
   */
  trajectory?: 'improving' | 'stable' | 'worsening' | 'unknown';
  measurement?: Measurement;
  observedAt?: Timestamp;
  availableAt?: Timestamp;
  sourceType: 'radiology_report' | 'structured_measurement' | 'segmentation' | 'image_analysis';
  reviewStatus: 'unreviewed' | 'reviewed' | 'source_report';
  sourceReference: EvidenceReference;
  meshAssetIds?: string[];
}
/**
 * Everything the imaging engine returns for one study: GET /imaging/{studyId}/evidence.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ImagingEvidenceBundle".
 */
export interface ImagingEvidenceBundle {
  studyId: string;
  patientId: string;
  synthetic?: boolean;
  evidence: ImagingEvidence[];
  meshAssets: MeshAssetManifest[];
}
/**
 * Output contract of the geometric imaging pipeline. Describes one mesh file.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "MeshAssetManifest".
 */
export interface MeshAssetManifest {
  assetId: string;
  anatomyId: AnatomyId;
  label: string;
  sourceStudyId?: string;
  acquisitionTime?: Timestamp;
  geometryType: 'generic' | 'patient_specific';
  format: 'glb' | 'gltf';
  /**
   * Relative to the file root (API: /api/files/, fixture mode: site root) or absolute.
   */
  url: string;
  /**
   * LPS = DICOM patient coordinates; RAS = NIfTI convention; model = arbitrary model space.
   */
  coordinateSystem: 'LPS' | 'RAS' | 'model';
  units: 'mm' | 'm' | 'arbitrary';
  upAxis?: 'x' | 'y' | 'z';
  /**
   * Multiply vertex coordinates by this to obtain `units`.
   */
  scale: number;
  /**
   * Optional column-major 4x4 from mesh space to coordinateSystem.
   *
   * @minItems 16
   * @maxItems 16
   */
  transform?: [
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number,
    number
  ];
  registeredToAvatar: boolean;
  provenance: {
    method: 'segmentation_model' | 'manual_segmentation' | 'licensed_atlas' | 'placeholder';
    tool?: string;
    modelVersion?: string;
    createdAt: Timestamp;
    license?: string;
    notes?: string;
  };
  reviewStatus: 'unreviewed' | 'reviewed' | 'rejected';
  /**
   * True when the file is a stand-in shape, not a reconstruction. The UI must label it as such.
   */
  placeholder: boolean;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "SuggestedAction".
 */
export interface SuggestedAction {
  id: string;
  action: string;
  rationale: string;
  clinicalQuestionIds: string[];
  evidenceIds: string[];
  externalEvidence?: EvidenceReference[];
  expectedInformationGain?: string;
  /**
   * Always true. Patient4D never submits orders.
   */
  requiresClinicianReview: true;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ClinicalQuestion".
 */
export interface ClinicalQuestion {
  id: string;
  question: string;
  anatomyIds: AnatomyId[];
  status: 'unresolved' | 'partially_resolved' | 'characterized' | 'not_applicable';
  priority: 'low' | 'medium' | 'high';
  evidenceIds: string[];
  missingInformation?: string[];
  decisionRelevance?: string;
  /**
   * Why the status is what it is, in terms of evidence.
   */
  statusRationale?: string;
  suggestedActions?: SuggestedAction[];
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ClinicalIntervention".
 */
export interface ClinicalIntervention {
  id: string;
  label: string;
  kind: 'medication' | 'procedure' | 'respiratory_support' | 'other';
  startedAt: Timestamp;
  endedAt?: Timestamp;
  availableAt: Timestamp;
  evidenceIds: string[];
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ClinicalEvent".
 */
export interface ClinicalEvent {
  id: string;
  kind: 'presentation' | 'observation' | 'imaging' | 'intervention' | 'assessment';
  label: string;
  occurredAt: Timestamp;
  availableAt: Timestamp;
  studyId?: string;
  refIds?: string[];
}
/**
 * The one shared patient representation. Avatar, copilot, timeline and imaging panel all read this and nothing else.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "PatientState".
 */
export interface PatientState {
  schemaVersion: string;
  patientId: string;
  encounterId?: string;
  /**
   * Nothing with availableAt later than this is included.
   */
  asOf: string;
  /**
   * Monotonic per patient. Increases whenever the derived state changes.
   */
  version: number;
  /**
   * True when asOf was requested explicitly and is earlier than the latest state.
   */
  isHistorical?: boolean;
  source?: 'fixture' | 'wintehr';
  synthetic?: boolean;
  demographics: PatientDemographics;
  observations: ClinicalObservation[];
  findings: ClinicalFinding[];
  problems: ClinicalProblem[];
  organs: {
    [k: string]: OrganState;
  };
  imagingStudies: ImagingStudy[];
  clinicalQuestions: ClinicalQuestion[];
  interventions: ClinicalIntervention[];
  timeline: ClinicalEvent[];
  evidence: EvidenceReference[];
}
/**
 * One server-sent event from POST /api/agent/chat/stream: the model's thinking (summarized) and each step as they happen, then the final AgentResponse, or an error.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "AgentStreamEvent".
 */
export interface AgentStreamEvent {
  type: 'thinking' | 'step' | 'answer' | 'error';
  /**
   * thinking: the next piece of the model's thinking summary.
   */
  text?: string;
  /**
   * step: what the agent is doing, in plain language.
   */
  label?: string;
  response?: AgentResponse;
  code?: string;
  message?: string;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "AgentResponse".
 */
export interface AgentResponse {
  id: string;
  patientId: string;
  /**
   * The state version the agent reasoned over. The UI flags the response stale when the current version is higher.
   */
  patientStateVersion: number;
  asOf?: Timestamp;
  generatedAt: Timestamp;
  /**
   * mock = scripted, not an LLM. The UI shows this.
   */
  mode: 'mock' | 'llm';
  assessment: string;
  claims: AgentClaim[];
  evidenceIds: string[];
  /**
   * ClinicalQuestion ids.
   */
  resolvedQuestions: string[];
  remainingQuestions: ClinicalQuestion[];
  suggestedActions: SuggestedAction[];
  /**
   * @maxItems 12
   */
  visualCommands:
    | []
    | [VisualCommand]
    | [VisualCommand, VisualCommand]
    | [VisualCommand, VisualCommand, VisualCommand]
    | [VisualCommand, VisualCommand, VisualCommand, VisualCommand]
    | [VisualCommand, VisualCommand, VisualCommand, VisualCommand, VisualCommand]
    | [VisualCommand, VisualCommand, VisualCommand, VisualCommand, VisualCommand, VisualCommand]
    | [
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand
      ]
    | [
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand
      ]
    | [
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand
      ]
    | [
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand
      ]
    | [
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand
      ]
    | [
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand,
        VisualCommand
      ];
  /**
   * Questions the clinician might ask next, following on from this answer. The copilot offers them as suggestions; nothing is asked automatically.
   *
   * @maxItems 3
   */
  followUpQuestions?: [] | [string] | [string, string] | [string, string, string];
  /**
   * FHIR resources the agent read or checked in the EHR while answering.
   */
  fhirSources?: FhirSource[];
  /**
   * E.g. commands dropped by server-side validation.
   */
  warnings?: string[];
}
/**
 * One statement in an assessment with its epistemic status. Lets the UI separate established relationships from plausible explanations.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "AgentClaim".
 */
export interface AgentClaim {
  text: string;
  certainty: 'established' | 'plausible' | 'speculative';
  evidenceIds: string[];
}
/**
 * A FHIR resource behind the answer's evidence, as fetched from the EHR while answering (read-only).
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "FhirSource".
 */
export interface FhirSource {
  evidenceId: string;
  resourceType: string;
  resourceId: string;
  /**
   * wintehr = fetched live from the WintEHR FHIR server; fixture = the committed FHIR bundle.
   */
  source: 'wintehr' | 'fixture';
  /**
   * found / not_found in the EHR; unavailable = the EHR could not be reached; not_checked = a resource type the adapter cannot read.
   */
  status: 'found' | 'not_found' | 'unavailable' | 'not_checked';
  /**
   * true when the agent read the resource in full; false when it was only checked because the answer cites it.
   */
  readByAgent: boolean;
}
/**
 * Ask the agent which questions the clinician should consider at this timepoint.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "SuggestionRequest".
 */
export interface SuggestionRequest {
  patientId: string;
  patientStateVersion: number;
  selectedTimepoint?: Timestamp;
  role?: ClinicianRole;
}
/**
 * A question the agent suggests the clinician consider, grounded in the record. A prompt for the clinician, not a finding and not an order.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "SuggestedQuestion".
 */
export interface SuggestedQuestion {
  id: string;
  question: string;
  /**
   * One sentence: what in the record prompts this question.
   */
  rationale: string;
  /**
   * high = could change immediate management or safety; medium = affects the diagnosis or plan this admission; low = useful context. The list is ordered by this, highest first.
   */
  priority: 'high' | 'medium' | 'low';
  /**
   * The kind of concern: data that conflict, raised by imaging, raised by a lab or vital sign, information missing from the record, or about the current treatment.
   */
  category: 'conflicting_data' | 'imaging' | 'labs_vitals' | 'missing_information' | 'treatment';
  evidenceIds: string[];
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "AgentSuggestions".
 */
export interface AgentSuggestions {
  patientId: string;
  patientStateVersion: number;
  asOf?: Timestamp;
  generatedAt: Timestamp;
  /**
   * mock = scripted, not an LLM. The UI shows this.
   */
  mode: 'mock' | 'llm';
  /**
   * Who is using the copilot, chosen once in the copilot. Tailors suggested questions and answer framing; never changes the rules.
   */
  role?: 'radiologist' | 'primary_care' | 'emergency' | 'hospitalist';
  /**
   * Every concern the agent finds, ordered by priority (highest first); there is no target count. The ceiling only guards the panel.
   *
   * @maxItems 10
   */
  questions:
    | []
    | [SuggestedQuestion]
    | [SuggestedQuestion, SuggestedQuestion]
    | [SuggestedQuestion, SuggestedQuestion, SuggestedQuestion]
    | [SuggestedQuestion, SuggestedQuestion, SuggestedQuestion, SuggestedQuestion]
    | [SuggestedQuestion, SuggestedQuestion, SuggestedQuestion, SuggestedQuestion, SuggestedQuestion]
    | [
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion
      ]
    | [
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion
      ]
    | [
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion
      ]
    | [
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion
      ]
    | [
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion,
        SuggestedQuestion
      ];
  warnings?: string[];
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ConversationTurn".
 */
export interface ConversationTurn {
  role: 'clinician' | 'agent';
  text: string;
}
/**
 * POST /agent/chat body.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "AgentRequest".
 */
export interface AgentRequest {
  patientId: string;
  patientStateVersion: number;
  question: string;
  selectedAnatomyId?: AnatomyId;
  selectedTimepoint?: Timestamp;
  /**
   * @maxItems 40
   */
  conversation?: ConversationTurn[];
  role?: ClinicianRole;
}
/**
 * Who and what the workspace is showing. Produced by the EHR adapter (fixture or WintEHR launch).
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "PatientContext".
 */
export interface PatientContext {
  patientId: string;
  encounterId?: string;
  source: 'fixture' | 'wintehr';
  /**
   * Link back to the patient chart in the host EHR.
   */
  returnUrl?: string;
  userDisplay?: string;
}
/**
 * POST /imaging/ingest body.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "IngestRequest".
 */
export interface IngestRequest {
  patientId: string;
  studyId: string;
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "IngestResult".
 */
export interface IngestResult {
  status: 'ingested' | 'duplicate' | 'failed';
  studyId: string;
  patientStateVersion: number;
  message?: string;
  warnings?: string[];
}
/**
 * Every non-2xx response body.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ApiError".
 */
export interface ApiError {
  error: {
    code:
      | 'patient_not_found'
      | 'study_not_found'
      | 'asset_not_found'
      | 'invalid_request'
      | 'stale_state'
      | 'agent_unavailable'
      | 'ehr_unavailable'
      | 'imaging_failed'
      | 'internal';
    message: string;
    details?: {};
  };
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "AnatomyStructure".
 */
export interface AnatomyStructure {
  id: AnatomyId;
  label: string;
  parentId?: AnatomyId;
  laterality?: 'left' | 'right' | 'bilateral';
  /**
   * Mappings to standard terminologies. Leave empty until verified against a terminology server; do not guess codes.
   */
  terminology?: Coding[];
}
/**
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "AnatomyRegistry".
 */
export interface AnatomyRegistry {
  version: string;
  structures: AnatomyStructure[];
}
/**
 * Input to report extraction: one radiology report.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "RadiologyReport".
 */
export interface RadiologyReport {
  id: string;
  patientId: string;
  studyId?: string;
  modality: string;
  description?: string;
  performedAt?: Timestamp;
  /**
   * Full report text, exactly as signed.
   */
  text: string;
  /**
   * True only for invented demonstration reports. Only synthetic reports may be sent to an external model API.
   */
  synthetic: boolean;
}
/**
 * One finding extracted from a radiology report, before mapping to standard codes.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ReportFinding".
 */
export interface ReportFinding {
  id: string;
  reportId: string;
  /**
   * The report text the finding comes from, verbatim.
   */
  quote: string;
  /**
   * Character offsets of `quote` in the report text (end exclusive), computed by Patient4D, not by the model.
   */
  span: {
    start: number;
    end: number;
  };
  /**
   * Plain name of the finding without laterality, severity or change, e.g. 'pleural effusion'. Used to search the vocabularies.
   */
  term: string;
  /**
   * Local concept key from the concept map when the finding is one Patient4D already knows; absent for new concepts.
   */
  concept?: string;
  /**
   * Body site as written in the report.
   */
  anatomyText?: string;
  anatomyIds: AnatomyId[];
  laterality: 'left' | 'right' | 'bilateral' | 'not_applicable' | 'unspecified';
  assertion: Assertion;
  severity?: Severity;
  /**
   * Only when the report states a change against a prior study.
   */
  trajectory?: 'improving' | 'stable' | 'worsening' | 'unknown';
  measurement?: Measurement;
  section: 'findings' | 'impression' | 'other';
}
/**
 * Output of report extraction for one report.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ReportExtraction".
 */
export interface ReportExtraction {
  reportId: string;
  patientId: string;
  studyId?: string;
  synthetic: boolean;
  extractor: {
    name: string;
    model?: string;
    /**
     * Model that actually produced the answer (differs from `model` after a fallback).
     */
    servedBy?: string;
    promptVersion: string;
  };
  extractedAt: Timestamp;
  findings: ReportFinding[];
  /**
   * Findings dropped or problems found, e.g. a quote that is not in the report.
   */
  warnings: string[];
}
/**
 * A standard-vocabulary concept found by search. A candidate only: never a code until a person accepts it.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "ConceptCandidate".
 */
export interface ConceptCandidate {
  vocabularyId: string;
  conceptId: number;
  conceptCode: string;
  conceptName: string;
  domainId: string;
  conceptClassId?: string;
  standard: boolean;
  /**
   * Name or synonym that matched the search.
   */
  matchedName?: string;
  exactName: boolean;
}
/**
 * Candidate standard concepts for one extracted term, for human review.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "MappingCandidates".
 */
export interface MappingCandidates {
  term: string;
  kind: 'finding' | 'anatomy' | 'measurement';
  /**
   * Local concept key, when known.
   */
  concept?: string;
  /**
   * Reviewed codes already in the concept map; when present, no search is needed.
   */
  conceptMapCodes?: Coding[];
  occurrences: number;
  quotes: string[];
  candidates: ConceptCandidate[];
  /**
   * Matching RadElement CDEs (findings and measurements only).
   */
  radElement?: RadElementCandidate[];
}
/**
 * A RadElement common data element whose name or values match a term. A hint for meaning and allowed values, not a code.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "RadElementCandidate".
 */
export interface RadElementCandidate {
  /**
   * RadElement element id, e.g. RDE733.
   */
  elementId: string;
  name: string;
  status: string;
  valueType: string;
  unit?: string;
  /**
   * Allowed values (value set), when the element has one.
   */
  values: {
    code: string;
    name: string;
  }[];
  /**
   * Sets the element belongs to (id and name).
   */
  sets: string[];
  /**
   * Codes RadElement lists for the element itself (rare).
   */
  indexCodes: Coding[];
  matchedOn: 'name' | 'value';
  score: number;
}
/**
 * Step 4 of report mapping: the model's pick among the vocabulary candidates for one term, with rule checks and a critic's verdict.
 *
 * This interface was referenced by `Patient4DContractsRoot`'s JSON-Schema
 * via the `definition` "MappingProposal".
 */
export interface MappingProposal {
  term: string;
  kind: 'finding' | 'anatomy' | 'measurement';
  /**
   * Local concept key, when known.
   */
  concept?: string;
  /**
   * already_mapped: reviewed codes exist. proposed: model choice that passed the rule checks and the critic. needs_review: a choice with a failed check, a doubtful critic, low confidence or a narrower/related relationship. no_match: no candidate fits. Every status still goes to a person; none of them is a code.
   */
  status: 'already_mapped' | 'proposed' | 'needs_review' | 'no_match';
  proposal?: {
    concept: ConceptCandidate;
    relationship: 'exact' | 'broader' | 'narrower' | 'related';
    confidence: 'high' | 'medium' | 'low';
    reason: string;
  };
  critic?: {
    verdict: 'agree' | 'disagree' | 'unsure';
    reason: string;
  };
  /**
   * Rule-check problems found with the proposal; empty when it passed.
   */
  checks: string[];
  /**
   * Every phrasing searched in the vocabulary, the extracted term first.
   */
  searchedTerms: string[];
  model?: string;
  promptVersion?: string;
  /**
   * The RadElement CDE the model picked from the listed ones, if any.
   */
  radElement?: {
    elementId: string;
    name: string;
    status: string;
    reason: string;
    /**
     * The element's allowed values, or its value type and unit.
     */
    values?: string[];
  };
}
