"""
RegGuard-Mini -- report-writing agent.

Per project decision: all compliance CHECKING is hardcoded, deterministic
Python (check_r1.py, check_r2.py, check_r3.py). This agent makes NO
pass/fail/needs-review decisions and does not second-guess any verdict --
its only job is to read already-decided check results and turn them into
a clear, human-readable compliance report, using retrieved regulation
context.

This replaces an earlier design (agent_review.py's review_borderline_case
+ check_r1_agentic.py) where the LLM made the PASS/FAIL/NEEDS_REVIEW call
itself for borderline measurements. That design is superseded -- decision
authority now lives entirely in the deterministic checkers.

INPUT:   one or more check-result JSON files (already produced by
         check_r1.py / check_r2.py / check_r3.py)
DECIDE:  nothing -- all verdicts were already decided deterministically.
         The only "decision" left is which regulation snippets to retrieve,
         which is a fixed lookup by rule_id, not a judgment call.
BUILD:   trigger (CLI args: report file paths) -> transform (load results,
         retrieve regulation snippets, ask the LLM to narrate -- never to
         re-decide) -> action (write a markdown compliance report)
VERIFY:  run against an all-PASS vehicle (reference_car + ground_clearance_ok
         + bumper_compliant) and an all-FAIL vehicle (illegal_car +
         ground_clearance_fail + bumper_fail); the report's stated verdicts
         must match the input JSON verdicts exactly, since the agent is not
         permitted to change them.

Requires:
  pip install openai
  export OPENAI_API_KEY="sk-..."   (never hardcode the key in this file)
"""
import sys
import json
import os
import time

from openai import OpenAI
from agent_review import retrieve_regulation_snippet

MODEL = "gpt-4o-mini"
# More capable, pricier alternative: MODEL = "gpt-4o"


def load_check_results(paths):
    results = []
    for p in paths:
        with open(p) as f:
            results.append(json.load(f))
    return results


def retrieve_snippets_for(results):
    """Retrieval step -- pulls the regulation snippet for each rule_id
    present in the loaded results. Fixed lookup, not a judgment call."""
    snippets = {}
    for r in results:
        rule_id = r.get("check", {}).get("rule_id")
        if rule_id and rule_id not in snippets:
            snippets[rule_id] = retrieve_regulation_snippet(rule_id)
    return snippets


def build_report(results, snippets):
    client = OpenAI()  # reads OPENAI_API_KEY from the environment

    prompt = f"""You are writing a compliance report for an automotive design review.

The check results below are ALREADY DECIDED, produced by deterministic
Python checks. You must NOT change, second-guess, or re-evaluate any
verdict. Your only job is to explain these results clearly in plain
English, using the regulation context provided.

CHECK RESULTS (JSON, one entry per rule):
{json.dumps(results, indent=2)}

REGULATION CONTEXT (JSON, paraphrased, not verified verbatim -- see the
'note' field on each entry):
{json.dumps(snippets, indent=2)}

Write a short markdown compliance report with:
- A one-line overall verdict: PASS only if every rule's verdict is PASS,
  otherwise FAIL. This must exactly match what the input verdicts imply --
  do not soften or reinterpret a FAIL.
- A short section per rule (whichever of R1/R2/R3 are present), stating
  the measured value(s), the limit(s), the verdict exactly as given, and
  one plain-English sentence referencing the regulation context.
- Do not invent any regulation text, article number, or figure not present
  in the input above.
"""

    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=700,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content.strip()


def main():
    if len(sys.argv) < 2:
        print("Usage: python report_agent.py <report1.json> [report2.json ...]")
        sys.exit(1)
    paths = sys.argv[1:]

    print(f"[TRIGGER] Input received: {paths}")
    results = load_check_results(paths)
    print(f"[VALIDATE] Loaded {len(results)} check result(s)")

    snippets = retrieve_snippets_for(results)
    print(f"[RETRIEVE] Loaded {len(snippets)} regulation snippet(s): {list(snippets.keys())}")

    print("[BUILD] Asking agent to synthesize report (no verdict changes permitted)...")
    report_text = build_report(results, snippets)

    os.makedirs("outputs", exist_ok=True)
    out_path = f"outputs/compliance_report_{int(time.time())}.md"
    with open(out_path, "w") as f:
        f.write(report_text)
    print(f"[ACTION] Report written to {out_path}")


if __name__ == "__main__":
    main()
