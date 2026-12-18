"""The analyst agent: every rule must evaluate, and findings must carry evidence."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from analytics import agent  # noqa: E402

FINDINGS = agent.run()


def test_every_rule_evaluates_without_error():
    errored = [f["id"] for f in FINDINGS if f["severity"] == "error"]
    assert not errored, f"rules failed to evaluate: {errored}"


def test_all_rules_are_reported():
    assert len(FINDINGS) == len(agent.RULES)


def test_findings_carry_evidence_and_a_rule():
    for f in FINDINGS:
        if f["severity"] in ("high", "medium", "info"):
            assert f["evidence"], f"{f['id']} has no evidence"
            assert f["rule"] and f["rule"] != "n/a", f"{f['id']} does not state its rule"
            assert f["action"], f"{f['id']} proposes no action"
            assert f["source"], f"{f['id']} does not name its source"


def test_findings_are_sorted_by_severity():
    order = [agent.SEV_ORDER.get(f["severity"], 3) for f in FINDINGS]
    assert order == sorted(order)


def test_observational_finding_states_its_limit():
    link = next(f for f in FINDINGS if f["id"] == "AG-06")
    text = (link["action"] + link["confidence"]).lower()
    assert "observational" in text or "causal" in text


def test_campaign_rule_applies_a_volume_guard():
    """Small-sample campaigns must not be flagged on a noisy ratio."""
    f = next(x for x in FINDINGS if x["id"] == "AG-02")
    if f["severity"] == "clear":
        return
    assert "sessions >=" in f["rule"], "AG-02 lost its volume guard"
