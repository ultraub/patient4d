# Patient4D avatar model: source and licence

File: `hra-male-avatar.glb` (generic reference anatomy, male). Built 2026-11-30 (build output `avatar-final.glb`). Brain added 2026-12-01 (see change 8). Eyes added 2026-12-01 (see change 9). Esophagus added 2026-12-01 (see change 10; generic geometry). Liver, trachea and bowel added 2026-12-01 (see change 11). Arms added 2026-12-01 (see change 12; cut from the skin).

**Location is provisional:** where this asset lives in the repository (`apps/web/src/avatar/assets/`) is pending workstream 5 sign-off.

This model is **generic reference anatomy**. It is not derived from any patient's imaging and is not registered to any patient.

## Source

- **Dataset:** HRA (Human Reference Atlas) 3D Reference Object Library, *3D Reference Organ Set for Male* ("united male"), **v1.9**
- **DOI:** https://doi.org/10.48539/HBM884.QCWH.828
- **Downloaded from:** https://cdn.humanatlas.io/digital-objects/ref-organ/united-male/v1.9/assets/3d-vh-m-united.glb (downloaded 2026-11-30)
- **Metadata:** https://cdn.humanatlas.io/digital-objects/ref-organ/united-male/v1.9/metadata.json
- **Publisher:** HuBMAP. **Funder:** National Institutes of Health.
- **Library:** https://humanatlas.io/3d-reference-library (source repository: https://github.com/hubmapconsortium/ccf-3d-reference-object-library)

Every mesh in this file comes from the united v1.9 set. The heart, lung and kidney meshes in that set have the same geometry and placement as the standalone organ objects:
- Heart, male v1.3: https://doi.org/10.48539/HBM564.WKNG.249
- Lung, male v1.4: https://doi.org/10.48539/HBM532.KLZD.394
- Kidney, male, left v1.3: https://doi.org/10.48539/HBM759.JKKF.434
- Kidney, male, right v1.3: https://doi.org/10.48539/HBM364.QTSC.334

## Licence

Creative Commons Attribution 4.0 International (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

## Required attribution

Show this wherever the model is displayed or distributed:

> Anatomy model adapted from the HRA 3D Reference Object Library: Browne, Kristen, and Heidi Schlehlein. 2024. *3D Reference Organ Set for Male, v1.9*. https://doi.org/10.48539/HBM884.QCWH.828. Browne, Kristen, Heidi Schlehlein, Bruce W. Herr II, Ellen Quardokus, Andreas Bueckle, and Katy Börner. 2024. *HuBMAP CCF 3D Reference Object Library*. https://humanatlas.io/3d-reference-library. Licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Modified for Patient4D: see the list of changes below.

Short form for an on-screen caption:

> Anatomy: HRA 3D Reference Object Library (male v1.9), CC BY 4.0, modified.

The licensors do not endorse Patient4D or this use.

## Source nodes used

`VH_M_skin`, `VH_M_left_cardiac_atrium`, `VH_M_right_cardiac_atrium`, `VH_M_heart_left_ventricle`, `VH_M_heart_right_ventricle`, `VH_M_mitral_valve`, `VH_M_aortic_valve`, `VH_M_interventricular_septum`, `VH_M_tricuspid_valve`, `VH_M_pulmonary_valve`, `VH_M_papillary_muscle_of_heart` (5 meshes), `VH_M_lungs_L_upper_lobe`, `VH_M_lungs_L_lower_lobe`, `VH_M_hilum_L`, `VH_M_lungs_R_upper_lobe`, `VH_M_lungs_R_middle_lobe`, `VH_M_lungs_R_lower_lobe`, `VH_M_hilum_R`, `VH_M_kidney_capsule_L`, `VH_M_kidney_capsule_R`, `Allen_brain` (all 283 parcel meshes of both hemispheres, merged into one surface; see change 8), `VH_M_sclera_L`, `VH_M_cornea_L`, `VH_M_iris_L`, `VH_M_sclera_R`, `VH_M_cornea_R`, `VH_M_iris_R` (see change 9), `VH_M_liver_capsule`, `VH_M_trachea`, `VH_M_duodenum_superior`, `VH_M_duodenum_descending`, `VH_M_duodenum_horizonal`, `VH_M_duodenum_ascending`, `VH_M_duodenal_ampulla`, `VH_M_jejunum`, `VH_M_ileum`, `VH_M_ileum_terminal`, `VH_M_caecum`, `VH_M_vermiform_appendix`, `VH_M_ascending_colon`, `VH_M_hepatic_flexure_of_colon`, `VH_M_transverse_colon`, `VH_M_splenic_flexure_of_colon`, `VH_M_descending_colon`, `VH_M_sigmoid_colon`, `VH_M_rectum` (see change 11).

Each node's `extras.sourceNode` records the source node it came from.

## Changes made (derivations)

1. **Selection and restructuring**
   - Only the nodes listed above are kept.
   - Nodes are renamed to Patient4D anatomy ids and placed in the Patient4D registry hierarchy: body > thorax > heart / lungs / pleura / esophagus; body > head > brain; body > abdomen > kidneys; body > lower_extremities.
   - The meshes of each lung lobe (its bronchopulmonary segments plus the lobar hilum piece) are merged into one mesh per lobe.
   - Supporting structures are named with a `context:` prefix and have `extras.anatomyId = null`.
   - Source materials are replaced with three plain materials: anatomy, derived, context.
   - Coordinates are unchanged (HRA frame: metres, +Y up, +X patient left, +Z anterior). Nothing is recentred.
2. **Legs** (`lower_extremities:L`, `lower_extremities:R`; `extras.derived = true`)
   - Cut from `VH_M_skin` by exact plane clipping below the horizontal crotch-level plane **y = -0.100 m**, just above the lowest midline skin point (-0.116 m).
   - Why this plane: a cut at the hip joint (top of the femoral heads, y = 0.05455 m, used in an earlier build) put the groin, genitals and buttocks into `lower_extremities`. At crotch level each leg is one connected component.
   - How the height was chosen: candidate planes from -0.116 to -0.080 m were tested. Every plane from -0.114 to -0.096 m gives exactly two leg components. From -0.094 m upward the scrotum joins the left leg. -0.100 m was chosen inside that range.
   - The small scrotal tip below the plane stays with `context:skin`.
   - Then split at the midsagittal plane **x = 0** (x > 0 is the left leg). No triangles cross the midline at this level, so the split changes nothing.
   - The cut edges are left open.
3. **Skin** (`context:skin`, derived): `VH_M_skin` above the crotch-level plane (trunk, pelvis, buttocks, genitals, shoulders, neck, head), plus the scrotal tip below it. The arms were part of the skin until change 12.
4. **Pleural spaces** (`pleural_space_left`, `pleural_space_right`; `extras.derived = true`)
   - **Generic geometry. These are not pleura from the source.**
   - One closed surface per side, lying **4 mm** outside the union of that side's HRA lung lobe surfaces.
   - Method: lobes voxelised at 1.5 mm, filled, dilated 4 mm by Euclidean distance transform, Gaussian-smoothed (sigma 0.8 voxel), surface extracted with marching cubes, oriented outward.
5. **Simplification**
   - Done with glTF-Transform 4.5.1 and the meshoptimizer simplifier, to per-structure triangle targets.
   - Seam borders of the skin and legs are locked so they still meet.
   - Lung lobes are not simplified.
   - Totals: 116,443 triangles in this file, down from 1,033,474 triangles in the selected source meshes (counted before the skin is cut).
6. **Normals** are regenerated as smooth, area-weighted vertex normals. 15 vertices on degenerate source triangles get a fallback normal.
7. **Compression**
   - Vertex quantisation (`KHR_mesh_quantization`) plus `EXT_meshopt_compression`.
   - Quantisation adds a dequantisation transform to each mesh node; world-space coordinates are unchanged.

8. **Brain** (`brain`, under the group node `head`; `extras.derived = true`), added 2026-12-01
   - One closed surface around the HRA v1.9 Allen brain (`Allen_brain`: 283 parcel meshes, both hemispheres, cerebrum, cerebellum and brainstem). The parcels are not kept as separate structures.
   - Method: parcels voxelised at 1 mm, morphologically closed with a 2 mm ball (joins adjacent parcels and bridges the narrowest sulci), holes filled, Gaussian-smoothed (sigma 0.8 voxel), surface extracted with marching cubes, oriented outward. One connected component, about 1.59 L enclosed.
   - Simplified with the meshoptimizer simplifier to 8,000 triangles; smooth area-weighted normals; quantised (int16 positions, int8 normals) like the other meshes.
   - Deep structures (ventricles, basal ganglia, thalamus) and fine sulcal detail are not represented.
   - Placement unchanged from the source: it lies inside the head of `VH_M_skin` (nearest point 1.6 mm under the skin surface).
   - Appended to the existing file; every other mesh is byte-identical in content to the 2026-11-30 build.

9. **Eyes** (under the group node `head`), added 2026-12-01
   - Per side, two nodes: `eyes:L` / `eyes:R` = sclera + cornea (the globe), with `extras.anatomyId = "eyes"` (selectable, coloured by patient state; not assessed in every current fixture, so drawn as a grey wireframe); and `context:iris_L` / `context:iris_R` = iris, `extras.anatomyId = null` (orientation only, never selectable or coloured by state).
   - **Moved from the source position.** In the united v1.9 set the eye globes sit about 2.4 cm above the eye sockets of `VH_M_skin` (level with the brow). Each eye (globe and iris together) is translated as a rigid body so its centre is level with the deepest point of the skin's eye socket, sampled along that eye's own column, and so the cornea lies 2 mm behind the skin there: left (0, -24.8, +5.0) mm, right (0, -22.4, +4.4) mm. Shape and size are unchanged. Each node records its offset in `extras.placement`.
   - Coincident vertices welded on a 0.01 mm grid, then simplified with the meshoptimizer simplifier: globe 21,980 to 1,500 triangles, iris 32,829 to about 390 triangles per side. Smooth area-weighted normals; quantised (int16 positions, int8 normals) like the brain.
   - Other eye structures in the source (retina, lens, eyelid conjunctiva, extraocular muscles, nerves, vessels) are not included.
   - Every other mesh is unchanged in content (checked vertex by vertex against the file before this change).

10. **Esophagus** (`esophagus`, under the group node `thorax`; `extras.derived = true`), added 2026-12-01
   - **Generic geometry. Not an esophagus from the source:** the united v1.9 set has no esophagus (and no stomach). No source mesh is used; `extras.sourceNode = null`.
   - A smooth closed tube with an elliptical cross-section of 17 mm (transverse) by 13 mm (antero-posterior), 264 mm long, about 46 mL enclosed, with rounded ends.
   - Centreline: a natural cubic spline through 16 points placed by hand from HRA v1.9 landmarks. It starts behind the lower border of the cricoid cartilage, runs behind the trachea and right of the aortic arch, passes behind the left main bronchus and the left atrium, then crosses in front of the descending aorta, curving left and forward to end on the esophageal impression of the liver (the gastroesophageal junction). The vertebral bodies, which the set does not contain, were approximated as lying within 30 mm in front of the spinal cord.
   - Checked against the landmark meshes (trachea, cricoid and thyroid cartilages, main bronchi, aorta, pulmonary trunk, left atrium, lungs, liver capsule, spinal cord): no intersection. Smallest gaps: lungs 0.3 mm, left atrium 0.9 mm, aorta 1.0 mm.
   - 3,760 triangles; smooth area-weighted normals; quantised (int16 positions, int8 normals) like the brain.
   - The pharynx above the cricoid and the stomach below the junction are not shown. Wall layers, sphincters and lumen are not represented.
   - Appended to the existing file; every other mesh is unchanged in content (checked vertex by vertex against the file before this change).

11. **Liver, trachea and bowel**, added 2026-12-01
   - `liver` (under the group node `abdomen`): `VH_M_liver_capsule`, the outer surface of the liver. Lobes, segments, ligaments, impressions and ducts are not included.
   - `trachea` (under the group node `thorax`): `VH_M_trachea`. The tracheal cartilage rings, larynx and bronchi are not included.
   - `bowel` (new group node under `abdomen`) with two meshes: `bowel.small_intestine` = duodenum (superior, descending, horizontal and ascending parts, and the duodenal ampulla), jejunum, ileum and terminal ileum merged into one mesh; `bowel.large_intestine` = caecum, vermiform appendix, ascending colon, hepatic flexure, transverse colon, splenic flexure, descending colon, sigmoid colon and rectum merged into one mesh. Bowel vessels and mesentery are not included.
   - Source anatomy, not generic geometry (`extras.derived = false`). Placement unchanged from the source: each source node's world transform is baked into the vertices (HRA frame, metres).
   - Coincident vertices welded, then simplified with the meshoptimizer simplifier: liver 27,860 to 4,000 triangles; trachea 16,558 to 2,000; small intestine 32,122 to 5,999; large intestine 30,082 to 5,937. Smooth area-weighted normals; quantised (int16 positions, int8 normals) like the brain.
   - Appended to the existing file; every other mesh is unchanged in content (checked vertex by vertex in world space against the file before this change: no vertex moved, same topology and extras).

12. **Arms** (`upper_extremities:L`, `upper_extremities:R`, under a new group node `upper_extremities`; `extras.derived = true`), added 2026-12-01
   - Cut from `context:skin` as it is in this file (the simplified `VH_M_skin`), by exact plane clipping. No new source geometry.
   - **Axilla level:** the highest horizontal plane below which each arm is still a separate piece from the trunk, found by stepping 1 mm at a time: y = 0.414 m. The axilla point on each side is the arm's innermost vertex there: left (177, 414, -52) mm, right (-177, 414, -54) mm.
   - **Cut plane per side:** through a point 3 mm below the axilla, perpendicular to the arm's long axis projected on the coronal plane (from the centroid of the arm's top 3 cm to the centroid of its lowest 3 cm). Normals: left (0.447, -0.894, 0), right (-0.448, -0.894, 0). No antero-posterior tilt, so the plane cannot rise into the anterior or posterior axillary fold, where the arm and trunk are joined. Each cut is applied only more than 10 cm from the midline, so it never reaches the other arm.
   - The arm is the piece on the far side of the plane that contains the hand's lowest vertex. Everything else, including slivers of lateral chest wall below the plane, stays with `context:skin`. The shoulder cap (deltoid region above the plane) stays with the skin.
   - Triangles crossing a plane are split exactly; the cut edges of the arm and the skin coincide and are left open. Left arm 6,382 triangles, right arm 4,069 (the simplified source skin is denser on the left); skin 29,999 to 21,388 triangles, still one connected surface.
   - Normals regenerated as smooth area-weighted vertex normals for the arms and the skin (the skin is welded across its internal cut seams first). Re-quantised (int16 positions, int8 normals); skin vertices move by at most the quantisation step (under 0.02 mm).
   - Every other mesh is unchanged in content (checked vertex by vertex in world space).

13. **Appendix** (`bowel.appendix`, under `bowel`), added 2026-12-02
   - Split out of `bowel.large_intestine` as it is in this file; no new source geometry. The appendix (`VH_M_vermiform_appendix`) is the large intestine mesh's smallest connected piece: 26 triangles, 16 vertices, about 58 × 21 × 20 mm, on the patient's right, medial to the caecum. The simplification in change 11 left it this coarse.
   - Its triangles moved to a new mesh with the same node transform, quantisation and material; `bowel.large_intestine` keeps the other 5,911 triangles and no longer lists `VH_M_vermiform_appendix` in `extras.sourceNode`.
   - Checked: every other mesh is unchanged (same quantised vertices, normals and triangles, transforms and extras), and the appendix and large intestine together are exactly the previous large intestine.

## Known source characteristics kept as-is

- The right atrium has non-manifold edges and degenerate triangles.
- The aortic valve, papillary muscles and lung hilum pieces are open surfaces.
- The left kidney capsule has a sub-millimetre pinhole defect on its anterior inferior surface.
- The atria have open vessel ostia.
