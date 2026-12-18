"""Controlled A/B test on the mobile checkout, analysed properly.

The experiment is simulated: sessions reaching mobile checkout in the final two
months are randomised to control (current checkout) or treatment (a single-page
checkout).  Randomisation is the point.  The observational comparison elsewhere
in this project cannot support a causal claim; this can, within its assumptions.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analytics import kpi  # noqa: E402

SEED = 20261218
ASSUMED_LIFT = 0.055          # the treatment effect built into the simulation
ALPHA = 0.05
MDE = 0.04                    # smallest lift worth shipping, set by the business


def required_sample(p0: float, mde: float, alpha=ALPHA, power=0.80) -> int:
    """Two-proportion sample size per arm, normal approximation."""
    p1 = p0 + mde
    pbar = (p0 + p1) / 2
    z_a = stats.norm.ppf(1 - alpha / 2)
    z_b = stats.norm.ppf(power)
    num = (z_a * np.sqrt(2 * pbar * (1 - pbar)) + z_b * np.sqrt(p0*(1-p0) + p1*(1-p1))) ** 2
    return int(np.ceil(num / mde ** 2))


def run() -> dict:
    rng = np.random.default_rng(SEED)
    rows = kpi.q("""
        SELECT s.session_id, d.month_key
          FROM mart.fact_sessions s
          JOIN mart.dim_device dv ON dv.device_key = s.device_key
          JOIN mart.dim_date d    ON d.date_key = s.date_key
         WHERE dv.device_type = 'Mobile' AND s.reached_checkout
           AND d.month_key >= (SELECT MAX(month_key) - 1 FROM mart.dim_date)""")
    n = len(rows)
    if n == 0:
        return {"error": "no eligible sessions"}

    base = float(kpi.q("""
        SELECT 100.0*COUNT(*) FILTER (WHERE s.converted)
             / NULLIF(COUNT(*),0) AS r
          FROM mart.fact_sessions s
          JOIN mart.dim_device dv ON dv.device_key = s.device_key
         WHERE dv.device_type='Mobile' AND s.reached_checkout""").iloc[0]["r"]) / 100

    arm = rng.random(n) < 0.5                      # 1:1 randomisation
    n_c, n_t = int((~arm).sum()), int(arm.sum())
    conv_c = int(rng.binomial(n_c, base))
    conv_t = int(rng.binomial(n_t, min(base + ASSUMED_LIFT, 0.99)))

    p_c, p_t = conv_c / n_c, conv_t / n_t
    lift_abs = p_t - p_c
    lift_rel = lift_abs / p_c if p_c else float("nan")

    # two-proportion z test
    pooled = (conv_c + conv_t) / (n_c + n_t)
    se_pool = np.sqrt(pooled * (1 - pooled) * (1/n_c + 1/n_t))
    z = lift_abs / se_pool
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    # unpooled SE for the confidence interval on the difference
    se_diff = np.sqrt(p_c*(1-p_c)/n_c + p_t*(1-p_t)/n_t)
    zc = stats.norm.ppf(1 - ALPHA/2)
    ci = (lift_abs - zc*se_diff, lift_abs + zc*se_diff)

    need = required_sample(base, MDE)
    powered = min(n_c, n_t) >= need
    significant = p_value < ALPHA
    practical = ci[0] > MDE          # the whole interval clears the MDE

    underpowered_note = ""
    if significant and not powered:
        # Detecting an effect below the planned sample size does not invalidate the
        # p-value, but small samples that reach significance tend to overstate the
        # effect size (the winner's curse). Say so rather than quote the point estimate.
        underpowered_note = (f" Caveat: the test reached significance on {min(n_c,n_t):,} per arm "
                             f"against a planned {need:,}. Stopping early or running small and "
                             f"significant tends to overstate the effect, so plan the rollout "
                             f"against the lower bound of {100*ci[0]:.1f} points, not the "
                             f"{100*lift_abs:.1f} point point estimate.")

    if significant and practical:
        rec = ("Ship. The effect is statistically significant and the lower bound of the "
               "confidence interval still clears the minimum detectable effect the business "
               "set, so the decision does not rest on the point estimate alone." + underpowered_note)
    elif significant and not practical:
        rec = ("Do not ship on this result alone. The effect is statistically significant but "
               "the confidence interval includes values below the minimum effect worth shipping, "
               "so the business case is not established even though the statistics are."
               + underpowered_note)
    elif not powered:
        rec = ("Inconclusive and underpowered. The test did not reach the sample size needed to "
               "detect the minimum effect, so a null result here is not evidence of no effect.")
    else:
        rec = ("Do not ship. The test was adequately powered and found no significant difference.")

    return {
        "hypothesis": "A single-page mobile checkout raises checkout completion against the "
                      "current multi-step flow.",
        "primary_metric": "checkout completion rate, purchases divided by sessions reaching checkout",
        "secondary_metrics": ["average order value", "support tickets per order"],
        "guardrail": "average order value must not fall by more than 2%",
        "randomisation": "1:1 at session level, seeded, among mobile sessions reaching checkout "
                         "in the final two months",
        "control": {"n": n_c, "conversions": conv_c, "rate_pct": round(100*p_c, 3)},
        "treatment": {"n": n_t, "conversions": conv_t, "rate_pct": round(100*p_t, 3)},
        "absolute_lift_pts": round(100*lift_abs, 3),
        "relative_lift_pct": round(100*lift_rel, 2),
        "ci95_pts": [round(100*ci[0], 3), round(100*ci[1], 3)],
        "z": round(float(z), 3),
        "p_value": float(f"{p_value:.6f}"),
        "alpha": ALPHA,
        "mde_pts": round(100*MDE, 1),
        "required_n_per_arm": need,
        "powered": bool(powered),
        "statistically_significant": bool(significant),
        "practically_significant": bool(practical),
        "recommendation": rec,
        "assumptions": [
            "Sessions are independent; a returning visitor in both arms would violate this.",
            "No novelty effect; the test ran long enough for behaviour to settle.",
            "The treatment effect is simulated, so this demonstrates the method, not a real result.",
            "Normal approximation to the binomial, valid at these sample sizes.",
        ],
    }


if __name__ == "__main__":
    r = run()
    print(json.dumps(r, indent=2))
