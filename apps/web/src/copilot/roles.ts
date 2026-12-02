import type { ClinicianRole } from '@patient4d/contracts';

/** Who is using the copilot. Chosen once; it tailors suggested questions and answer framing, never the rules. */
export const ROLES: { id: ClinicianRole; label: string; focus: string }[] = [
  { id: 'radiologist', label: 'Radiologist', focus: 'Imaging first: comparisons with priors, unexpected findings, imaging vs the record.' },
  { id: 'primary_care', label: 'Primary care (PCP)', focus: 'The longer course: baseline, medications, outstanding results, follow-up.' },
  { id: 'emergency', label: 'ED physician', focus: 'What is urgent: immediate risks, must-not-miss diagnoses, disposition.' },
  { id: 'hospitalist', label: 'Hospitalist', focus: 'The admission: response to treatment, trends, readiness for discharge.' },
];

export const roleLabel = (role: ClinicianRole | null | undefined) => ROLES.find((r) => r.id === role)?.label ?? null;

/** Scripted lead question per role, mirroring the backend mock (p4d/agent/roles.py). */
export const ROLE_LEAD: Record<ClinicianRole, (study: string) => string> = {
  radiologist: (study) => `How does the ${study} compare with the prior imaging, and what is new or unexpected?`,
  primary_care: () => "What changed from this patient's baseline, and what needs follow-up after this admission?",
  emergency: () => 'What here is most urgent, and what diagnosis must not be missed?',
  hospitalist: () => 'Is the current treatment working, and what is still in the way of discharge?',
};

const KEY = 'p4d.clinicianRole';

export function loadRole(): ClinicianRole | null {
  try {
    const saved = globalThis.localStorage?.getItem(KEY);
    return ROLES.some((r) => r.id === saved) ? (saved as ClinicianRole) : null;
  } catch {
    return null;
  }
}

export function saveRole(role: ClinicianRole | null) {
  try {
    if (role) globalThis.localStorage?.setItem(KEY, role);
    else globalThis.localStorage?.removeItem(KEY);
  } catch {
    /* storage unavailable: the choice lasts for this session only */
  }
}
