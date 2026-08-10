"""
RegGuard-Mini -- regulation snippet retrieval.

Per project decision: ALL compliance checking is hardcoded, deterministic
Python (check_r1.py, check_r2.py, check_r3.py). The agent makes NO pass/
fail/needs-review decisions of any kind -- its only role, via
report_agent.py, is to retrieve regulation context and narrate
already-decided results. This file used to also contain an LLM-based
judgment function for borderline R1 cases (review_borderline_case); that
function has been removed, since letting the agent decide a verdict
contradicts this project decision. See project_plan.md for the design
history.
"""
import json

with open("regulation_snippets.json") as f:
    REGULATION_SNIPPETS = json.load(f)


def retrieve_regulation_snippet(rule_id):
    """
    Minimal retrieval step: a keyed lookup into a small local snippet file,
    not a vector database. Honest simplification for a three-rule corpus --
    see project_plan.md (Technology Stack) for why full vector-search RAG
    isn't used here.
    """
    snippet = REGULATION_SNIPPETS.get(rule_id)
    if snippet is None:
        raise KeyError(f"No regulation snippet found for rule '{rule_id}' -- add it to regulation_snippets.json")
    print(f"[RETRIEVE] Loaded snippet for {rule_id}: {snippet['regulation']}")
    return snippet
