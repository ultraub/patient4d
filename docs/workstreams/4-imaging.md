# Workstream 4: imaging intelligence

## Mission

Make imaging the source of new clinical information: structured findings
from each study, at least one mesh genuinely derived from CT, and every
finding linked back to the study, series and image it came from.

## Scope

- Sourcing authorized demonstration imaging.
- Semantic pipeline: reports and measurements to structured `ImagingEvidence`.
- Geometric pipeline: CT to segmentation to mesh, with a truthful manifest.
- The imaging panel and the image viewer.

## You own

- `services/api/p4d/imaging/`
- `fixtures/imaging/*.evidence.json` (hand-authored until the pipeline writes them)
- `apps/web/src/imaging/`
- Mesh files and their manifests (small GLB only; see Data rules)

## Inputs

- Semantic: report text and metadata (`DiagnosticReport`, `ImagingStudy`
  from `EHRAdapter`, or local files).
- Geometric: a licensed CT volume kept outside the repository.

## Outputs (the contract)

`ImagingEngine.evidence_for(patient_id, study_id)` returns an
`ImagingEvidenceBundle`:

- `evidence[]`: `ImagingEvidence` with `concept`, `anatomyIds`, `assertion`,
  optional `severity`, `trajectory`, `measurement`, `sourceType`
  (`radiology_report`, `structured_measurement`, `segmentation`,
  `image_analysis`), `reviewStatus`, and a `sourceReference` (report id and
  quoted span, or DICOM study / series / SOP instance UIDs and frame).
- `meshAssets[]`: `MeshAssetManifest` with asset id, anatomy id, source
  study, `coordinateSystem`, `units`, `scale`, optional `transform`,
  `registeredToAvatar`, `provenance` (method, tool, model version, licence),
  `reviewStatus`, `placeholder`.

The clinical state engine consumes only this bundle. You never import its
code and it never imports yours.

## How to work without anyone else

```bash
npm run test:api          # tests/test_contracts.py validates every bundle and manifest
open http://localhost:5180/harness/imaging     # panel for any fixture, incl. failure cases
open http://localhost:5180/harness/avatar      # "Imaging-derived" shows your meshes
```

Validate a bundle by hand:

```python
from p4d import contracts; import json
contracts.validate("ImagingEvidenceBundle", json.load(open("fixtures/imaging/img-ct-1.evidence.json")))
```

## Starting points in the scaffold

- `fixture_engine.py`: reads `fixtures/imaging/<study>.evidence.json` and
  serves mesh files from `fixtures/assets/meshes/`. The recommended real
  design keeps this shape: run the pipelines offline, write the same JSON
  and GLB files, and let the engine serve them.
- Three bundles (radiograph, echo, CT) written by a non-radiologist from
  synthetic report text. **Review all of them.**
- Three placeholder GLB ellipsoids from `tools/make_placeholder_glb.py`,
  with `placeholder: true` manifests. They exist only to exercise the
  loading path.
- `ImageViewer.tsx`: one small interface with three modes (`static`,
  `wintehr_dicom`, `none`).

## Tasks

1. Choose imaging with a licence that permits this use: a chest CT suitable
   for lung, lobe and effusion segmentation, plus radiograph and echo stills
   if available. Record dataset and licence. Tell the team by the 30%
   checkpoint.
2. Radiology review of the three report texts and bundles with workstream 2:
   findings, laterality, severity wording, what each study cannot assess. (H1)
3. Report extraction: text to `ImagingEvidence` with quoted spans. Rule-based
   or model-assisted; `reviewStatus` must say whether a radiologist checked it.
4. One genuine CT segmentation workflow, run offline: lungs or lobes and
   pleural effusion. Check the licence of any model weights you use.
5. Mask to mesh: surface extraction, decimation to a browser-friendly size,
   GLB export, manifest with real provenance, `placeholder: false`,
   `coordinateSystem` and `units` stated. Leave `registeredToAvatar: false`.
6. Link evidence to source images: DICOM UIDs in `sourceReference.dicom`.
7. Image viewer: real stills or slices for each study; optionally frames
   from WintEHR's `/api/dicom` proxy if the study is loaded into its archive.
8. Failure behaviour: an invalid or missing bundle must raise
   `P4DError("imaging_failed" | "study_not_found")`; never return partial data silently.
9. Stretch: quantitative volumetry as `structured_measurement` evidence.

## Acceptance criteria

- All bundles validate; every anatomy id is in the registry; every mesh
  manifest points at a file that exists.
- At least one mesh is derived from a real CT, with its dataset, tool and
  licence in the manifest and `placeholder: false`.
- Each structured finding opens its report sentence or image from the UI.
- Introducing the same study twice changes nothing.
- A corrupted bundle marks the study failed without breaking the patient state.
- A radiologist on the team has reviewed findings and meshes
  (`reviewStatus: "reviewed"`).

## Explicitly deferred

Live segmentation during the demo; multimodal registration; registering
meshes into the avatar; a full diagnostic DICOM viewer; cardiac MRI (stretch).

## Handoff (H2)

Reviewed bundles and the first real mesh merged; storage location of the
source data documented (outside git); a note on processing time.

## Data rules

No DICOM, NIfTI or raw volumes in git. Commit bundles, manifests and small
GLB files only. Imaging must be de-identified and licensed for this use.

## What WintEHR does and does not give you

- A dcm4chee archive and a read-only `/api/dicom` proxy (study search,
  instance metadata, PNG frames with window and level).
- A STOW loader script (`backend/scripts/active/stow_dicom_to_dcm4chee.py`)
  if you want your CT visible in WintEHR's Imaging tab.
- Its generated DICOM is random-noise phantoms. They carry valid geometry
  tags (frame of reference, spacing, positions) but no anatomy: useless for
  segmentation, usable for testing that a derived object lines up.
- No segmentation, mesh or 3D code, and nowhere to store derived assets.
- `ImagingStudy.identifier` holds `urn:oid:<uid>`; DICOM uses the bare UID.
