# Patient4D avatar model: source and licence

File: `hra-male-avatar.glb` (generic reference anatomy, male). Built 2026-11-30 (build output `avatar-final.glb`).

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

`VH_M_skin`, `VH_M_left_cardiac_atrium`, `VH_M_right_cardiac_atrium`, `VH_M_heart_left_ventricle`, `VH_M_heart_right_ventricle`, `VH_M_mitral_valve`, `VH_M_aortic_valve`, `VH_M_interventricular_septum`, `VH_M_tricuspid_valve`, `VH_M_pulmonary_valve`, `VH_M_papillary_muscle_of_heart` (5 meshes), `VH_M_lungs_L_upper_lobe`, `VH_M_lungs_L_lower_lobe`, `VH_M_hilum_L`, `VH_M_lungs_R_upper_lobe`, `VH_M_lungs_R_middle_lobe`, `VH_M_lungs_R_lower_lobe`, `VH_M_hilum_R`, `VH_M_kidney_capsule_L`, `VH_M_kidney_capsule_R`.

Each node's `extras.sourceNode` records the source node it came from.

## Changes made (derivations)

1. **Selection and restructuring**
   - Only the nodes listed above are kept.
   - Nodes are renamed to Patient4D anatomy ids and placed in the Patient4D registry hierarchy: body > thorax > heart / lungs / pleura; body > abdomen > kidneys; body > lower_extremities.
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
3. **Skin** (`context:skin`, derived): `VH_M_skin` above the crotch-level plane (trunk, pelvis, buttocks, genitals, arms, head), plus the scrotal tip below it.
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

## Known source characteristics kept as-is

- The right atrium has non-manifold edges and degenerate triangles.
- The aortic valve, papillary muscles and lung hilum pieces are open surfaces.
- The left kidney capsule has a sub-millimetre pinhole defect on its anterior inferior surface.
- The atria have open vessel ostia.
