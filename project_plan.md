# Autonomous Agent Project Plan
## RegGuard-Mini — Regulatory Pre-Check Agent for Vehicle Geometry

Prepared by: Kimia (Onyx Dynamics UG)

---

## 1. Use Case

**Problem statement.** Automotive exterior designers create vehicle geometry
(STL files) long before compliance engineers review it. Basic regulatory
issues — dimensions over legal limits, insufficient ground clearance, a
bumper outside the permitted height band — are found weeks later and force
redesign loops. There is no lightweight, automated pre-check a designer can
run on a raw geometry file.

**Target users.** Automotive exterior designers (Onyx Dynamics' OnyxHub
audience) wanting instant early feedback; compliance engineers wanting a
reliable first-pass screen.

**Verify.** On a reference geometry with known-compliant dimensions and a
deliberately modified non-compliant variant, the agent must return the
correct verdict for every rule it checks, and never fabricate a citation or
a measurement.

**Current process.** An engineer opens the CAD model, measures dimensions by
hand, and manually cross-references regulation PDFs — a process that takes
hours per variant and happens too late in the design cycle to be useful.

---

## 2. Technology Stack

**Selection framework answers:**

| Question | Answer | Implication |
|---|---|---|
| Needs external knowledge? | Yes, for citation-backed checks (planned, not yet built) | RAG over regulation text — **v2, not in current proof** |
| Needs to interact with external systems? | Yes | Tools that read mesh geometry (an LLM alone cannot measure an STL) |
| Needs multi-step reasoning? | Yes, but shallow, for ambiguous "NEEDS REVIEW" cases | LangGraph or a tool-calling loop — **v2, not in current proof** |
| Needs business-system integration? | No | Out of scope entirely for this lab |
| Needs to be autonomous (no human input)? | No | On-demand CLI only |

**Honest scoping note — project decision on agent role:** the lab asks for
a use case that needs genuine agent capability, not just automation. An
earlier design explored letting the LLM make the PASS/FAIL/NEEDS_REVIEW
call itself for borderline R1 measurements — a stronger match to that
requirement, since the agent would be exercising real judgment. **Per
project decision, that design was replaced**: checking is now 100%
hardcoded, deterministic Python (`check_r1.py`/`check_r2.py`/`check_r3.py`)
for every rule, with zero LLM involvement in any verdict, ever. The
agent's role is narrowed to `report_agent.py`: retrieve the relevant
regulation snippet for each rule and synthesize a plain-English compliance
report from already-decided results — explicitly instructed not to
change or reinterpret a verdict.

This is a legitimate, safety-motivated trade-off (no LLM hallucination can
ever flip a compliance decision), but it's worth being explicit that it's
a lighter interpretation of "requires autonomous agent capabilities" than
the discarded judgment-agent design — the agent here does retrieval and
generation, not decision-making. Named openly rather than glossed over.

**Stack — current build (R1, R2, R3 checking + report agent):**
- Core LLM: OpenAI (`gpt-4o-mini`), used only in `report_agent.py` to
  narrate already-decided results — never to decide a verdict.
- RAG components: a local JSON snippet lookup by rule_id
  (`regulation_snippets.json` + `agent_review.py`), not a vector database.
- Agent framework: none — a single retrieval-then-generate function, no
  LangChain/LangGraph.
- Orchestration: none — manual CLI trigger.
- Tools/integrations: none external beyond the OpenAI API call itself;
  all check inputs are local STL/JSON files.

**Stack — planned v2 (not built):**
- RAG components: Chroma + local embeddings, if the regulation corpus
  grows beyond a handful of rules (see R1 discussion above for why a
  vector DB isn't justified yet at 3 rules).
- A validation step that checks the report agent's stated overall verdict
  against the input JSON's actual verdict, to catch any drift in the
  free-text output (see README_AGENT_SETUP.md, "operational risk").

**Alternatives considered:** (1) a full 6-tool LangGraph agent with RAG
from the start — rejected for the same reason as before: hallucination
risk before the measurement logic itself is proven. (2) The LLM-as-judge
design for borderline cases — built, tested up to the API call, then
retired per project decision in favor of the hardcoded-checking /
report-only-agent split described above. **Trade-off accepted:** the
system is now more conservative and auditable, at the cost of the agent
having less genuine decision authority.

---

## 3. MVP Scope

**In scope — built and verified:**
- R1: overall width/height check (EU Directive 96/53/EC) against
  `rules.yaml`, run on a compliant and a non-compliant synthetic geometry.
- R2: ground clearance check (internal design threshold) against
  `rules.yaml`, run on a compliant and a non-compliant synthetic geometry.
- R3: bumper height band check (illustrative UNECE-context band) against
  `rules.yaml`, run on a compliant and a non-compliant bumper-component
  geometry.
- Deterministic PASS/FAIL verdict, JSON output record, full execution trace
  for every run.
- Report agent (OpenAI, `report_agent.py`): reads already-decided check
  results for R1/R2/R3, retrieves the matching regulation snippet, and
  synthesizes a plain-English compliance report. Makes no verdict
  decisions. Requires the user's own API key; not part of the core
  deterministic proof.

**Out of scope (v2+):**
- RAG-based citation retrieval against real regulation documents (current
  retrieval is a local snippet lookup, not vector search).
- Any LLM involvement in deciding a verdict, for any rule — retired by
  project decision (see Technology Stack above).
- Automated validation that the report agent's narrated verdict matches
  the input JSON's actual verdict (currently relies on the prompt
  instruction alone).
- Wheel-contact-aware ground clearance (current R2 measures underbody
  height above an assumed flat plane, not true wheel-touching clearance).
- Real (non-synthetic) vehicle mesh input.
- Validation that an R3 input file actually contains only a bumper
  component (currently assumed, not checked).
- UI, scheduling, error notification, n8n or business-system integration.

**Success metrics:**
- Correct verdict on both test geometries, for R1, R2, and R3 — **achieved**.
- Every run logs its key assumption (unit inference for R1, ground-plane
  assumption for R2 and R3) — **achieved**.
- Zero external network calls, zero secrets in the deterministic core
  workflow — **achieved**. (The optional report agent does call an
  external API, only with a user-supplied key.)
- A reviewer can follow exactly one input to one output via `lab_proof.md`
  — **achieved**.

---

## 4. Risk Assessment

| Risk | Category | Probability | Impact | Mitigation |
|---|---|---|---|---|
| Silent unit-inference drift (R1) — a malformed input lands on the wrong side of the mm-vs-meters heuristic and produces a confident but wrong verdict | Technical | Medium | High | Log raw extents and the unit assumption on every run (already implemented); alert when converted length falls outside a plausible vehicle range. |
| Ground-plane assumption doesn't hold on a real mesh (R2) — no wheels are modeled, so "lowest point" isn't true ground contact | Technical | High (known, current) | High if mistaken for a certified reading | Explicit "no wheel-contact detection" disclaimer in every R2 report; do not present R2 output as a certified clearance measurement. |
| Overclaiming what's built — presenting the deterministic proof as if it were the full agentic concept | Business | Medium | High (credibility risk with reviewer/teacher) | This document and `lab_proof.md` both name the gap explicitly rather than implying RAG/LLM judgment exists. |
| Synthetic test geometries aren't representative of real vehicle meshes | Data | High (known, current) | Low for this lab's grading purpose (ground truth is exact by construction) | Label test fixtures clearly as synthetic; do not use as a validated tool on real geometry without further testing. |

---

## 5. Implementation Plan

**Phase 1 — Setup (done).** `rules.yaml`, synthetic test-geometry generation
with known ground truth (`generate_test_geometries.py`,
`generate_r2_geometries.py`).

**Phase 2 — Core workflow, R1 (done).** `check_r1.py`: load → validate →
normalize → measure → decide → record. Verified against a compliant and a
non-compliant geometry.

**Phase 3 — Core workflow, R2 (done).** `check_r2.py`: load → validate →
measure ground clearance → decide → record. Verified against a compliant
and a non-compliant geometry. Ground-plane limitation named explicitly.

**Phase 3b — Core workflow, R3 (done).** `check_r3.py`: load → validate →
measure bumper z-band → decide → record. Verified against a compliant and
a non-compliant bumper-component geometry. Reuses R2's ground-plane
assumption; illustrative regulation band flagged as unverified.

**Phase 3c — Report agent (done, optional; supersedes an earlier
judgment-agent design).** `agent_review.py` (retrieval only) +
`report_agent.py`: loads already-decided R1/R2/R3 results, retrieves the
matching regulation snippet per rule, and asks OpenAI to synthesize a
plain-English report -- explicitly forbidden from changing any verdict.
An earlier version of this phase let the LLM decide PASS/FAIL/
NEEDS_REVIEW itself for borderline R1 cases; that was built, verified up
to the API call, then retired per project decision in favor of this
report-only design. Verified up to the point of the actual API call,
which requires the user's own key.

**Phase 4 — Verification (done).** Execution traces and output records
captured for all six deterministic runs (R1×2, R2×2, R3×2), plus a
real-mesh case study (`real_mesh_case_study.py`, Appendix in
`lab_proof.md`); assembled into `lab_proof.md` as the single reviewer
entry point.

**Not started (named as v2+, not attempted in this submission):** vector-
search RAG over real regulation documents, any LLM involvement in
verdict decisions, automated validation of the report agent's narrated
verdict against the input JSON, wheel-aware ground clearance, bumper-only
input validation for R3.

---

## 6. Success Metrics

1. R1, R2, and R3 all return the correct verdict on their respective
   PASS/FAIL test pairs — **100%, achieved**.
2. Every run logs the assumption it depends on (unit inference / ground
   plane) rather than hiding it — **achieved**.
3. Zero fabricated verdicts — every PASS/FAIL/etc. comes from hardcoded
   Python comparison logic, never from an LLM, for any rule — **achieved
   by construction, and structurally enforced** (the report agent has no
   code path that could alter a verdict, not just a prompt instruction
   asking it not to). The report agent's regulation text is instructed not
   to go beyond the retrieved snippet, though that part is a prompt
   instruction, not a structural guarantee -- worth spot-checking real
   outputs.
4. Zero external network calls, zero secrets, in the deterministic core —
   **achieved**. The optional report agent calls OpenAI, only with a
   user-supplied key, never committed to the project.
5. A reviewer can trace one input to one output via `lab_proof.md` — **achieved**.
