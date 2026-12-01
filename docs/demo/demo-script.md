# Demonstration script

One synthetic patient, six stages. Every workstream builds toward exactly
this sequence. "Today" describes what the scaffold already does in fixture
mode; "Target" is what the finished demo shows at that stage.

Patient: Morgan Ellery (SYNTHETIC), 64, `p4d-hf-001`. Timeline 20 to 23 Nov 2026.

New information is fed from a terminal, not from the workspace (in real use it
arrives from the record): run `npm run demo` next to `npm run dev` (behind
WintEHR: `npm run demo -- --api https://<host>/api/patient4d`). Space or enter
introduces the next study or event, `r` resets, `q` quits. The workspace picks
each change up within 5 seconds.

Before starting: press `r` in the demo feed (or restart the API). State v1.

## Stage 1: clinical presentation (state v1)

Say: "This is the patient as the record knows them on arrival."

| Panel | Shows |
|---|---|
| Clinical | Suspected new-onset heart failure. HR 112, RR 28, SpO2 89%, BP 108/72, NT-proBNP 3,850, weight 92.4 kg. Five open questions, all unresolved |
| Avatar, severity | lungs moderate, lower extremities severe, heart envelope moderate; chambers and valves grey wireframe (not assessed) |
| Avatar, uncertainty | every cardiac sub-structure "not assessed"; lungs "open questions" |
| Imaging | "No imaging is available at this timepoint." |
| Copilot | "Summarize the patient's current condition." -> key findings; proposes considering echocardiography; five questions open |

Point to make: grey wireframe means unknown, not normal.

## Stage 2: chest radiograph (v2)

Action: press space in the demo feed (introduces **Chest radiograph, PA and lateral**).

| Panel | Change |
|---|---|
| Imaging | study opens: cardiomegaly, bilateral interstitial opacities, small bilateral effusions; report text; source image |
| Clinical | "What explains the hypoxemia?" unresolved -> partially resolved (congestion supported). LV function and valves still unresolved |
| Avatar | pleural spaces appear (mild); inferred finding "pulmonary congestion" on the lungs, marked inferred |
| Copilot | "What does the latest imaging study contribute?" -> lists the three findings and the question they inform |

Point to make: the radiograph supports congestion and leaves ventricular and
valvular function unknown.

## Stage 3: echocardiogram (v3)

Action: press space in the demo feed (introduces **Transthoracic echocardiogram**).

| Panel | Change |
|---|---|
| Imaging | LVEF 28%, LVIDd 64 mm, global hypokinesis, moderate mitral regurgitation, no significant aortic stenosis |
| Clinical | LV function -> characterized. Valves -> partially resolved (mechanism of MR missing). Cause of cardiomyopathy stays unresolved, with refined missing information |
| Avatar | left ventricle severe, mitral valve moderate, aortic valve normal (assessed and unremarkable) |
| Copilot | the echo's contribution; etiology named as still open |

Point to make: characterizing the phenotype does not establish the cause.
Target: cine loop or still frames in the image viewer.

## Stage 4: response to diuresis (v4)

Action: press space in the demo feed (introduces **Day 3 reassessment after diuresis**).

| Panel | Change |
|---|---|
| Clinical | weight 88.1 kg, SpO2 90% on 4 L/min, oxygen flow 4 L/min. Hypoxemia question: congestion alone no longer accounts for it |
| Avatar, trajectory | lower extremities improving; lungs worsening |
| Timeline | "Compare with previous" shows what changed |
| Copilot | "Why is this patient still hypoxic despite diuresis?" -> states the discordance, says no cross-sectional imaging exists, proposes considering it for clinician review; switches to the uncertainty layer and highlights the lungs |

Point to make: the system notices that two trajectories disagree, and the
agent says what it does not know.

## Stage 5: chest CT (v5)

Action: press space in the demo feed (introduces **CT chest without contrast**).

| Panel | Change |
|---|---|
| Imaging | residual effusions, compressive lower-lobe atelectasis, interstitial thickening improved; three derived meshes listed |
| Avatar | lower lobes appear (moderate); "Imaging-derived (3)" becomes available |
| Avatar, imaging-derived | meshes shown in isolation with the notice that they are not registered to the avatar. Today: PLACEHOLDER shapes, labelled. Target: real CT segmentation |
| Clinical | hypoxemia question stays partially resolved, now with "relative contribution of atelectasis" and "pulmonary vasculature not assessed on non-contrast CT" as what is missing |

Point to make: the CT refines the question; it does not close it.

## Stage 6: the question

Ask: **"Why is this patient still hypoxic despite diuresis?"**

The answer:

- established: persistent hypoxemia; systemic congestion improving; CT shows
  effusions with compressive atelectasis
- plausible: the atelectasis contributes; causation is not established
- still unknown: relative contribution; pulmonary vasculature
- view: opens the CT, opens the report sentence as source evidence, switches
  to the uncertainty layer, highlights lungs, lower lobes and pleural spaces

Then:

- click an earlier timeline event: the header shows "Viewing as of", the CT
  disappears from every panel, and asking again gives an answer with no CT
- return to latest; "Show in view" on an older answer is disabled once the
  record has moved on

Today the answers are scripted templates over the patient state
(`mode: "mock"`, shown as "Scripted mock answer, not an AI model"). Target:
the same structure produced by the reasoning agent with tool calls.

## From WintEHR (target for the 70% checkpoint)

Start in the WintEHR chart for the demo patient, open the **Patient4D** tab,
run stages 1 to 6, then use "Back to WintEHR chart".

## If something fails on stage

| Failure | Do |
|---|---|
| WintEHR is down | open `http://localhost:5180` directly (fixture mode) |
| API is down | `npm run dev:mock` and reload: same sequence from committed fixtures |
| Agent slow or failing | the labelled fallback answers automatically; continue |
| 3D does not render | use the structure list under the avatar; it selects and highlights the same structures |
| A mesh fails to load | the view says which; continue with the report and findings |

## Wording to keep honest

Say "synthetic patient", "schematic avatar", "imaging-derived mesh" (only
once it is one), "plausible contributor", "for clinician review". Do not say
"digital twin", "diagnosis", or "the AI ordered".
