"""CommerceIQ analyst agent.

A deterministic rule engine that reads the warehouse and emits ranked findings.

The contract, which is the same one used across the rest of my agent work:

  1. Rules decide.  Every finding is produced by an explicit, inspectable rule
     with a stated threshold.  No model decides whether something is a problem.
  2. No finding without evidence.  Each one carries the computed numbers it
     rests on and names the SQL file that produced them.
  3. Nothing acts by itself.  The agent proposes; a human approves.  There is
     no write path from this module to anything.
  4. Missing evidence is reported as missing, never guessed.
  5. Confidence is stated, and it is lower when the sample is small or when the
     relationship is observational rather than causal.

Severity is assigned from measured magnitude, not from tone.
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analytics import kpi   # noqa: E402

RULES: list[dict] = []


def rule(rid, title, category, source):
    def deco(fn):
        RULES.append({"id": rid, "title": title, "category": category,
                      "source": source, "fn": fn})
        return fn
    return deco


def _inr(v):
    a = abs(v)
    s = "-" if v < 0 else ""
    if a >= 1e7: return f"{s}INR {a/1e7:,.2f} Cr"
    if a >= 1e5: return f"{s}INR {a/1e5:,.2f} L"
    return f"{s}INR {a:,.0f}"


# --------------------------------------------------------------------- rules
@rule("AG-01", "Checkout completion gap between devices",
      "Conversion", "sql/traffic/02_funnel_by_device.sql")
def r_device(ctx):
    d = ctx["funnel_device"].sort_values("checkout_completion_pct")
    worst, best = d.iloc[0], d.iloc[-1]
    gap = best.checkout_completion_pct - worst.checkout_completion_pct
    if gap < 10:
        return None
    # the gap only matters if earlier funnel steps are comparable
    earlier = abs(best.checkout_pct - worst.checkout_pct)
    isolated = earlier < 3
    return {
        "severity": "high" if gap >= 25 else "medium",
        "headline": f"{worst.device_type} completes checkout at "
                    f"{worst.checkout_completion_pct:.1f}% against "
                    f"{best.device_type} at {best.checkout_completion_pct:.1f}%",
        "evidence": [
            f"Reach-checkout rate is comparable across devices "
            f"({', '.join(f'{r.device_type} {r.checkout_pct:.1f}%' for r in d.itertuples())}), "
            f"so the difference appears only at the final step."
            if isolated else
            f"Earlier funnel steps also differ by {earlier:.1f} points, so the gap is "
            f"not isolated to checkout.",
            f"{int(worst.abandoned_checkouts):,} {worst.device_type.lower()} checkouts were abandoned.",
            f"{worst.device_type} carries {int(worst.sessions):,} sessions, "
            f"{100*worst.sessions/d.sessions.sum():.1f}% of all traffic.",
        ],
        "rule": f"checkout completion gap >= 10 points between best and worst device "
                f"(observed {gap:.1f})",
        "confidence": "high" if isolated else "medium",
        "impact": f"Closing half the gap on {worst.device_type} would convert roughly "
                  f"{int(worst.abandoned_checkouts * (gap/100) / 2):,} more orders at current traffic.",
        "action": f"Instrument the {worst.device_type.lower()} checkout and session-replay the "
                  f"abandonment step before changing anything. Do not redesign on this number alone.",
    }


@rule("AG-02", "Campaigns buying traffic that does not convert",
      "Marketing efficiency", "sql/campaigns/02_high_traffic_low_conversion.sql")
def r_lowconv(ctx):
    low = ctx["campaign_lowconv"]
    # Volume guard. traffic_efficiency over a handful of sessions is noise, not
    # signal: one order either way swings it. Require a session base and a
    # spend base before a campaign can be called inefficient.
    MIN_SESSIONS, MIN_SPEND = 300, 500_000
    flagged = low[(low["flag"] != "ok")
                  & (low["sessions"] >= MIN_SESSIONS)
                  & (low["spend"] >= MIN_SPEND)]
    if flagged.empty:
        return None
    spend = float(flagged["spend"].sum())
    total_spend = float(low["spend"].sum())
    roi = ctx["roas_blended"]
    return {
        "severity": "high" if spend / total_spend > 0.15 else "medium",
        "headline": f"{len(flagged)} campaigns of material size convert traffic at under 0.6x "
                    f"their fair share, consuming {_inr(spend)}",
        "evidence": [
            f"Flagged campaigns hold {100*spend/total_spend:.1f}% of total spend.",
            f"{len(low[low['flag']!='ok']) - len(flagged)} further campaigns breach the ratio but "
            f"fall under the volume guard ({MIN_SESSIONS} sessions, {_inr(MIN_SPEND)} spend) and "
            f"are not reported.",
            f"Worst performer: {flagged.iloc[0]['campaign_name']} at "
            f"{flagged.iloc[0]['conv_rate_pct']:.2f}% conversion and "
            f"{_inr(float(flagged.iloc[0]['spend_per_conversion']))} per order.",
            f"Blended ROAS across all campaigns is {roi:.2f}x.",
        ],
        "rule": f"traffic_efficiency < 0.6 AND sessions >= {MIN_SESSIONS} AND spend >= "
                f"{MIN_SPEND:,}; the volume guard stops small samples being called inefficient",
        "confidence": "medium",
        "impact": f"Reallocating the flagged spend at blended ROAS would be worth about "
                  f"{_inr(spend * roi)} of revenue. That assumes receiving campaigns hold "
                  f"efficiency at higher spend, which is the weak point of the estimate.",
        "action": "Stage the reallocation: move 25% of the flagged budget first and measure, "
                  "rather than shifting it all at once.",
    }


@rule("AG-03", "Customer acquisition cost trend",
      "Marketing efficiency", "sql/campaigns/03_cac_trend.sql")
def r_cac(ctx):
    c = ctx["cac"].dropna(subset=["cac"])
    if len(c) < 4:
        return None
    first, last = float(c.iloc[0]["cac"]), float(c.iloc[-1]["cac"])
    change = 100 * (last - first) / first
    if change < 15:
        return None
    aov_first, aov_last = float(c.iloc[0]["avg_order_value"]), float(c.iloc[-1]["avg_order_value"])
    aov_change = 100 * (aov_last - aov_first) / aov_first
    return {
        "severity": "high" if change > 40 and change > aov_change + 20 else "medium",
        "headline": f"Acquisition cost rose {change:.0f}% across the period while "
                    f"average order value moved {aov_change:+.0f}%",
        "evidence": [
            f"CAC moved from {_inr(first)} to {_inr(last)}.",
            f"CAC to AOV ratio moved from {float(c.iloc[0]['cac_to_aov']):.3f} to "
            f"{float(c.iloc[-1]['cac_to_aov']):.3f}.",
            "Denominator counts only first orders attributed to a paid campaign, so organic "
            "acquisition does not flatter the figure.",
        ],
        "rule": "CAC increase >= 15% between first and last month of the period",
        "confidence": "high",
        "impact": "Payback period lengthens whenever CAC outruns AOV. At the current ratio each "
                  "acquired customer needs proportionally more repeat volume to break even.",
        "action": "Split CAC by channel before reacting. A blended rise can be a mix shift toward "
                  "an expensive channel rather than every channel getting worse.",
    }


@rule("AG-04", "Margin dilution by category",
      "Commercial", "sql/executive/03_category_contribution.sql")
def r_margin(ctx):
    cat = ctx["category"]
    bad = cat[cat["share_gap_pts"] < -3].sort_values("share_gap_pts")
    if bad.empty:
        return None
    worst = bad.iloc[0]
    return {
        "severity": "high" if float(worst["share_gap_pts"]) < -15 else "medium",
        "headline": f"{worst['category']} takes {float(worst['revenue_share_pct']):.1f}% of revenue "
                    f"but only {float(worst['profit_share_pct']):.1f}% of profit",
        "evidence": [
            f"Gap of {float(worst['share_gap_pts']):.1f} points, at a category margin of "
            f"{float(worst['margin_pct']):.1f}%.",
            f"{len(bad)} categories diverge by more than 3 points: "
            + ", ".join(f"{r['category']} ({float(r['share_gap_pts']):.1f})" for _, r in bad.iterrows()),
            f"Blended margin across all categories is "
            f"{100*cat['gross_profit'].sum()/cat['net_revenue'].sum():.1f}%.",
        ],
        "rule": "profit share minus revenue share < -3 percentage points",
        "confidence": "high",
        "impact": "Growth in this category raises revenue and lowers blended margin at the same "
                  "time, so a revenue target met through it will miss the profit target.",
        "action": "Review list price and discount depth on this category before setting next "
                  "period's growth target.",
    }


@rule("AG-05", "Regional delivery performance below service level",
      "Operations", "sql/operations/01_delivery_performance.sql")
def r_delivery(ctx):
    dp = ctx["delivery"]
    recent = dp.sort_values("month_key").groupby("region").tail(3)
    agg = recent.groupby("region", as_index=False).apply(
        lambda g: g.assign(ot=100 * g["on_time"].sum() / g["deliveries"].sum())).reset_index(drop=True)
    byreg = (recent.groupby("region")
                   .apply(lambda g: 100 * g["on_time"].sum() / g["deliveries"].sum())
                   .sort_values())
    worst_region, worst_rate = byreg.index[0], float(byreg.iloc[0])
    if worst_rate >= 85:
        return None
    hist = dp[dp.region == worst_region].sort_values("month_key")
    early = float(hist.head(3)["on_time"].sum() / hist.head(3)["deliveries"].sum() * 100)
    return {
        "severity": "high" if worst_rate < 70 else "medium",
        "headline": f"{worst_region} on-time delivery is {worst_rate:.1f}% over the last three "
                    f"months, below the 85% service level",
        "evidence": [
            f"The same region ran at {early:.1f}% in the first three months, a deterioration of "
            f"{early - worst_rate:.1f} points.",
            f"All other regions average "
            f"{float(byreg.iloc[1:].mean()):.1f}% over the same window.",
            f"{int(recent[recent.region==worst_region]['deliveries'].sum()):,} deliveries affected "
            f"in the window.",
        ],
        "rule": "trailing three-month on-time rate < 85% service level",
        "confidence": "high",
        "action": f"Escalate the {worst_region} lane to operations with the carrier mix for that "
                  f"region. This is a service level breach, not a trend to monitor.",
        "impact": "Late delivery is strongly associated with lower satisfaction. See finding AG-06 "
                  "for what it is and is not associated with.",
    }


@rule("AG-06", "Delivery, satisfaction and repeat buying",
      "Operations", "sql/operations/02_delivery_csat_repeat_link.sql")
def r_link(ctx):
    link = ctx["delivery_link"]
    late = link[link.delivery_outcome == "Late"].iloc[0]
    ok = link[link.delivery_outcome == "On time"].iloc[0]
    csat_gap = float(ok.avg_csat) - float(late.avg_csat)
    rep_gap = float(ok.repeat_90d_pct) - float(late.repeat_90d_pct)
    return {
        "severity": "info",
        "headline": f"Late delivery costs {csat_gap:.2f} CSAT points but only "
                    f"{rep_gap:.1f} points of 90-day repeat rate",
        "evidence": [
            f"CSAT {float(late.avg_csat):.2f} late against {float(ok.avg_csat):.2f} on time.",
            f"Support tickets {float(late.support_ticket_pct):.1f}% against "
            f"{float(ok.support_ticket_pct):.1f}%.",
            f"Repeat within 90 days {float(late.repeat_90d_pct):.1f}% against "
            f"{float(ok.repeat_90d_pct):.1f}%.",
            f"{_inr(float(late.revenue))} of revenue sits on late deliveries.",
        ],
        "rule": "always reported; comparison of outcomes, no threshold",
        "confidence": "low for any causal reading",
        "impact": "The satisfaction effect is large and immediate. The retention effect, as measured "
                  "here, is small.",
        "action": "Treat this as observational. Late deliveries are not randomly assigned; they "
                  "cluster in specific regions and months that differ in other ways. Size the "
                  "exposure, then run a controlled test before funding a logistics programme on a "
                  "churn argument.",
    }


@rule("AG-07", "Initiatives off plan", "Governance", "dashboard initiative tracker")
def r_init(ctx):
    init = ctx["initiatives"].copy()
    init["att"] = 100 * init["actual_value"] / init["target_value"]
    red = init[init["att"] < 80].sort_values("att")
    if red.empty:
        return None
    return {
        "severity": "high" if len(red) >= 3 else "medium",
        "headline": f"{len(red)} of {len(init)} initiatives are below 80% of target",
        "evidence": [f"{r['initiative_id']} {r['initiative_name']}: {r['att']:.0f}% of target, "
                     f"{100*r['budget_spent']/r['budget_allocated']:.0f}% of budget spent"
                     for _, r in red.iterrows()],
        "rule": "cumulative attainment < 80% of cumulative target (the Red band)",
        "confidence": "high",
        "impact": f"{_inr(float(red['budget_spent'].sum()))} has been spent against these "
                  f"initiatives so far.",
        "action": "Each needs an owner decision at the next review: re-plan, re-fund or stop. "
                  "Spending continues regardless of attainment until someone decides.",
    }


@rule("AG-08", "Plan attainment", "Governance", "annual operating plan")
def r_plan(ctx):
    h, p = ctx["headline"], ctx["plan"]
    rev_att = 100 * h["net_revenue"] / p["net_revenue_inr"]
    ord_att = 100 * h["orders"] / p["orders"]
    spend_att = 100 * h["marketing_spend"] / p["marketing_spend_inr"]
    if rev_att >= 100:
        return None
    return {
        "severity": "medium" if rev_att >= 90 else "high",
        "headline": f"Net revenue is at {rev_att:.1f}% of the annual plan",
        "evidence": [
            f"Revenue {_inr(h['net_revenue'])} against plan {_inr(p['net_revenue_inr'])}.",
            f"Orders at {ord_att:.1f}% of plan, so the shortfall is "
            + ("order driven" if ord_att < rev_att else "basket driven") + ".",
            f"Marketing spend at {spend_att:.1f}% of plan.",
        ],
        "rule": "net revenue attainment < 100% of annual operating plan",
        "confidence": "high",
        "impact": f"Gap to plan is {_inr(p['net_revenue_inr'] - h['net_revenue'])}.",
        "action": "Compare the order and basket attainment above before choosing between a "
                  "demand lever and a pricing lever.",
    }


# ------------------------------------------------------------------- runner
SEV_ORDER = {"high": 0, "medium": 1, "info": 2}


def run() -> list[dict]:
    ctx = {
        "funnel_device": kpi.run_file("traffic/02_funnel_by_device.sql"),
        "campaign_lowconv": kpi.run_file("campaigns/02_high_traffic_low_conversion.sql"),
        "cac": kpi.run_file("campaigns/03_cac_trend.sql"),
        "category": kpi.run_file("executive/03_category_contribution.sql"),
        "delivery": kpi.run_file("operations/01_delivery_performance.sql"),
        "delivery_link": kpi.run_file("operations/02_delivery_csat_repeat_link.sql"),
        "headline": kpi.executive_summary({}),
    }
    roi = kpi.run_file("campaigns/01_campaign_roi_ranking.sql")
    ctx["roas_blended"] = float(roi["attributed_revenue"].sum() / roi["spend"].sum())
    ctx["initiatives"] = kpi.q("""
        SELECT i.initiative_id, i.initiative_name,
               SUM(f.target_value) target_value, SUM(f.actual_value) actual_value,
               SUM(f.budget_allocated) budget_allocated, SUM(f.budget_spent) budget_spent
          FROM mart.dim_business_initiative i
          JOIN mart.fact_initiative_performance f ON f.initiative_key=i.initiative_key
         GROUP BY 1,2 ORDER BY 1""")
    sys.path.insert(0, str(ROOT / "src"))
    from generator import config as GC
    ctx["plan"] = GC.PLAN

    out = []
    for r in RULES:
        try:
            res = r["fn"](ctx)
        except Exception as e:                      # a rule that cannot run says so
            out.append({"id": r["id"], "title": r["title"], "category": r["category"],
                        "severity": "error", "headline": "Rule could not be evaluated",
                        "evidence": [f"{type(e).__name__}: {e}"], "rule": "n/a",
                        "confidence": "n/a", "impact": "", "action":
                        "Investigate the rule or its source query.", "source": r["source"]})
            continue
        if res is None:
            out.append({"id": r["id"], "title": r["title"], "category": r["category"],
                        "severity": "clear", "headline": "No issue detected by this rule",
                        "evidence": [], "rule": "threshold not breached", "confidence": "high",
                        "impact": "", "action": "None required.", "source": r["source"]})
            continue
        res.update({"id": r["id"], "title": r["title"], "category": r["category"],
                    "source": r["source"]})
        out.append(res)
    out.sort(key=lambda x: SEV_ORDER.get(x["severity"], 3))
    return out


if __name__ == "__main__":
    for f in run():
        print(f"[{f['severity'].upper():7s}] {f['id']} {f['title']}")
        print(f"          {f['headline']}")
