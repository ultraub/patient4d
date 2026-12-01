# Workstream 3: interactive anatomical visualization

## Mission

Turn the schematic avatar into a convincing, licensed anatomical 3D view
that shows severity, trajectory and uncertainty, supports selection and
drill-down, shows imaging-derived meshes honestly, and obeys validated view
commands.

## Scope

- Anatomical model sourcing and licensing.
- The `<PatientAvatar>` component and everything under it.
- Overlays, selection, camera, organ drill-down, mesh loading.

## You own

- `apps/web/src/avatar/`
- `apps/web/src/harness/AvatarHarness.tsx`
- Model files you add (small, decimated GLB under `apps/web/public` or a
  location agreed with workstream 5; record the licence next to them)

## The component contract (do not change without a contract discussion)

```tsx
<PatientAvatar
  patientState={PatientState}
  selectedAnatomy={string | null}
  visualLayer={'severity' | 'trajectory' | 'uncertainty'}
  highlightedAnatomy={string[]}
  visualCommand={VisualCommand | null}     // latest validated command
  onAnatomySelect={(id | null) => void}
  onEvidenceSelect={(evidenceIds) => void}
  onLayerChange={(layer) => void}
  resolveAssetUrl={(relative) => string}
/>
```

The avatar is a pure view. Lint forbids it from importing the data layer,
the store or other modules. It never calls the API or the agent.

## Inputs

- `PatientState.organs[anatomyId]`: `severity`, `trajectory`, `assessment`,
  `findingIds`, `unresolvedQuestionIds`, optional `geometry`.
- Anatomy ids from `packages/contracts/anatomy/registry.json`.
- Already-validated `VisualCommand`s.

## Outputs

- Rendering, and the two callbacks.

## How to work without anyone else

```bash
npm run dev:mock
open http://localhost:5180/harness/avatar
```

The harness lets you switch between all stage fixtures and the error
scenarios, switch layers, send every valid example command, send invalid
ones (they must be rejected before reaching you), and load the test meshes.
No backend, no FHIR, no LLM.

## Starting points in the scaffold

- `schematicLayout.ts`: one primitive per anatomy id. Replace with your
  model; keep the anatomy-id addressing.
- `AvatarScene.tsx`: React Three Fiber scene, selection, highlight outline,
  camera focus animation.
- `colors.ts`: the encoding for each layer. `organStyle` guarantees an
  unassessed organ is a grey wireframe in every layer; there is a test.
- `ReconstructionView.tsx`: loads GLB meshes named by `organ.geometry` and
  shows them in isolation, with a notice when they are placeholders.

Stack: three.js with React Three Fiber 8 and drei 9 (React 18, matching
WintEHR). Give MUI `Box` an explicit `component` prop in files near R3F.

## Tasks

1. Choose a licensed anatomical model (thorax first: heart with chambers and
   valves, lungs with lower lobes, pleural spaces; then kidneys, legs). Record
   source and licence. Decimate for the browser.
2. Map model parts to anatomy ids; ids without a part fall back to their parent.
3. Overlays: severity, trajectory and uncertainty as distinct encodings.
   Uncertainty must not look like severity (pattern or wireframe, not just hue).
4. Information-gap indicators on structures with open questions.
5. Organ drill-down: focus isolates the structure and shows its findings
   with links to evidence (`onEvidenceSelect`).
6. Commands: `highlight_anatomy`, `focus_anatomy`, `show_relationships`,
   `reset_view`; smooth camera moves.
7. Imaging-derived meshes: load from manifests, apply `scale` and `transform`,
   show provenance. Keep them out of the avatar unless `registeredToAvatar`.
8. Graceful fallback without WebGL (the structure list already works).
9. Performance: steady frame rate on a laptop with integrated graphics.

## Acceptance criteria

- Every drawn structure is selectable and reports its anatomy id.
- All three layers render for all five stage fixtures.
- A structure with no findings never looks normal.
- Each valid example command produces the visible change; nothing happens
  for invalid ones.
- Placeholder or generic geometry is labelled as such on screen.
- A missing or failing mesh shows a message, not a blank canvas.
- `npm run check` passes (including the import boundary lint).

## Explicitly deferred

Animated cardiac or respiratory motion; registration of imaging meshes into
the avatar; whole-body patient-specific geometry; VR or AR.

## Handoff (H5)

The new avatar behind the same props, harness updated, model licence
recorded, a note on bundle size and load time.

## Notes

- Automated browsers pause animation frames in background tabs, so a hidden
  tab shows an empty canvas. That is not a rendering bug.
- WintEHR has no 3D code to reuse.
