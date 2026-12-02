# Patient4D avatar model (female): source and licence

File: `hra-female-avatar.glb` (generic reference anatomy, female). Built 2026-12-01. Shown for patients whose recorded sex is female; everyone else gets `hra-male-avatar.glb` (see `MODEL_LICENCE.md`), and the on-screen caption says when the body shown does not match the recorded sex.

The file has the same nodes, names, anatomy ids and hierarchy as the male file, so the app treats the two the same way. It was built with the same methods as the male file, step by step; differences are listed below.

This model is **generic reference anatomy**. It is not derived from any patient's imaging and is not registered to any patient.

**Location is provisional:** where this asset lives in the repository (`apps/web/src/avatar/assets/`) is pending workstream 5 sign-off.

## Sources

1. **HRA 3D Reference Object Library, *3D Reference Organ Set for Female* ("united female"), v1.9** (everything except the liver and bowel)
   - DOI: https://doi.org/10.48539/HBM947.HTZR.827
   - Downloaded from: https://cdn.humanatlas.io/digital-objects/ref-organ/united-female/v1.9/assets/3d-vh-f-united.glb (downloaded 2026-12-01)
   - Metadata: https://cdn.humanatlas.io/digital-objects/ref-organ/united-female/v1.9/metadata.json
2. **HRA *3D Reference Organ Set for Male* ("united male"), v1.9** (liver and bowel only; the female set has neither)
   - DOI: https://doi.org/10.48539/HBM884.QCWH.828 (same download as `MODEL_LICENCE.md`)

Publisher: HuBMAP. Funder: National Institutes of Health. Library: https://humanatlas.io/3d-reference-library

## Licence

Both sets: Creative Commons Attribution 4.0 International (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

## Required attribution

Show this wherever the model is displayed or distributed:

> Anatomy model adapted from the HRA 3D Reference Object Library: Browne, Kristen, and Heidi Schlehlein. 2024. *3D Reference Organ Set for Female, v1.9*. https://doi.org/10.48539/HBM947.HTZR.827. Liver and bowel adapted from Browne, Kristen, and Heidi Schlehlein. 2024. *3D Reference Organ Set for Male, v1.9*. https://doi.org/10.48539/HBM884.QCWH.828. Browne, Kristen, Heidi Schlehlein, Bruce W. Herr II, Ellen Quardokus, Andreas Bueckle, and Katy Börner. 2024. *HuBMAP CCF 3D Reference Object Library*. https://humanatlas.io/3d-reference-library. Licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Modified for Patient4D: see the list of changes below.

Short form for an on-screen caption (used by the app):

> Anatomy: HRA 3D Reference Object Library (female v1.9; liver and bowel fitted from male v1.9), CC BY 4.0, modified.

The licensors do not endorse Patient4D or this use.

## Source nodes used

From the female set: `VH_F_skin`, `VH_F_left_cardiac_atrium`, `VH_F_right_cardiac_atrium`, `VH_F_left_ventricle`, `VH_F_right_ventricle`, `VH_F_mitral_valve`, `VH_F_aortic_valve`, `VH_F_interventricular_septum`, `VH_F_tricuspid_valve`, `VH_F_pulmonary_valve`, `VH_F_papillary_muscle_of_heart` (5 meshes), `VH_F_L_lung_upper_lobe`, `VH_F_L_lung_lower_lobe`, `VH_F_hilum_L`, `VH_F_R_lung_upper_lobe`, `VH_F_R_lung_middle_lobe`, `VH_F_R_lung_lower_lobe`, `VH_F_hilum_R`, `VH_F_kidney_capsule_L`, `VH_F_kidney_capsule_R`, `Allen_brain` (283 parcel meshes, merged into one surface), `VH_F_sclera_L`, `VH_F_cornea_L`, `VH_F_iris_L`, `VH_F_sclera_R`, `VH_F_cornea_R`, `VH_F_iris_R`, `VH_F_trachea`.

From the male set: `VH_M_liver_capsule`, `VH_M_duodenum_superior`, `VH_M_duodenum_descending`, `VH_M_duodenum_horizonal`, `VH_M_duodenum_ascending`, `VH_M_duodenal_ampulla`, `VH_M_jejunum`, `VH_M_ileum`, `VH_M_ileum_terminal`, `VH_M_caecum`, `VH_M_vermiform_appendix`, `VH_M_ascending_colon`, `VH_M_hepatic_flexure_of_colon`, `VH_M_transverse_colon`, `VH_M_splenic_flexure_of_colon`, `VH_M_descending_colon`, `VH_M_sigmoid_colon`, `VH_M_rectum`.

Used only as landmarks, not drawn: the female set's hepatic and portal veins, colic, mesenteric, iliac and rectal vessels, cricoid and thyroid cartilages, main bronchi, aorta, pulmonary trunk, spinal cord, vertebral column, pelvis and uterus; the matching vessels of the male set.

Each node's `extras.sourceNode` records the source nodes it came from.

## Changes made (derivations)

Steps 1 and 3 to 9 follow the male file (`MODEL_LICENCE.md`, same numbering for 1 to 9); only what differs is stated.

1. **Selection and restructuring:** as for the male file. Coordinates are the female set's own (HRA frame: metres, +Y up, +X patient left, +Z anterior), not recentred. The female body sits about 5.5 cm further back (−Z) in this frame than the male; the viewer frames the model by its bounds, so this does not matter.
2. **Legs** (`lower_extremities:L`, `lower_extremities:R`; `extras.derived = true`)
   - The female source skin is not welded (533,392 vertices for 266,696 triangles). Coincident vertices were welded on a 0.001 mm grid first: 133,350 vertices, one closed surface (no boundary edges).
   - Cut by exact plane clipping below the horizontal crotch-level plane **y = −0.070 m**. Candidate planes from −0.142 m (the lowest midline skin point) to 0.000 m were tested: every plane up to −0.064 m gives exactly two leg components; at −0.062 m the fingertips start to appear below the plane, and the thighs join at about −0.061 m. −0.070 m is 8 mm below the join and clear of the hands; nothing else of the skin lies below it.
   - Then split at x = 0 (no triangles cross it). The cut edges are left open.
3. **Skin** (`context:skin`, derived): `VH_F_skin` above the crotch-level plane (trunk, breasts, pelvis, buttocks, genitals, shoulders, neck, head).
4. **Pleural spaces:** same method and parameters as the male file (4 mm outside the lobes; 1.5 mm voxels). Generic geometry.
5. **Simplification, 6. normals, 7. compression:** same method and per-structure targets as the male file. Lung lobes are not simplified.
8. **Brain:** same method as the male file. Enclosed volume about 1.59 L; it lies inside the head, nearest point 0.8 mm under the simplified skin.
9. **Eyes:** same method as the male file. **Moved from the source position:** in the female set the eye globes sit about 1.3 cm above the eye sockets of `VH_F_skin`. Each eye (globe and iris together) is translated as a rigid body so its centre is level with the deepest point of the skin's eye socket and the cornea lies 2 mm behind the skin there: left (0, −13.0, +0.3) mm, right (0, −13.5, +0.1) mm. Shape and size unchanged; each node records its offset in `extras.placement`.
10. **Esophagus** (`esophagus`; `extras.derived = true`)
    - **Generic geometry; the female set has no esophagus.** Same tube as the male file (17 × 13 mm elliptical cross-section, rounded ends), but the path was solved, not placed by hand: on a 1 mm voxel map of the female landmarks (each filled slice by slice), a dynamic programme over levels every 2 mm chose the centre with the most room, penalising sharp turns. It starts from the male control points mapped into this body by a landmark similarity fit, and ends at the esophageal impression of the fitted liver (item 11).
    - In the female set the left atrium lies almost against the vertebral bodies (y ≈ 0.445 to 0.490 m), and the main bronchi lie about 3 mm in front of them (y ≈ 0.515 to 0.525 m). Where the gap is narrower than the tube, the cross-section is flattened, to no less than 10 × 6 mm.
    - It still touches the trachea, aorta, main bronchi, left atrium and vertebral column at its rim (up to about 1.6 mm, in the outer quarter of the tube's radius). Length 264 mm, 2,600 triangles. The stomach is not shown; the tube ends 6 mm from the fitted esophageal impression.
11. **Liver, trachea and bowel**
    - `trachea`: `VH_F_trachea`, source anatomy (the mesh without its cartilage rings), 2,268 to 2,000 triangles.
    - `liver`, `bowel.small_intestine`, `bowel.large_intestine` (and `bowel.appendix`, split from it: item 13): **generic geometry fitted to this body; the female set has no liver or bowel.** They are the male set's meshes (same parts as the male file), each **uniformly scaled and translated, not rotated**, with `extras.derived = true`, a derivation note and `extras.sourceSet = "HRA united male v1.9"`:
      - liver: scale 0.820, translation (−24.7, +34.5, −75.3) mm.
      - bowel (both meshes): scale 0.820, translation (+18.3, +6.0, −80.8) mm.
    - **How the fit was chosen.** Both sets have the organs' blood vessels. A similarity fit of the male to the female vessel centroids (6 hepatic and portal veins; 20 colic, mesenteric, iliac and rectal vessels) gave the starting rotation and position; scale started from the body-height ratio (0.909) and was allowed to vary ±10%. Translation and scale were then refined to keep the organ inside the skin and clear of the female lungs, heart, kidneys, vertebral column, pelvis and uterus, while bringing the female set's own vessels close to the organ. The fitted rotation (47° for the liver, 13° for the bowel) was dropped because the fits without rotation scored better on both counts.
    - **Result:** liver: no overlap with those structures; the female hepatic and portal veins lie a median 7.7 mm from the liver surface (90th percentile 40 mm). Bowel: under 0.2% of its surface points fall inside the kidneys and 0.03% inside the pelvis; the female colic and rectal vessels lie a median 2.9 mm from it (90th percentile 10 mm). Both lie wholly inside the body surface.
    - Simplified like the male file: liver 27,860 to 4,000 triangles; small intestine 32,122 to 6,000; large intestine 30,082 to 5,938.
12. **Arms:** same method as the male file. Axilla level y = 0.383 m (left axilla (160, 383, −100) mm, right (−172, 383, −102) mm); cut-plane normals left (0.438, −0.899, 0), right (−0.430, −0.903, 0). Left arm 5,163 triangles, right arm 4,379; skin 30,000 to 22,600 triangles.

13. **Appendix** (`bowel.appendix`): split out of the fitted `bowel.large_intestine` the same way as in the male file (change 13 there): 26 triangles, about 47 × 17 × 16 mm at this scale; the large intestine keeps 5,912. Like the rest of the bowel it is generic geometry fitted from the male set (`extras.derived = true`, same derivation note and `extras.sourceSet`).

Totals: 168,235 triangles, 1.1 MB.

## Known source characteristics kept as-is

- The female trachea mesh is coarse in the source (2,268 triangles).
- The left atrium lies almost against the vertebral bodies; see item 10.
- Lung volumes (voxel fill of the lobes): left 1.26 L, right 1.60 L.
