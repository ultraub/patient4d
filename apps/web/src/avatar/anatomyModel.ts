/**
 * The anatomical model as data: which meshes draw which anatomy id.
 *
 * The model is generic reference anatomy (HRA 3D Reference Object Library v1.9,
 * male or female, CC BY 4.0, modified; see assets/MODEL_LICENCE.md and
 * assets/MODEL_LICENCE_FEMALE.md). Both files have the same nodes. Meshes are
 * indexed by `userData.anatomyId` (the glTF node extras), never by node name:
 * GLTFLoader strips "." and ":" from names. Context parts (skin, septum,
 * tricuspid and pulmonary valves, papillary muscles) have anatomyId null and
 * are drawn for orientation only.
 *
 * Coordinates are the model's own: metres, +Y up, +X is the patient's LEFT
 * (viewer's right in an anterior view), +Z anterior.
 */
import * as THREE from 'three';
import { anatomy, type OrganState } from '@patient4d/contracts';

export interface AnatomyPart {
  /** Registry id, or null for a context part. */
  anatomyId: string | null;
  /** glTF node name as loaded (sanitised by GLTFLoader; for debugging only). */
  name: string;
  geometry: THREE.BufferGeometry;
  /** World transform of the source node (includes the quantisation transform). */
  position: THREE.Vector3;
  quaternion: THREE.Quaternion;
  scale: THREE.Vector3;
  /** World-space bounds. */
  box: THREE.Box3;
  /** True for geometry made for Patient4D rather than taken from the source (pleural spaces, legs, skin). */
  derived: boolean;
  derivation?: string;
  sourceNode: string[];
}

export interface AnatomyModel {
  parts: AnatomyPart[];
  /** Parts with a registry id (selectable, coloured by organStyle). */
  anatomyParts: AnatomyPart[];
  /** Parts with anatomyId null (neutral, never selectable). */
  contextParts: AnatomyPart[];
  /** Ids that have at least one mesh of their own. */
  drawnIds: string[];
  /**
   * The drawn ids an id stands for: itself and its registry descendants that
   * have meshes (body, head, thorax, abdomen, heart expand to their contents); if
   * none of those is drawn, the nearest ancestor that resolves.
   */
  resolve: (anatomyId: string) => string[];
  partsFor: (anatomyIds: string[]) => AnatomyPart[];
  /** World bounds of everything the ids resolve to, or null. */
  box: (anatomyIds: string[]) => THREE.Box3 | null;
  centroid: (anatomyIds: string[]) => THREE.Vector3 | null;
  /** Derivation notes for the derived structures among the ids (pleural spaces, legs). */
  derivedNotes: (anatomyIds: string[]) => { anatomyId: string; derivation: string }[];
}

const asStrings = (value: unknown): string[] => (Array.isArray(value) ? value.filter((v): v is string => typeof v === 'string') : []);

/** Index a loaded glTF scene. The scene is not modified apart from updating its world matrices. */
export function buildAnatomyModel(scene: THREE.Object3D): AnatomyModel {
  scene.updateMatrixWorld(true);
  const parts: AnatomyPart[] = [];
  scene.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    const data = mesh.userData ?? {};
    const anatomyId = typeof data.anatomyId === 'string' ? data.anatomyId : null;
    const position = new THREE.Vector3(), quaternion = new THREE.Quaternion(), scale = new THREE.Vector3();
    mesh.matrixWorld.decompose(position, quaternion, scale);
    if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
    parts.push({
      anatomyId,
      name: mesh.name,
      geometry: mesh.geometry,
      position,
      quaternion,
      scale,
      box: mesh.geometry.boundingBox!.clone().applyMatrix4(mesh.matrixWorld),
      derived: data.derived === true,
      derivation: typeof data.derivation === 'string' ? data.derivation : undefined,
      sourceNode: asStrings(data.sourceNode),
    });
  });

  const byId = new Map<string, AnatomyPart[]>();
  for (const part of parts) if (part.anatomyId) byId.set(part.anatomyId, [...(byId.get(part.anatomyId) ?? []), part]);

  const descendants = (id: string): string[] => [id, ...anatomy.children(id).flatMap(descendants)];
  const resolve = (anatomyId: string): string[] => {
    for (let id: string | undefined = anatomyId; id; id = anatomy.parent(id)) {
      const drawn = descendants(id).filter((d) => byId.has(d));
      if (drawn.length) return drawn;
    }
    return [];
  };
  const partsFor = (anatomyIds: string[]) => [...new Set(anatomyIds.flatMap(resolve))].flatMap((id) => byId.get(id) ?? []);
  const box = (anatomyIds: string[]) => {
    const selected = partsFor(anatomyIds);
    if (!selected.length) return null;
    return selected.reduce((acc, part) => acc.union(part.box), new THREE.Box3());
  };
  return {
    parts,
    anatomyParts: parts.filter((p) => p.anatomyId !== null),
    contextParts: parts.filter((p) => p.anatomyId === null),
    drawnIds: [...byId.keys()],
    resolve,
    partsFor,
    box,
    centroid: (anatomyIds) => box(anatomyIds)?.getCenter(new THREE.Vector3()) ?? null,
    derivedNotes: (anatomyIds) => {
      const notes = new Map<string, string[]>();
      for (const part of partsFor(anatomyIds)) {
        if (part.anatomyId && part.derived && part.derivation) notes.set(part.anatomyId, [...(notes.get(part.anatomyId) ?? []), part.derivation]);
      }
      return [...notes].map(([anatomyId, texts]) => ({ anatomyId, derivation: combineDerivations(texts) }));
    },
  };
}

/**
 * One note for an id drawn by several derived meshes (e.g. the two legs): keep only the clauses
 * every mesh's derivation shares, so side-specific text ("this is the right leg") drops out.
 */
export function combineDerivations(texts: string[]): string {
  const unique = [...new Set(texts)];
  if (unique.length <= 1) return unique[0] ?? '';
  const clauses = (text: string) => text.split(/(?<=[.;])\s+/);
  const shared = clauses(unique[0]).filter((clause) => unique.every((text) => clauses(text).includes(clause)));
  return shared.join(' ').replace(/;(\s+[A-Z])/g, '.$1').replace(/;$/, '.');
}

/** Translucent envelopes: a click passes through them to any anatomy behind. */
export const ENVELOPE_IDS = new Set(['pleural_space_left', 'pleural_space_right']);
const isChamber = (id: string) => /^heart\.(left|right)_(atrium|ventricle)$/.test(id);
const isValve = (id: string) => /^heart\.\w+_valve$/.test(id);

/**
 * Which structure a click selects, given the anatomy ids hit along the ray,
 * nearest first (context parts are never in this list).
 *
 * Rule:
 * 1. Pleural spaces are translucent envelopes around the lungs. A hit on a
 *    pleural space passes through to the first other structure behind it, so
 *    a click over a lung selects the lung. A pleural space is selected only
 *    where nothing else is behind the hit (its rim beyond the lung), or from
 *    the structure list.
 * 2. Heart valves sit inside the chambers. A hit on a chamber passes through to
 *    a valve if the ray reaches one, so the valves are clickable from outside.
 * 3. Otherwise the nearest structure wins.
 *
 * Clicking again where the selected structure was picked cycles through what is behind it:
 * with `selectedId` among the candidates under the click, the next candidate along the ray is
 * returned, and after the last one, null (deselect). A click over a lung therefore reaches the
 * heart behind it on the second click.
 */
export function pickAnatomy(hitIds: string[], selectedId: string | null = null): string | null {
  const candidates = pickCandidates(hitIds);
  if (selectedId === null) return candidates[0] ?? null;
  const at = candidates.indexOf(selectedId);
  if (at === -1) return candidates[0] ?? null;
  return candidates[at + 1] ?? null;
}

/** Distinct structures under a click, in selection order: the rule's pick first, then the rest by depth. */
function pickCandidates(hitIds: string[]): string[] {
  const hits = [...new Set(hitIds)];
  const solid = hits.filter((id) => !ENVELOPE_IDS.has(id));
  let first = solid[0] ?? hits[0];
  if (!first) return [];
  if (isChamber(first)) first = hits.slice(hits.indexOf(first)).find(isValve) ?? first;
  // Envelopes stay reachable only where nothing solid is under the click.
  const rest = (solid.length ? solid : hits).filter((id) => id !== first);
  return [first, ...rest];
}

/** Structures in the keyboard-accessible chip list: everything except the whole-region groups. */
export const LISTED_IDS = anatomy.ids().filter((id) => !['body', 'head', 'thorax', 'abdomen'].includes(id));

/** Lungs and their lobes (both sides): the silhouette the pleura is drawn around. */
export const isLungId = (id: string) => /^lung_(left|right)(\.|$)/.test(id);

/**
 * Drawn ids that fade while a focus is active: everything outside the focused structures and their
 * children (as the model resolves them). No focus, nothing fades.
 */
export function focusFadedIds(model: Pick<AnatomyModel, 'drawnIds' | 'resolve'>, focusAnatomyIds: string[]): Set<string> {
  if (!focusAnatomyIds.length) return new Set();
  const kept = new Set(focusAnatomyIds.flatMap(model.resolve));
  if (!kept.size) return new Set();
  return new Set(model.drawnIds.filter((id) => !kept.has(id)));
}

/** An id and its registry descendants (groups included). */
export const registryDescendants = (id: string): string[] => [id, ...anatomy.children(id).flatMap(registryDescendants)];

/** Ids a focus keeps markers for (the focused structures and their registry children), or null without a focus. */
export function focusScope(focusAnatomyIds: string[]): Set<string> | null {
  return focusAnatomyIds.length ? new Set(focusAnatomyIds.flatMap(registryDescendants)) : null;
}

/** The nearest registry ancestor shared by all ids (an id is its own ancestor). */
export function commonAncestor(ids: string[]): string {
  const chain = (id: string) => { const out: string[] = []; for (let x: string | undefined = id; x; x = anatomy.parent(x)) out.push(x); return out; };
  const others = ids.slice(1).map((id) => new Set(chain(id)));
  return chain(ids[0]).find((candidate) => others.every((set) => set.has(candidate))) ?? ids[0];
}

/** Top centre of a box: where a marker sits above a structure. */
const topCentre = (box: THREE.Box3) => new THREE.Vector3((box.min.x + box.max.x) / 2, box.max.y, (box.min.z + box.max.z) / 2);

export interface MarkerAnchor {
  anatomyId: string;
  /** World point: the top centre of the structure's bounds (for a group without a mesh, of its drawn contents). */
  point: THREE.Vector3;
}

export interface GapAnchor extends MarkerAnchor {
  /** Distinct unresolved question ids. */
  questionIds: string[];
}

/**
 * One anchor per structure with unresolved questions, whatever its assessment (an unassessed
 * wireframe with open questions gets a badge too). Groups without a mesh (body, thorax, abdomen,
 * heart) anchor at the bounds of what they resolve to. With a focus, only the focused structures
 * and their children keep anchors.
 */
export function gapAnchors(model: Pick<AnatomyModel, 'box'>, organs: Record<string, OrganState | undefined>, focusAnatomyIds: string[] = []): GapAnchor[] {
  const scope = focusScope(focusAnatomyIds);
  const anchors: GapAnchor[] = [];
  for (const id of anatomy.ids()) {
    const questionIds = [...new Set(organs[id]?.unresolvedQuestionIds ?? [])];
    if (!questionIds.length || (scope && !scope.has(id))) continue;
    const box = model.box([id]);
    if (!box || box.isEmpty()) continue;
    anchors.push({ anatomyId: id, questionIds, point: topCentre(box) });
  }
  return anchors;
}

/**
 * Anchors for trajectory tags: listed structures (not the whole-region groups) whose tag is
 * not null, filtered by the focus like the badges.
 */
export function tagAnchors(model: Pick<AnatomyModel, 'box'>, organs: Record<string, OrganState | undefined>, tagFor: (organ: OrganState | undefined) => string | null, focusAnatomyIds: string[] = []): (MarkerAnchor & { text: string })[] {
  const scope = focusScope(focusAnatomyIds);
  const anchors: (MarkerAnchor & { text: string })[] = [];
  for (const id of LISTED_IDS) {
    const text = tagFor(organs[id]);
    if (!text || (scope && !scope.has(id))) continue;
    const box = model.box([id]);
    if (!box || box.isEmpty()) continue;
    anchors.push({ anatomyId: id, point: topCentre(box), text });
  }
  return anchors;
}

export interface CanvasPlacement {
  /** CSS pixels from the canvas's top left, inside the margins. */
  x: number;
  y: number;
  /** The point is outside the view (or behind the camera); x, y are pinned to the edge towards it. */
  offscreen: boolean;
  /** Arrow towards the point when off screen, else ''. */
  arrow: string;
}

const ARROWS = ['→', '↗', '↑', '↖', '←', '↙', '↓', '↘'];

/**
 * Canvas position of a projected point (normalised device coordinates; z > 1 is behind the camera),
 * clamped inside the margins. Off-screen points are pinned to the edge in their direction, with an arrow.
 */
export function placeOnCanvas(ndc: { x: number; y: number; z: number }, width: number, height: number, margin: { left: number; right: number; top: number; bottom: number }): CanvasPlacement {
  const behind = ndc.z > 1;
  let { x: dx, y: dy } = ndc;
  const offscreen = behind || Math.abs(dx) > 1 || Math.abs(dy) > 1;
  if (behind) { dx = -dx; dy = -dy; }
  if (offscreen) {
    const m = Math.max(Math.abs(dx), Math.abs(dy), 1e-6);
    dx /= m; dy /= m;
  }
  const clamp = (v: number, lo: number, hi: number) => Math.min(Math.max(v, lo), Math.max(lo, hi));
  const x = clamp(((dx + 1) / 2) * width, margin.left, width - margin.right);
  const y = clamp(((1 - dy) / 2) * height, margin.top, height - margin.bottom);
  const octant = ((Math.round(Math.atan2(dy, dx) / (Math.PI / 4)) % 8) + 8) % 8;
  return { x, y, offscreen, arrow: offscreen ? ARROWS[octant] : '' };
}

export interface BadgeInput {
  anatomyId: string;
  questionIds: string[];
  x: number;
  y: number;
  offscreen: boolean;
  arrow: string;
}

export interface BadgeCluster {
  /** What a click selects: the structure, or for a cluster the nearest common ancestor of its members. */
  anatomyId: string;
  memberIds: string[];
  /** Distinct question ids across the members. */
  questionIds: string[];
  /** Mean position of the members. */
  x: number;
  y: number;
  offscreen: boolean;
  arrow: string;
}

/**
 * Greedy clustering in screen space: a badge joins the first cluster whose centre is within
 * `thresholdPx`; questions shared by members are counted once.
 */
export function clusterBadges(badges: BadgeInput[], thresholdPx: number): BadgeCluster[] {
  const clusters: (BadgeCluster & { questions: Set<string> })[] = [];
  for (const badge of badges) {
    const near = clusters.find((c) => Math.hypot(c.x - badge.x, c.y - badge.y) < thresholdPx);
    if (!near) {
      clusters.push({ ...badge, memberIds: [badge.anatomyId], questions: new Set(badge.questionIds), questionIds: [] });
      continue;
    }
    const n = near.memberIds.length;
    near.x = (near.x * n + badge.x) / (n + 1);
    near.y = (near.y * n + badge.y) / (n + 1);
    near.memberIds.push(badge.anatomyId);
    badge.questionIds.forEach((q) => near.questions.add(q));
    near.offscreen = near.offscreen && badge.offscreen;
    near.arrow = near.offscreen ? near.arrow || badge.arrow : '';
  }
  return clusters.map(({ questions, ...c }) => ({ ...c, anatomyId: commonAncestor(c.memberIds), questionIds: [...questions] }));
}
