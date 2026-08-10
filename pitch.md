# RegGuard-Mini — Project Pitch

## The problem
Automotive exterior designers create vehicle geometry (STL files) long before compliance engineers check it against regulations. Basic issues — dimensions over legal limits, insufficient ground clearance, a bumper outside its permitted height band — surface weeks later, forcing costly redesign loops.

## Who it's for
Automotive exterior designers (e.g. Onyx Dynamics' OnyxHub audience) who want instant feedback on a model before it reaches compliance review, and compliance engineers who want a reliable first-pass screen.

## How it's done today
An engineer opens the CAD model, measures dimensions by hand, and manually cross-references regulation PDFs — a process that takes hours per variant and happens too late to be useful.

## The proposed solution
RegGuard-Mini is an agent that takes a raw vehicle STL file, measures the geometric quantities that regulations actually govern, retrieves the relevant regulation clause, and returns a structured PASS / FAIL / NEEDS REVIEW report — with the measured value, the legal limit, and a citation for every check.

## Why it matters
It moves regulatory feedback from "weeks after the geometry is finalized" to "the moment the file is ready" — catching violations before they cost a redesign cycle.

## The three MVP checks
- **R1 — Overall dimensions:** width ≤ 2.55 m, height ≤ 4.0 m (EU Directive 96/53/EC), from the mesh's bounding box.
- **R2 — Ground clearance:** body-to-ground distance stays above a minimum threshold.
- **R3 — Bumper height band:** the bumper's lower/upper edge sits within a permitted height range (UNECE pedestrian-protection context).

All three reduce to bounding-box and distance math on the STL — no curvature or crash analysis — which is what keeps the MVP buildable in a short timebox.

## What this lab actually proves
This pitch introduces the full RegGuard-Mini concept. The lab submission proves three slices of it end-to-end: **R1 — overall width/height check** (EU Directive 96/53/EC), **R2 — ground clearance**, and **R3 — bumper height band** (UNECE pedestrian-protection context, illustrative limits), each run on a compliant geometry and a deliberately non-compliant one, with a full execution trace a reviewer can inspect. The RAG citation layer and full LLM-driven judgment (beyond the optional borderline-case extension) are named as next steps — not claimed as built in this submission.
