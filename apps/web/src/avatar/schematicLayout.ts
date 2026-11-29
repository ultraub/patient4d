/**
 * SCHEMATIC geometry: one primitive per anatomy id, positioned to read as a
 * torso. This is a diagram, not anatomy. Workstream 3 replaces it with a
 * licensed anatomical model; only this file and AvatarScene need to change,
 * because everything else addresses structures by anatomy id.
 *
 * Coordinates: metres-ish, +Y up, +X is the patient's LEFT (viewer's right,
 * as in a frontal radiograph), +Z toward the viewer.
 */
export interface SchematicPart {
  anatomyId: string;
  shape: 'ellipsoid' | 'capsule' | 'torus';
  position: [number, number, number];
  /** ellipsoid: radii; capsule: [radius, length, unused]; torus: [ring radius, tube radius, unused] */
  size: [number, number, number];
  rotation?: [number, number, number];
  /** Containers are drawn as faint shells and are not coloured by the layer. */
  container?: boolean;
  /** A translucent envelope coloured by the layer, drawn around its sub-structures (the heart as a whole). */
  shell?: boolean;
}

export const SCHEMATIC_PARTS: SchematicPart[] = [
  { anatomyId: 'thorax', shape: 'ellipsoid', position: [0, 0.42, 0], size: [0.36, 0.34, 0.2], container: true },
  { anatomyId: 'abdomen', shape: 'ellipsoid', position: [0, -0.16, 0], size: [0.31, 0.26, 0.19], container: true },

  { anatomyId: 'lung_right', shape: 'ellipsoid', position: [-0.19, 0.52, 0], size: [0.115, 0.17, 0.11] },
  { anatomyId: 'lung_right.lower_lobe', shape: 'ellipsoid', position: [-0.2, 0.31, 0], size: [0.12, 0.085, 0.11] },
  { anatomyId: 'pleural_space_right', shape: 'ellipsoid', position: [-0.2, 0.2, 0], size: [0.125, 0.03, 0.11] },
  { anatomyId: 'lung_left', shape: 'ellipsoid', position: [0.2, 0.52, 0], size: [0.105, 0.17, 0.11] },
  { anatomyId: 'lung_left.lower_lobe', shape: 'ellipsoid', position: [0.21, 0.31, 0], size: [0.11, 0.085, 0.11] },
  { anatomyId: 'pleural_space_left', shape: 'ellipsoid', position: [0.21, 0.2, 0], size: [0.115, 0.03, 0.11] },

  { anatomyId: 'heart', shape: 'ellipsoid', position: [0.012, 0.425, 0.058], size: [0.118, 0.112, 0.082], shell: true },
  { anatomyId: 'heart.right_atrium', shape: 'ellipsoid', position: [-0.055, 0.47, 0.06], size: [0.04, 0.045, 0.04] },
  { anatomyId: 'heart.left_atrium', shape: 'ellipsoid', position: [0.035, 0.49, 0.03], size: [0.04, 0.04, 0.04] },
  { anatomyId: 'heart.right_ventricle', shape: 'ellipsoid', position: [-0.02, 0.385, 0.085], size: [0.05, 0.06, 0.04] },
  { anatomyId: 'heart.left_ventricle', shape: 'ellipsoid', position: [0.06, 0.375, 0.06], size: [0.058, 0.075, 0.05], rotation: [0, 0, -0.35] },
  { anatomyId: 'heart.mitral_valve', shape: 'torus', position: [0.045, 0.445, 0.05], size: [0.022, 0.007, 0], rotation: [1.2, 0, 0.3] },
  { anatomyId: 'heart.aortic_valve', shape: 'torus', position: [0.005, 0.455, 0.075], size: [0.017, 0.006, 0], rotation: [1.2, 0, -0.3] },

  { anatomyId: 'kidneys', shape: 'ellipsoid', position: [-0.13, -0.1, -0.05], size: [0.045, 0.07, 0.04] },
  { anatomyId: 'kidneys', shape: 'ellipsoid', position: [0.13, -0.08, -0.05], size: [0.045, 0.07, 0.04] },

  { anatomyId: 'lower_extremities', shape: 'capsule', position: [-0.13, -0.92, 0], size: [0.085, 0.8, 0] },
  { anatomyId: 'lower_extremities', shape: 'capsule', position: [0.13, -0.92, 0], size: [0.085, 0.8, 0] },
];

/** Anatomy ids with no part of their own resolve to the nearest drawn structures. */
export const GROUPS: Record<string, string[]> = {
  heart: ['heart', 'heart.left_ventricle', 'heart.right_ventricle', 'heart.left_atrium', 'heart.right_atrium', 'heart.mitral_valve', 'heart.aortic_valve'],
  body: ['thorax', 'abdomen', 'lower_extremities'],
};

export const drawnIds = (anatomyId: string): string[] => GROUPS[anatomyId] ?? [anatomyId];

/** Centre of the drawn parts for a set of anatomy ids, used as the camera target. */
export function centroid(anatomyIds: string[]): [number, number, number] | null {
  const ids = new Set(anatomyIds.flatMap(drawnIds));
  const parts = SCHEMATIC_PARTS.filter((p) => ids.has(p.anatomyId));
  if (!parts.length) return null;
  const sum = parts.reduce((acc, p) => [acc[0] + p.position[0], acc[1] + p.position[1], acc[2] + p.position[2]], [0, 0, 0]);
  return [sum[0] / parts.length, sum[1] / parts.length, sum[2] / parts.length];
}
