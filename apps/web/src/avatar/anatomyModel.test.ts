// @vitest-environment node
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import type * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { anatomy } from '@patient4d/contracts';
import type { OrganState } from '@patient4d/contracts';
import { buildAnatomyModel, clusterBadges, commonAncestor, focusFadedIds, gapAnchors, isLungId, LISTED_IDS, pickAnatomy, placeOnCanvas, tagAnchors, type AnatomyModel, type BadgeInput } from './anatomyModel';

let model: AnatomyModel;

beforeAll(async () => {
  const file = readFileSync(fileURLToPath(new URL('./assets/hra-male-avatar.glb', import.meta.url)));
  const buffer = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength);
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const gltf = await new Promise<{ scene: THREE.Group }>((resolve, reject) => loader.parse(buffer, '', resolve, reject));
  model = buildAnatomyModel(gltf.scene);
});

describe('anatomy model (hra-male-avatar.glb)', () => {
  it('resolves every registry id to at least one mesh, directly, as a group, or via its parent', () => {
    for (const id of anatomy.ids()) {
      expect(model.partsFor([id]).length, id).toBeGreaterThan(0);
    }
  });

  it('only uses registry ids, and indexes by userData.anatomyId', () => {
    for (const id of model.drawnIds) expect(anatomy.has(id), id).toBe(true);
    expect(model.drawnIds.sort()).toEqual([
      'bowel.appendix', 'bowel.large_intestine', 'bowel.small_intestine', 'brain', 'esophagus', 'eyes',
      'heart.aortic_valve', 'heart.left_atrium', 'heart.left_ventricle', 'heart.mitral_valve', 'heart.right_atrium', 'heart.right_ventricle',
      'kidneys', 'liver', 'lower_extremities', 'lung_left', 'lung_left.lower_lobe', 'lung_right', 'lung_right.lower_lobe',
      'pleural_space_left', 'pleural_space_right', 'trachea', 'upper_extremities',
    ]);
  });

  it('expands groups without a mesh of their own', () => {
    expect(model.resolve('heart').sort()).toEqual(['heart.aortic_valve', 'heart.left_atrium', 'heart.left_ventricle', 'heart.mitral_valve', 'heart.right_atrium', 'heart.right_ventricle']);
    expect(model.resolve('abdomen').sort()).toEqual(['bowel.appendix', 'bowel.large_intestine', 'bowel.small_intestine', 'kidneys', 'liver']);
    expect(model.resolve('bowel').sort()).toEqual(['bowel.appendix', 'bowel.large_intestine', 'bowel.small_intestine']);
    expect(model.resolve('head').sort()).toEqual(['brain', 'eyes']);
    expect(model.partsFor(['eyes'])).toHaveLength(2);
    expect(model.resolve('thorax')).toContain('pleural_space_right');
    expect(model.resolve('body')).toHaveLength(model.drawnIds.length);
  });

  it('keeps context parts unaddressable and marks derived geometry', () => {
    expect(model.contextParts.length).toBe(7); // skin, septum, tricuspid and pulmonary valves, papillary muscles, irises (L, R)
    expect(model.contextParts.filter((p) => /^VH_M_iris_[LR]$/.test(p.sourceNode[0])).length).toBe(2);
    expect(model.anatomyParts.every((p) => p.anatomyId !== null)).toBe(true);
    expect(model.derivedNotes(['pleural_space_left', 'lower_extremities', 'upper_extremities', 'heart', 'head']).map((n) => n.anatomyId).sort())
      .toEqual(['brain', 'lower_extremities', 'pleural_space_left', 'upper_extremities']);
    expect(model.derivedNotes(['esophagus'])[0].derivation).toMatch(/^Generic geometry/);
  });

  it('runs the esophagus behind the trachea and left atrium, in front of the spinal cord, down to the liver', () => {
    const eso = model.box(['esophagus'])!, la = model.box(['heart.left_atrium'])!;
    expect(eso.max.y).toBeLessThan(0.64); // starts at the cricoid, below the larynx
    expect(eso.min.y).toBeGreaterThan(0.37); // ends at the gastroesophageal junction, above the kidneys
    expect(eso.min.z).toBeLessThan(la.min.z); // passes behind the left atrium
    expect(eso.min.z).toBeGreaterThan(-0.04); // in front of the vertebral column (cord at about -0.07 m)
  });

  it('places the liver, trachea and bowel from the source (HRA frame: +X patient left, +Y up, +Z anterior)', () => {
    const liver = model.box(['liver'])!, trachea = model.box(['trachea'])!, eso = model.box(['esophagus'])!;
    const kidneys = model.box(['kidneys'])!, lungs = model.box(['lung_right'])!, bowel = model.box(['bowel'])!;
    expect(model.centroid(['liver'])!.x).toBeLessThan(0); // mostly on the patient's right
    expect(liver.max.y).toBeLessThan(lungs.max.y); // under the lung, above the kidneys' lower poles
    expect(liver.min.y).toBeGreaterThan(kidneys.min.y);
    expect(trachea.max.y).toBeGreaterThan(eso.max.y); // reaches the larynx, above the esophagus
    expect(trachea.max.z).toBeGreaterThan(eso.max.z); // in front of the esophagus
    expect(bowel.max.y).toBeLessThan(liver.max.y); // the splenic flexure rises under the diaphragm, below the liver's dome
    expect(bowel.min.y).toBeLessThan(kidneys.min.y); // down into the pelvis (sigmoid colon, rectum)
    // The appendix hangs from the caecum: on the patient's right (-X), low in the abdomen, below the kidneys' upper poles.
    const appendix = model.box(['bowel.appendix'])!;
    expect(appendix.max.x).toBeLessThan(0);
    expect(appendix.max.y).toBeLessThan(kidneys.max.y);
    expect(appendix.min.y).toBeGreaterThan(bowel.min.y);
    expect(model.derivedNotes(['liver', 'trachea', 'bowel'])).toHaveLength(0); // source geometry, not generic
  });

  it('gives the legs one combined derivation note without per-side text', () => {
    const notes = model.derivedNotes(['lower_extremities']);
    expect(notes).toHaveLength(1);
    expect(notes[0].derivation).toContain('crotch-level plane');
    expect(notes[0].derivation).not.toMatch(/this is the (left|right) leg/);
  });

  it('cuts each arm from the skin at the axilla, one per side, with one combined note', () => {
    const [left, right] = ['left', 'right'].map((side) => model.anatomyParts.find((p) => p.anatomyId === 'upper_extremities' && p.derivation?.includes(`the ${side} arm`))!.box);
    expect(left.min.x).toBeGreaterThan(0.17); // patient left is +X; starts lateral to the trunk
    expect(right.max.x).toBeLessThan(-0.17);
    for (const box of [left, right]) {
      expect(box.max.y).toBeLessThan(0.47); // cut just below the axilla (0.414 m); the shoulder cap stays skin
      expect(box.min.y).toBeLessThan(0); // down to the fingertips
    }
    const notes = model.derivedNotes(['upper_extremities']);
    expect(notes).toHaveLength(1);
    expect(notes[0].derivation).toContain('axilla');
    expect(notes[0].derivation).not.toMatch(/the (left|right) arm/);
  });

  it('puts each eye in the skin eye socket, level with it and just behind the skin', () => {
    const [left, right] = ['L', 'R'].map((side) => model.anatomyParts.find((p) => p.anatomyId === 'eyes' && p.sourceNode.includes(`VH_M_sclera_${side}`))!.box);
    expect(left.min.x + left.max.x).toBeGreaterThan(0); // patient left is +X
    expect(right.min.x + right.max.x).toBeLessThan(0);
    for (const box of [left, right]) {
      expect((box.min.y + box.max.y) / 2).toBeGreaterThan(0.78);
      expect((box.min.y + box.max.y) / 2).toBeLessThan(0.795); // the sockets of VH_M_skin are at 0.786-0.789 m
      expect(box.max.z).toBeLessThan(0.104); // the skin in front of the cornea is at 0.104 m
    }
  });

  it('places the left-sided structures on +X (patient left) and gives each a focus box', () => {
    expect(model.centroid(['lung_left'])!.x).toBeGreaterThan(0);
    expect(model.centroid(['lung_right'])!.x).toBeLessThan(0);
    expect(model.box(['heart'])!.isEmpty()).toBe(false);
  });

  it('lists every registry id except the whole-region groups', () => {
    expect(LISTED_IDS).toHaveLength(25);
    expect(LISTED_IDS).toContain('brain');
    expect(LISTED_IDS).toContain('esophagus');
    expect(LISTED_IDS).toContain('eyes');
    for (const id of ['trachea', 'liver', 'bowel', 'bowel.small_intestine', 'bowel.large_intestine', 'bowel.appendix', 'upper_extremities']) expect(LISTED_IDS).toContain(id);
    expect(LISTED_IDS).not.toContain('head');
  });
});

describe('pickAnatomy', () => {
  it('passes through a pleural space to the lung behind it', () => {
    expect(pickAnatomy(['pleural_space_left', 'lung_left', 'lung_left', 'pleural_space_left'])).toBe('lung_left');
  });
  it('selects a pleural space where nothing else is behind it', () => {
    expect(pickAnatomy(['pleural_space_right', 'pleural_space_right'])).toBe('pleural_space_right');
  });
  it('passes through a chamber to a valve inside it', () => {
    expect(pickAnatomy(['heart.left_ventricle', 'heart.mitral_valve', 'heart.left_atrium'])).toBe('heart.mitral_valve');
  });
  it('otherwise selects the nearest structure, and nothing for no hits', () => {
    expect(pickAnatomy(['kidneys', 'lower_extremities'])).toBe('kidneys');
    expect(pickAnatomy([])).toBeNull();
  });
  it('clicking the selected structure again moves to the one behind it, then deselects', () => {
    const ray = ['pleural_space_left', 'lung_left', 'heart.right_ventricle', 'lung_left', 'pleural_space_left'];
    expect(pickAnatomy(ray, null)).toBe('lung_left');
    expect(pickAnatomy(ray, 'lung_left')).toBe('heart.right_ventricle');
    expect(pickAnatomy(ray, 'heart.right_ventricle')).toBeNull();
    // A selection elsewhere does not affect the pick.
    expect(pickAnatomy(ray, 'kidneys')).toBe('lung_left');
  });
  it('a single structure toggles off on the second click', () => {
    expect(pickAnatomy(['kidneys', 'kidneys'], 'kidneys')).toBeNull();
  });
  it('after the valve, cycles to the chamber in front of it', () => {
    expect(pickAnatomy(['heart.left_ventricle', 'heart.mitral_valve', 'heart.left_atrium'], 'heart.mitral_valve')).toBe('heart.left_ventricle');
  });
});

describe('focusFadedIds', () => {
  it('fades nothing without a focus', () => {
    expect(focusFadedIds(model, []).size).toBe(0);
  });
  it('keeps the focused structures and their children, fades the rest', () => {
    const faded = focusFadedIds(model, ['heart']);
    for (const id of model.resolve('heart')) expect(faded.has(id), id).toBe(false);
    expect(faded.has('lung_left')).toBe(true);
    expect(faded.has('lower_extremities')).toBe(true);
    expect(faded.size).toBe(model.drawnIds.length - model.resolve('heart').length);
  });
  it("keeps a lobe but fades its parent lung's other mesh", () => {
    const faded = focusFadedIds(model, ['lung_right.lower_lobe']);
    expect(faded.has('lung_right.lower_lobe')).toBe(false);
    expect(faded.has('lung_right')).toBe(true);
    expect([...focusFadedIds(model, ['lung_right'])].some((id) => id.startsWith('lung_right'))).toBe(false);
  });
  it('fades nothing when the focus resolves to no drawn structure', () => {
    expect(focusFadedIds({ drawnIds: ['a', 'b'], resolve: () => [] }, ['x']).size).toBe(0);
  });
});

describe('isLungId', () => {
  it('matches both lungs and their lobes, not the pleura', () => {
    expect(['lung_left', 'lung_right', 'lung_left.lower_lobe', 'lung_right.lower_lobe'].every(isLungId)).toBe(true);
    expect(['pleural_space_left', 'heart', 'lungs'].some(isLungId)).toBe(false);
  });
});

const organState = (anatomyId: string, patch: Partial<OrganState> = {}): OrganState => ({ anatomyId, severity: 'unknown', trajectory: 'unknown', assessment: 'not_assessed', findingIds: [], unresolvedQuestionIds: [], ...patch });

describe('gapAnchors', () => {
  const organs = {
    kidneys: organState('kidneys', { unresolvedQuestionIds: ['q-renal', 'q-renal'] }),
    abdomen: organState('abdomen', { unresolvedQuestionIds: ['q-renal'] }),
    heart: organState('heart', { assessment: 'partially_assessed', unresolvedQuestionIds: ['q1', 'q2'] }),
    'heart.mitral_valve': organState('heart.mitral_valve', { assessment: 'partially_assessed', findingIds: ['f'], unresolvedQuestionIds: ['q2'] }),
    lung_left: organState('lung_left', { unresolvedQuestionIds: [] }),
  };
  it('anchors every structure with open questions, unassessed ones included, with distinct question ids', () => {
    const anchors = gapAnchors(model, organs);
    expect(anchors.map((a) => a.anatomyId).sort()).toEqual(['abdomen', 'heart', 'heart.mitral_valve', 'kidneys']);
    expect(anchors.find((a) => a.anatomyId === 'kidneys')!.questionIds).toEqual(['q-renal']);
  });
  it('anchors a group without a mesh at the top centre of its drawn contents', () => {
    const heart = gapAnchors(model, organs).find((a) => a.anatomyId === 'heart')!;
    const box = model.box(['heart'])!;
    expect(heart.point.y).toBeCloseTo(box.max.y, 6);
    expect(heart.point.x).toBeCloseTo((box.min.x + box.max.x) / 2, 6);
    // abdomen resolves to the liver, bowel and kidneys: anchored at the top centre of all of them.
    const abdomen = gapAnchors(model, organs).find((a) => a.anatomyId === 'abdomen')!.point;
    const abdomenBox = model.box(['abdomen'])!;
    expect(abdomen.y).toBeCloseTo(abdomenBox.max.y, 6);
    expect(abdomen.x).toBeCloseTo((abdomenBox.min.x + abdomenBox.max.x) / 2, 6);
  });
  it('keeps only the focused structures and their children under a focus', () => {
    expect(gapAnchors(model, organs, ['heart']).map((a) => a.anatomyId).sort()).toEqual(['heart', 'heart.mitral_valve']);
    expect(gapAnchors(model, organs, ['heart.mitral_valve']).map((a) => a.anatomyId)).toEqual(['heart.mitral_valve']);
    expect(gapAnchors(model, organs, ['abdomen']).map((a) => a.anatomyId).sort()).toEqual(['abdomen', 'kidneys']);
  });
});

describe('tagAnchors', () => {
  it('anchors the listed structures with a tag, not the whole-region groups, and follows the focus', () => {
    const organs = { thorax: organState('thorax'), lung_left: organState('lung_left'), lower_extremities: organState('lower_extremities') };
    const tag = (o: OrganState | undefined) => (o ? 'tag' : null);
    expect(tagAnchors(model, organs, tag).map((a) => a.anatomyId).sort()).toEqual(['lower_extremities', 'lung_left']);
    expect(tagAnchors(model, organs, tag, ['thorax']).map((a) => a.anatomyId)).toEqual(['lung_left']);
  });
});

describe('placeOnCanvas', () => {
  const margin = { left: 10, right: 10, top: 20, bottom: 5 };
  it('maps an on-screen point to CSS pixels', () => {
    expect(placeOnCanvas({ x: 0, y: 0, z: 0.5 }, 800, 600, margin)).toEqual({ x: 400, y: 300, offscreen: false, arrow: '' });
  });
  it('clamps an on-screen point inside the margins', () => {
    expect(placeOnCanvas({ x: -1, y: 1, z: 0.5 }, 800, 600, margin)).toMatchObject({ x: 10, y: 20, offscreen: false });
  });
  it('pins an off-screen point to the edge in its direction, with an arrow', () => {
    expect(placeOnCanvas({ x: 0, y: -3, z: 0.5 }, 800, 600, margin)).toEqual({ x: 400, y: 595, offscreen: true, arrow: '↓' });
    expect(placeOnCanvas({ x: 4, y: 0, z: 0.5 }, 800, 600, margin)).toMatchObject({ x: 790, offscreen: true, arrow: '→' });
    expect(placeOnCanvas({ x: -2, y: 2, z: 0.5 }, 800, 600, margin)).toMatchObject({ x: 10, y: 20, arrow: '↖' });
  });
  it('flips a point behind the camera', () => {
    expect(placeOnCanvas({ x: 0.2, y: 0.5, z: 1.2 }, 800, 600, margin)).toMatchObject({ y: 595, offscreen: true, arrow: '↓' });
  });
});

describe('clusterBadges', () => {
  const badge = (anatomyId: string, x: number, y: number, questionIds: string[]): BadgeInput => ({ anatomyId, questionIds, x, y, offscreen: false, arrow: '' });
  it('merges badges within the threshold and counts shared questions once (kidneys + abdomen: "? 1")', () => {
    const [c] = clusterBadges([badge('abdomen', 100, 100, ['q-renal']), badge('kidneys', 100, 100, ['q-renal'])], 34);
    expect(c).toMatchObject({ anatomyId: 'abdomen', memberIds: ['abdomen', 'kidneys'], questionIds: ['q-renal'] });
  });
  it('keeps badges apart beyond the threshold', () => {
    expect(clusterBadges([badge('lung_left', 100, 100, ['a']), badge('lung_right', 140, 100, ['b'])], 34)).toHaveLength(2);
    expect(clusterBadges([badge('lung_left', 100, 100, ['a']), badge('lung_right', 130, 100, ['b'])], 34)).toHaveLength(1);
  });
  it('selects the nearest common ancestor for a cluster, the structure itself alone', () => {
    const merged = clusterBadges([badge('heart.mitral_valve', 50, 50, ['a']), badge('heart.aortic_valve', 60, 55, ['b', 'a'])], 34);
    expect(merged).toHaveLength(1);
    expect(merged[0]).toMatchObject({ anatomyId: 'heart', questionIds: ['a', 'b'], x: 55, y: 52.5 });
    expect(clusterBadges([badge('kidneys', 0, 0, ['a'])], 34)[0].anatomyId).toBe('kidneys');
  });
  it('is off screen only when every member is', () => {
    const off = (id: string, x: number): BadgeInput => ({ ...badge(id, x, 595, ['a']), offscreen: true, arrow: '↓' });
    expect(clusterBadges([off('lower_extremities', 400), off('kidneys', 410)], 34)[0]).toMatchObject({ offscreen: true, arrow: '↓' });
    expect(clusterBadges([off('lower_extremities', 400), badge('kidneys', 410, 590, ['b'])], 34)[0]).toMatchObject({ offscreen: false, arrow: '' });
  });
});

describe('commonAncestor', () => {
  it('finds the nearest shared registry ancestor', () => {
    expect(commonAncestor(['kidneys', 'abdomen'])).toBe('abdomen');
    expect(commonAncestor(['heart.left_ventricle', 'lung_left'])).toBe('thorax');
    expect(commonAncestor(['lung_left.lower_lobe', 'kidneys'])).toBe('body');
    expect(commonAncestor(['lung_right'])).toBe('lung_right');
  });
});
