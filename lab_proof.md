# lab_proof.md — RegGuard-Mini, R1 workflow slice

Entry point for the reviewer. This proves one narrow, automated workflow —
not the full RegGuard-Mini concept (see `pitch.md` for that).

## Pseudocode mapping

- **INPUT:** one STL file path (vehicle geometry).
- **DECIDE:** measured width/height vs. the R1 limits in `rules.yaml`
  (width ≤ 2.55 m, height ≤ 4.0 m, EU Directive 96/53/EC). Destination: a
  JSON record in `outputs/`.
- **BUILD:** trigger (CLI argument) → transform (load, validate, normalize
  units, measure bounding box) → action (compare to limits, write record).
  No LLM in this slice — R1 is deterministic bounding-box math against a
  static limit, so it doesn't need one.
- **VERIFY:** run on a compliant reference geometry and a deliberately
  non-compliant one; confirm both verdicts are correct.
- **EXPLAIN:** see bottom of this document.

## 1. Workflow export / configuration

`rules.yaml`:
```yaml
rules:
  - id: R1
    name: "Overall vehicle dimensions"
    regulation: "EU Directive 96/53/EC"
    limits:
      width_m: 2.55
      height_m: 4.0
```

`check_r1.py` — full source in this submission folder. Pipeline:
`load_and_validate → normalize → get_dimensions → check_r1 → write JSON report`.

## 2. Input payload

Two synthetic box-proxy STL geometries were generated with **exactly known**
ground-truth dimensions (`generate_test_geometries.py`), so the verification
in step 4 has a certain answer rather than an estimated one:

| File | length_m | width_m | height_m | Expected R1 verdict |
|---|---|---|---|---|
| `geometries/reference_car.stl` | 4.5 | 1.9 | 1.5 | PASS |
| `geometries/illegal_car.stl` | 4.5 | 2.755 | 1.5 | FAIL (width) |

The illegal variant is the same box, scaled ×1.45 on the width axis only —
the exact transform is in `generate_test_geometries.py`.

**Primary input for this proof:** `geometries/illegal_car.stl`

## 3. Execution trace (primary run — illegal_car.stl)

```
[TRIGGER] Input received: geometries/illegal_car.stl
[VALIDATE] Loaded mesh: 12 faces, watertight=True
[NORMALIZE] Raw bounding-box extents: [4.5, 2.755000114440918, 1.5] | max extent <= 100 -> assuming meters already, no conversion
[MEASURE] length=4.5m width=2.755m height=1.5m
[DECIDE] Rule R1 verdict: FAIL (failed_fields: ['width_m'])
[ACTION] Report written to outputs/illegal_car_report.json
```

## 4. Output record (primary run)

```json
{
  "input_file": "geometries/illegal_car.stl",
  "timestamp": "2026-08-06T22:36:33Z",
  "unit_assumption": "max extent <= 100 -> assuming meters already, no conversion",
  "measured_dimensions": { "length_m": 4.5, "width_m": 2.755, "height_m": 1.5 },
  "check": {
    "rule_id": "R1",
    "regulation": "EU Directive 96/53/EC",
    "measured": { "width_m": 2.755, "height_m": 1.5 },
    "limit": { "width_m": 2.55, "height_m": 4.0 },
    "verdict": "FAIL",
    "failed_fields": ["width_m"]
  }
}
```

## 5. Supporting evidence — second run (reference_car.stl)

Included beyond the minimum requirement, because one PASS-only or FAIL-only
run can't prove the check actually discriminates. Full trace and JSON are in
`outputs/trace_reference_car.txt` and `outputs/reference_car_report.json`;
verdict was **PASS**, `failed_fields: []`, as expected from the known ground
truth above.

---

# R2 workflow slice — ground clearance

## Pseudocode mapping

- **INPUT:** one STL file path.
- **DECIDE:** measured ground clearance vs. the R2 threshold in `rules.yaml`
  (0.12 m, internal design rule — **not** an external regulation, unlike R1).
- **BUILD:** trigger (CLI) → transform (load, validate, read min-z) → action
  (compare to threshold, write record).
- **VERIFY:** run on a geometry with known clearance above the threshold and
  one below it.

## 1. Workflow export / configuration

`rules.yaml` R2 entry:
```yaml
  - id: R2
    name: "Ground clearance"
    regulation: "Internal design rule (off-road classification reference, not an external mandate)"
    limits:
      min_clearance_m: 0.12
```
`check_r2.py` — full source in this submission folder.

**Named limitation, not hidden:** this check reads the mesh's lowest point
(`min_z`) and treats world `z=0` as the ground plane. There are no wheels
modeled, so this is *underbody-above-a-flat-plane*, not a true
wheel-contact-aware clearance measurement. A real vehicle mesh with wheels
would need wheel-contact-patch detection first — that's out of scope for
this slice and is flagged in the risk section below, not glossed over.

## 2. Input payload

Two box-proxy geometries, same body dimensions as the R1 pair, translated to
a controlled height above the assumed ground plane
(`generate_r2_geometries.py`):

| File | clearance_m | Expected R2 verdict |
|---|---|---|
| `geometries/ground_clearance_ok.stl` | 0.150 | PASS |
| `geometries/ground_clearance_fail.stl` | 0.080 | FAIL |

**Primary input for this proof:** `geometries/ground_clearance_fail.stl`

## 3. Execution trace (primary run)

```
[TRIGGER] Input received: geometries/ground_clearance_fail.stl
[VALIDATE] Loaded mesh: 12 faces, watertight=True
[MEASURE] min_z = 0.080 m  [ASSUMPTION: world z=0 is the ground plane; no wheel-contact detection]
[DECIDE] Rule R2 verdict: FAIL
[ACTION] Report written to outputs/ground_clearance_fail_report.json
```

## 4. Output record (primary run)

```json
{
  "input_file": "geometries/ground_clearance_fail.stl",
  "timestamp": "2026-08-06T22:43:03Z",
  "ground_plane_assumption": "world z=0 assumed to be pavement; no wheel-contact detection in this mesh",
  "check": {
    "rule_id": "R2",
    "regulation": "Internal design rule (off-road classification reference, not an external mandate)",
    "measured": { "ground_clearance_m": 0.08 },
    "limit": { "min_clearance_m": 0.12 },
    "verdict": "FAIL"
  }
}
```

## 5. Supporting evidence — second run (ground_clearance_ok.stl)

Verdict was **PASS** (`ground_clearance_m: 0.15` ≥ `0.12`), as expected.
Full trace and JSON: `outputs/trace_ground_clearance_ok.txt` and
`outputs/ground_clearance_ok_report.json`.

## R2-specific risk this proof does NOT resolve

The reviewer risk raised earlier — "ground-clearance measurement assumes a
clean ground plane" — is only partly addressed here. This slice proves the
threshold comparison logic is correct given a clearance number; it does
**not** prove the clearance number itself would be correct on a real vehicle
mesh with wheels, mirrors, or sensors, since none of those are modeled. That
remains open scope, named explicitly rather than implied as solved.

---

## 6. R3 — Bumper height band

**Workflow config:** `check_r3.py`, rules from `rules.yaml` (rule id `R3`).
Unlike R1/R2, the input is a **bumper component** file, not the whole
vehicle — this mirrors a real pipeline where a bumper trim part is
plausibly exported as its own STL. Reuses R2's ground-plane assumption
(world z=0 = pavement).

**Input payload:** `geometries/bumper_compliant.stl` (box, z-span
[0.420, 0.480] m by construction — see `generate_r3_geometries.py`).

**Primary execution trace:**
```
[TRIGGER] Input received: geometries/bumper_compliant.stl
[VALIDATE] Loaded mesh: 12 faces, watertight=True
[MEASURE] bumper z-band = [0.420, 0.480] m  [ASSUMPTION: world z=0 is the ground plane, reused from R2; input assumed to be the bumper component only]
[DECIDE] Rule R3 verdict: PASS (failed_fields: none)
[ACTION] Report written to outputs/bumper_compliant_report.json
```

**Primary output record:**
```json
{
  "input_file": "geometries/bumper_compliant.stl",
  "timestamp": "2026-08-07T10:08:16Z",
  "ground_plane_assumption": "world z=0 assumed to be pavement (reused from R2); input assumed to be the bumper component only",
  "check": {
    "rule_id": "R3",
    "regulation": "UNECE pedestrian-protection context (illustrative band, not verified against official published text)",
    "measured": { "min_z_m": 0.42, "max_z_m": 0.48 },
    "limit": { "min_bumper_height_m": 0.4, "max_bumper_height_m": 0.5 },
    "verdict": "PASS",
    "failed_fields": []
  }
}
```

**Supporting evidence — second run (`bumper_fail.stl`):** verdict was
**FAIL** on `min_bumper_height_m` (`min_z_m: 0.30` < `0.40`), as expected.
Full trace and JSON: `outputs/r3_trace_fail.txt` and
`outputs/bumper_fail_report.json`.

**Citation honesty note:** the `[0.40, 0.50]` m band is an illustrative
figure I could not verify against the official UNECE pedestrian-protection
text. It is explicitly flagged as unverified in `rules.yaml`, in the
regulation field of every R3 report, and here — not presented as a
confirmed legal citation.

**R3-specific risk this proof does NOT resolve:** this check assumes the
input file contains only the bumper component. Feeding it a full-vehicle
mesh (like `reference_car.stl`) would silently measure the wrong thing —
there's no validation yet that the input is actually a bumper-only file.

---

## 7. Appendix — real-mesh case study (`Audi_R8_2017.stl`)

The R1/R2/R3 proofs above use synthetic box geometries with exact, known
ground truth by construction. To test against something less controlled, a
real downloaded vehicle mesh (`Audi_R8_2017.stl`, 814,038 faces, not
watertight) was run through the pipeline. **This is documented as a case
study, not a claim that `check_r1.py`/`check_r2.py` handle arbitrary real
meshes unmodified** — they don't, and the gap is worth recording.

**What the raw file actually contained:** 3,545 disconnected mesh
components, not one clean body. 3,341 of them turned out to be 2-face flat
quads — a full-extent floor plane at z=0 and several backdrop panels at
z=2.877m, i.e. studio/render scenery bundled into the download, not part
of the vehicle. Naively bounding-boxing the whole file gives an implausible
~7.9m-wide "car," entirely from this scenery.

**What was needed to get a trustworthy measurement:** excluding components
with ≤10 faces (scenery), then remapping axes — the mesh's natural
convention turned out to be X=width, Y=length, Z=height, not the
[length(X), width(Y), height(Z)] convention `check_r1.py` assumes based on
how the synthetic test boxes were built. The remap was only verifiable by
checking the result against known real-world Audi R8 dimensions (~4.42m
length, ~1.24m height) — there is no general way to auto-detect axis
convention from geometry alone.

**Result after correction:** length=4.415m, width=2.038m, height=1.241m
(R1 → **PASS**); underbody clearance (wheels excluded) = 0.065m, below the
0.12m threshold (R2 → **FAIL** — plausible for this vehicle class, not
necessarily a modeling error). Full trace and JSON:
`outputs/audi_r8_case_study_trace.txt`,
`outputs/audi_r8_case_study_report.json`. The correction logic itself is
in `real_mesh_case_study.py`, with its heuristics and limitations stated
in the file's own docstring — the ≤10-face scenery filter and the
face-count-based wheel identification are both tuned to this specific
file and are not general solutions.

**Why this matters for the risk assessment:** the axis-convention and
scenery-filtering problems are invisible unless you already know the
vehicle's real dimensions to check against — exactly the kind of silent,
confident-but-wrong failure named in the EXPLAIN answer above, now
observed on a real file rather than hypothesized.

## EXPLAIN — first failure mode to monitor if this ran daily

**Silent unit-inference drift.** `normalize()` guesses meters vs. millimeters
from the raw bounding-box magnitude (`max_extent > 100` → assume mm). A
malformed or unusually-scaled input could land on the wrong side of that
heuristic and get measured in the wrong unit — producing a confident but
wrong PASS or FAIL rather than an error. Monitoring plan: log the raw extents
and the unit assumption on every run (already done — see the `[NORMALIZE]`
line above), and alert whenever the converted length falls outside a
plausible vehicle range (e.g. not between 2–10 m).

## Files in this submission

- `lab_proof.md` — this file
- `workflow_reviewer_critique.md` — the Workflow Reviewer role deliverable
  (three risks, two trace checks, one simplification, verification
  evidence), per the lab's required output format
- `pitch.md` — project introduction (full RegGuard-Mini concept, R1–R3)
- `project_plan.md` — formal Part 1 planning document
- `rules.yaml` — R1, R2, and R3 configuration
- `generate_test_geometries.py` — builds the R1 test STLs with known ground truth
- `check_r1.py` — the R1 workflow
- `generate_r2_geometries.py` — builds the R2 test STLs with known ground clearance
- `check_r2.py` — the R2 workflow
- `generate_r3_geometries.py` — builds the R3 bumper-component test STLs
- `check_r3.py` — the R3 workflow
- `agent_review.py`, `regulation_snippets.json`, `report_agent.py`,
  `README_AGENT_SETUP.md` — the optional report agent. Checking stays
  100% hardcoded Python (no LLM ever decides a verdict); the agent's only
  job is retrieval + plain-English report synthesis from already-decided
  results. Requires your own OpenAI API key to actually run — see the
  README.
- `real_mesh_case_study.py` — real-mesh (Audi R8) investigation, see
  Appendix below
- `geometries/reference_car.stl`, `geometries/illegal_car.stl`
- `geometries/ground_clearance_ok.stl`, `geometries/ground_clearance_fail.stl`
- `geometries/bumper_compliant.stl`, `geometries/bumper_fail.stl`
- `outputs/` — every JSON report and execution trace for R1, R2, and R3,
  plus the Audi R8 case-study report and trace

No secrets, API keys, or unrelated files — the R1/R2/R3 checking core
makes no external calls at all. Only the optional report agent does, and
only with a key you provide yourself, never committed to this bundle.
