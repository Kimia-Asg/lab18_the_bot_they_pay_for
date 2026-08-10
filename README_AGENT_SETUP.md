# Running the report agent in VS Code

## Design (per project decision)

All compliance **checking** is hardcoded, deterministic Python
(`check_r1.py`, `check_r2.py`, `check_r3.py`). The **agent makes no
pass/fail/needs-review decisions of any kind**. Its only job, in
`report_agent.py`, is to:

1. Load already-decided check-result JSON files
2. Retrieve the relevant regulation snippet for each rule (a fixed local
   lookup, not a judgment call -- see `agent_review.py`)
3. Ask an LLM to write a plain-English compliance report explaining those
   results -- explicitly instructed not to change or reinterpret any
   verdict

This replaced an earlier design where the LLM itself decided PASS/FAIL/
NEEDS_REVIEW for borderline R1 measurements (`check_r1_agentic.py`,
now removed). That design let the agent make real judgment calls, which
is a stronger match to the lab's "requires autonomous agent capabilities"
requirement -- but per project decision, decision authority now stays
entirely in the deterministic checkers, and the agent's role is narrower:
retrieval + report synthesis only. Worth being aware of that trade-off
when it comes to how the lab evaluates "not just automation."

## 1. Install dependencies

```
pip install -r requirements.txt
```

## 2. Set your API key as an environment variable -- never paste it into a file or into chat

macOS / Linux (VS Code integrated terminal):
```
export OPENAI_API_KEY="your-key-here"
```

Windows (PowerShell):
```
$env:OPENAI_API_KEY="your-key-here"
```

**Model note:** `report_agent.py` defaults to `gpt-4o-mini` -- a model
confirmed real and currently documented. Check your OpenAI dashboard
before relying on this long-term; the model string is the only thing
you'd need to change.

## 3. Run the deterministic checks (no API key needed, no cost)

```
python check_r1.py geometries/reference_car.stl
python check_r2.py geometries/ground_clearance_ok.stl
python check_r3.py geometries/bumper_compliant.stl
```

Each writes a JSON report to `outputs/`.

## 4. Run the report agent (this is the one that calls the real API)

```
python report_agent.py outputs/reference_car_report.json outputs/ground_clearance_ok_report.json outputs/bumper_compliant_report.json
```

Expected: the trace shows `[VALIDATE]` loading the check results,
`[RETRIEVE]` loading one regulation snippet per rule, then `[BUILD]`
calling the agent, and finally a markdown report written to
`outputs/compliance_report_<timestamp>.md`.

## Already verified in the build environment (no key available there)

- Loading check-result JSON files: real, executed, correct.
- Regulation-snippet retrieval by rule_id: real, executed, correct --
  verified against both an all-PASS vehicle (reference_car +
  ground_clearance_ok + bumper_compliant) and an all-FAIL vehicle
  (illegal_car + ground_clearance_fail + bumper_fail).
- The actual `client.chat.completions.create(...)` call: **not run** --
  fails cleanly with `openai.OpenAIError: Missing credentials` because no
  key is set in the build sandbox. This is the one step that needs your
  key to complete.

## What "EXPLAIN" should say about this design

**Mapping:** checking and reporting are fully separated. The deterministic
checkers (`check_r1.py`/`check_r2.py`/`check_r3.py`) remain independently
provable, exactly as in the original lab proof. The report agent is a
second, later stage that only reads their output -- it cannot alter a
verdict even if it "disagreed."

**Operational risk to monitor daily:** the agent silently reinterpreting
or softening a FAIL verdict in its prose, even though it's instructed not
to. Since the agent's output is free-text (not structured JSON like the
checkers), there's no automatic guardrail catching a mismatch between the
report's stated verdict and the input JSON's actual verdict -- that would
need a follow-up validation step (e.g., regex-checking the report's
overall-verdict line against the input) if this were used for anything
beyond an internal review aid.
