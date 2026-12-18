"""The experiment: arithmetic, and that the write-up states its limits."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from analytics import ab_test  # noqa: E402

R = ab_test.run()


def test_arms_are_balanced():
    n_c, n_t = R["control"]["n"], R["treatment"]["n"]
    assert abs(n_c - n_t) / (n_c + n_t) < 0.05, "randomisation is badly unbalanced"


def test_lift_matches_the_arm_rates():
    expected = R["treatment"]["rate_pct"] - R["control"]["rate_pct"]
    assert abs(R["absolute_lift_pts"] - expected) < 0.01


def test_confidence_interval_contains_the_point_estimate():
    lo, hi = R["ci95_pts"]
    assert lo <= R["absolute_lift_pts"] <= hi


def test_p_value_is_a_probability():
    assert 0.0 <= R["p_value"] <= 1.0


def test_sample_size_calculation_is_sane():
    assert R["required_n_per_arm"] > 100


def test_underpowered_result_is_disclosed():
    """If the test is significant but under the planned sample, the write-up must say so
    rather than quoting the point estimate as settled."""
    if R["statistically_significant"] and not R["powered"]:
        assert "caveat" in R["recommendation"].lower()


def test_assumptions_are_stated():
    assert len(R["assumptions"]) >= 3
