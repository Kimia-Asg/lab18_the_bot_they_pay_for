# Workflow Reviewer Critique

**Role:** Workflow reviewer
**Task:** Challenge the RegGuard-Mini event-flow plan before building/submitting.
**Constraint honored:** this critique does not build the workflow — it identifies brittle mappings and missing checks, per the lab's role definition.

---

## Three workflow risks

1. **Unit-inference is a brittle mapping.** `normalize()` guesses meters vs.
   mm from bounding-box magnitude (~4.5 → m, ~4500 → mm). The EXPLAIN
   answer already names this as the top failure mode — but the tool only
   *logs* the assumption, it doesn't *gate* on it. There's no rule for
   what happens when a mesh lands in an ambiguous size range (e.g. a
   scaled or malformed input). Silent wrong-unit inference produces a
   confident, wrong PASS.
2. **Ground-clearance measurement assumes a clean ground plane.** R2 takes
   "min z-distance body-to-ground," but that's only correct if the
   z=0 alignment is actually the ground contact point *and* excludes
   protrusions (mirrors, sensors) that regulations usually don't count.
   If the reference/illegal STL pair doesn't stress-test that exclusion,
   the metric could quietly measure the wrong feature and still look
   right on the two test cases.
3. **Citation is checked for existence, not correctness.** A regulation
   lookup can confirm a cited clause/snippet exists for a given rule ID —
   but nothing verifies the retrieved snippet is actually the right one
   for that specific measurement. A plausible-sounding but mismatched
   citation would pass "zero fabrication" while still being wrong. That's
   a subtler brittle mapping than the numeric one, which is properly
   locked down via `rules.yaml`.

## Two trace checks

1. Confirm the trace logs the **inferred unit scale and raw bounding-box
   numbers at the normalize step** — not just the final verdict. Without
   that, a reviewer can't catch silent unit misclassification without
   rerunning the whole thing themselves.
2. Confirm the trace shows, per rule, the **triplet side by side**:
   measured value → YAML limit → verdict. That's what lets a reviewer
   verify the verdict was computed from stated inputs, not asserted.

## One simplification

Don't build a full multi-tool RAG/LangGraph agent for the first proof.
Cut to **one** trigger → transform → action: STL in → compute bounding
box (normalize + measure) → R1 verdict out (width/height vs.
`rules.yaml`, static rule-ID reference instead of live RAG). That's the
literal "one input, one transformation, one output a reviewer can
inspect" — the cleanest slice to prove the critical path first, with R2,
R3, and any RAG/agent layer as explicit next steps rather than built
upfront.

## Verification — execution evidence to name

The strongest proof isn't one successful run — it's **two saved output
records from the same code path**: a compliant geometry producing PASS,
and a deliberately non-compliant geometry producing FAIL, plus the trace
file showing the tool-call sequence and the logged assumptions for each.
That pair is what proves the workflow discriminates correctly rather than
just running without erroring.

---

**Outcome:** this critique directly shaped the final build — R1/R2/R3 were
each proven with exactly this PASS/FAIL pair pattern, every run logs its
key assumption (unit inference for R1, ground-plane assumption for R2/R3)
rather than hiding it, and the deterministic core was built and proven
before any agent/LLM layer was added on top.
