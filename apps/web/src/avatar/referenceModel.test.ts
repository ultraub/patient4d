// @vitest-environment node
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';
import type * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { anatomy } from '@patient4d/contracts';
import { buildAnatomyModel, type AnatomyModel } from './anatomyModel';
import { referenceBodyFor, referenceCaption } from './referenceModel';

async function load(file: string): Promise<AnatomyModel> {
  const bytes = readFileSync(fileURLToPath(new URL(`./assets/${file}`, import.meta.url)));
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const gltf = await new Promise<{ scene: THREE.Group }>((resolve, reject) =>
    loader.parse(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '', resolve, reject));
  return buildAnatomyModel(gltf.scene);
}

let male: AnatomyModel;
let female: AnatomyModel;
beforeAll(async () => {
  [male, female] = await Promise.all([load('hra-male-avatar.glb'), load('hra-female-avatar.glb')]);
});

describe('reference body selection', () => {
  it('draws the female body only for female patients', () => {
    expect(referenceBodyFor('female')).toBe('female');
    for (const sex of ['male', 'other', 'unknown', undefined] as const) expect(referenceBodyFor(sex)).toBe('male');
  });

  it('labels the body, and says when it does not match the recorded sex', () => {
    expect(referenceCaption('female')).toMatch(/^Generic female reference anatomy, not this patient's\./);
    expect(referenceCaption('female')).toContain('female v1.9; liver and bowel fitted from male v1.9');
    expect(referenceCaption('male')).not.toContain('recorded as');
    expect(referenceCaption('unknown')).toContain("Patient's sex is recorded as unknown; the male reference body is shown.");
    expect(referenceCaption('other')).toContain('recorded as other');
  });
});

describe('female anatomy model (hra-female-avatar.glb)', () => {
  it('draws exactly the structures the male model draws, with the same context parts', () => {
    expect([...female.drawnIds].sort()).toEqual([...male.drawnIds].sort());
    expect(female.contextParts.length).toBe(male.contextParts.length);
    for (const id of anatomy.ids()) expect(female.partsFor([id]).length, id).toBeGreaterThan(0);
  });

  it('comes from the female set, except the liver and bowel, which are marked as fitted from the male set', () => {
    for (const part of female.anatomyParts) {
      const fromMale = part.sourceNode.some((n) => n.startsWith('VH_M_'));
      expect(fromMale, `${part.anatomyId} ${part.sourceNode.join(',')}`).toBe(['liver', 'bowel.small_intestine', 'bowel.large_intestine', 'bowel.appendix'].includes(part.anatomyId!));
    }
    for (const id of ['liver', 'bowel.small_intestine', 'bowel.large_intestine', 'bowel.appendix']) {
      const [note] = female.derivedNotes([id]);
      expect(note.derivation).toMatch(/^Generic geometry fitted to this body.*HRA united male v1\.9/);
    }
  });

  it('keeps the HRA orientation (patient left on +X) and puts the esophagus behind the left atrium', () => {
    expect(female.centroid(['lung_left'])!.x).toBeGreaterThan(0);
    expect(female.centroid(['lung_right'])!.x).toBeLessThan(0);
    // In the female set the left atrium lies almost against the vertebral bodies, across its whole width, so the
    // flattened esophagus passes behind the atrium's centre rather than behind its rearmost point.
    const la = female.box(['heart.left_atrium'])!;
    expect(female.box(['esophagus'])!.min.z).toBeLessThan((la.min.z + la.max.z) / 2);
    expect(female.box(['liver'])!.max.y).toBeLessThan(female.box(['heart'])!.max.y); // below the top of the heart
  });

  it('puts each eye in the skin eye socket, level with it and just behind the skin', () => {
    for (const side of ['L', 'R']) {
      const box = female.anatomyParts.find((p) => p.anatomyId === 'eyes' && p.sourceNode.includes(`VH_F_sclera_${side}`))!.box;
      expect((box.min.y + box.max.y) / 2).toBeCloseTo(0.752, 2); // the sockets of VH_F_skin are at 0.752 m
      expect(box.max.z).toBeLessThan(0.0345); // the skin in front of the cornea is at about 0.034 m
    }
  });
});
