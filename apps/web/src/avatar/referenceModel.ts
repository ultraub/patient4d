import type { PatientState } from '@patient4d/contracts';
import maleUrl from './assets/hra-male-avatar.glb?url';
import femaleUrl from './assets/hra-female-avatar.glb?url';

/** The generic reference bodies the avatar can draw (HRA 3D Reference Object Library v1.9). */
export type ReferenceBody = 'male' | 'female';

type Sex = PatientState['demographics']['sex'];

/**
 * Female patients get the female reference body. Male patients, and patients whose sex is recorded as
 * other or unknown, get the male one; the caption says so (see referenceCaption).
 */
export function referenceBodyFor(sex: Sex | undefined): ReferenceBody {
  return sex === 'female' ? 'female' : 'male';
}

export const REFERENCE_MODEL_URL: Record<ReferenceBody, string> = { male: maleUrl, female: femaleUrl };

/** The on-screen label for the reference body: what it is, its licence, and how it relates to the patient. */
export function referenceCaption(sex: Sex | undefined): string {
  const body = referenceBodyFor(sex);
  const source = body === 'female'
    ? 'Anatomy: HRA 3D Reference Object Library (female v1.9; liver and bowel fitted from male v1.9), CC BY 4.0, modified.'
    : 'Anatomy: HRA 3D Reference Object Library (male v1.9), CC BY 4.0, modified.';
  const mismatch = sex === body ? '' : ` Patient's sex is recorded as ${sex ?? 'unknown'}; the male reference body is shown.`;
  return `Generic ${body} reference anatomy, not this patient's.${mismatch} ${source} Viewer's right is the patient's left.`;
}
