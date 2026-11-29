/**
 * Where Patient4D is served, and the launch URL for a patient.
 *
 * Default is the relative path /patient4d/ on the WintEHR origin (the Vite dev
 * proxy or nginx routes it to the Patient4D app), so the same WintEHR build
 * works on any host. REACT_APP_PATIENT4D_URL overrides it at build time for
 * setups without that route, e.g. http://localhost:5180/.
 */
export const patient4dBase = () => {
  const configured = import.meta.env.REACT_APP_PATIENT4D_URL || '/patient4d/';
  return configured.endsWith('/') ? configured : `${configured}/`;
};

/** The launch contract: ?patient=<FHIR Patient id>[&encounter=<FHIR Encounter id>]. Ids only, never clinical data. */
export const buildLaunchUrl = (patientId, encounterId, base = patient4dBase()) => {
  const params = new URLSearchParams({ patient: patientId });
  if (encounterId) params.set('encounter', encounterId);
  return `${base}?${params.toString()}`;
};
