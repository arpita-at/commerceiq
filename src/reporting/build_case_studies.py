"""Write the six business case studies plus the experiment write-up.

Every figure is pulled from the warehouse at generation time, so a case study
can never drift from the data it describes.  Nothing is hand-typed.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analytics import ab_test, kpi  # noqa: E402

OUT = ROOT / "case_studies"
OUT.mkdir(exist_ok=True)

HDR = ("> Figures in this document are computed from the warehouse when the file is\n"
       "> generated, not typed by hand. Data is synthetic. Independent portfolio project.\n")


def inr(v):
    v = float(v); a = abs(v); s = "-" if v < 0 else ""
    if a >= 1e7: return f"{s}INR {a/1e7:,.2f} Cr"
    if a >= 1e5: return f"{s}INR {a/1e5:,.2f} L"
    return f"{s}INR {a:,.0f}"


INT_COLS = {"month_key","cohort_month","date_key","sessions","orders","deliveries",
            "conversions","units","units_returned","new_customers","repeated_90d",
            "cohort_size","active_customers","buyers","registered","paid_new_customers",
            "abandoned_checkouts","sessions_at_stage","dropped","step_no","impressions",
            "clicks","n","quantity","on_time","months_since","feedback_count"}


def _cell(col, v, floatfmt):
    """Render one cell. Identifiers and counts are integers; a month key is never
    a thousands-separated decimal."""
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, str):
        return v
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if col in INT_COLS or "month" in col or col.endswith("_key"):
        return f"{int(round(f))}" if ("month" in col or col.endswith("_key")) else f"{int(round(f)):,}"
    return f"{f:,.{floatfmt}f}"


def md_table(df, cols=None, floatfmt=2):
    df = df[cols] if cols else df
    head = "| " + " | ".join(str(c).replace("_", " ") for c in df.columns) + " |"
    sep  = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(_cell(c, r[c], floatfmt) for c in df.columns) + " |"
            for _, r in df.iterrows()]
    return "\n".join([head, sep] + rows)


# ============================================================ 1. campaigns
def cs1():
    roi = kpi.run_file("campaigns/01_campaign_roi_ranking.sql")
    low = kpi.run_file("campaigns/02_high_traffic_low_conversion.sql")
    MIN_S, MIN_SP = 300, 500_000
    flagged = low[(low.flag != "ok") & (low.sessions >= MIN_S) & (low.spend >= MIN_SP)]
    suppressed = len(low[low.flag != "ok"]) - len(flagged)
    spend_all = float(roi.spend.astype(float).sum())
    rev_all = float(roi.attributed_revenue.astype(float).sum())
    blended = rev_all / spend_all
    fspend = float(flagged.spend.astype(float).sum())
    top = roi.head(8)[["campaign_name", "spend", "attributed_revenue", "roas",
                       "cost_per_acquisition"]].copy()
    return f"""# Case study 1 · Campaign optimisation

{HDR}
## Business problem

Marketing spends {inr(spend_all)} across {len(roi)} campaigns. Management can see total
spend and total revenue but cannot say which campaigns earn their budget. The question is
not "which campaign has the most revenue", because the largest campaigns also spend the
most. The question is which campaigns return the least per rupee, and whether moving their
budget would be worth the disruption.

## Hypothesis

A subset of campaigns buys a disproportionate share of sessions relative to the orders
they produce. If so, their budget is being converted into traffic rather than into revenue.

## Data required

`fact_sessions` for session counts by campaign, `fact_orders` for attributed orders and
revenue, `fact_campaign_performance` for daily spend, impressions and clicks.
`sql/campaigns/01_campaign_roi_ranking.sql` and `02_high_traffic_low_conversion.sql`.

## Method

Traffic efficiency is defined as a campaign's share of orders divided by its share of
sessions. A campaign carrying 5% of sessions and producing 5% of orders scores 1.0. Below
1.0 it is consuming more traffic than it converts.

Two decisions matter here.

**ROAS is weighted.** It is total attributed revenue over total spend, not the mean of
per-campaign ROAS. The mean would be dominated by small campaigns where one order swings
the ratio.

**A volume guard is applied.** The first version of this analysis flagged
{len(low[low.flag != 'ok'])} campaigns. Many had fewer than a hundred sessions, where the
efficiency ratio is noise: a single order moves it by half. Requiring at least {MIN_S}
sessions and {inr(MIN_SP)} of spend before a campaign can be called inefficient cut the
list to {len(flagged)} and removed the false positives. {suppressed} campaigns breach the
ratio but fall under the guard; they are reported as suppressed rather than hidden.

## Findings

Blended ROAS across all campaigns is **{blended:.2f}x**.

**{len(flagged)} campaigns of material size convert at under 0.6x their fair share**,
consuming **{inr(fspend)}**, which is **{100*fspend/spend_all:.1f}%** of total spend.

Worst performers:

{md_table(flagged.head(8)[['campaign_name','channel','sessions','conversions','conv_rate_pct','traffic_efficiency','spend']], floatfmt=2)}

Best performers by ROAS:

{md_table(top, floatfmt=2)}

## Recommendation

Reallocate the flagged budget in stages, not in one move. Shift 25% first, hold for a full
purchase cycle, and measure whether the receiving campaigns hold their efficiency at
higher spend.

## Expected impact, and the assumption that makes it fragile

At blended ROAS, {inr(fspend)} of reallocated spend corresponds to roughly
**{inr(fspend * blended)}** of revenue.

**That number assumes the receiving campaigns maintain their current ROAS at a higher
budget, which is the weakest assumption in this analysis.** Paid channels saturate: the
marginal customer costs more than the average one. The staged rollout above exists
precisely to test that assumption rather than to bet on it.

## Limitations

- Attribution is last touch on the converting session. A campaign that introduces a
  customer who later converts through Direct receives no credit here.
- Spend is modelled daily from campaign budget; real platform spend varies more.
- No brand or halo effect is measured. A campaign with poor direct ROAS may still pay for
  itself through assisted conversions this model cannot see.

## Next steps

Build a multi-touch attribution comparison before the second tranche of reallocation, so
the decision is not resting on a single attribution model.
"""


# ============================================================ 2. funnel
def cs2():
    f = kpi.run_file("traffic/01_conversion_funnel.sql")
    d = kpi.run_file("traffic/02_funnel_by_device.sql").sort_values("checkout_completion_pct")
    worst, best = d.iloc[0], d.iloc[-1]
    gap = float(best.checkout_completion_pct) - float(worst.checkout_completion_pct)
    nr = kpi.run_file("traffic/03_new_vs_returning.sql")
    new_cv = float(nr[nr.visitor_type == "New"].conv_pct.astype(float).mean())
    ret_cv = float(nr[nr.visitor_type == "Returning"].conv_pct.astype(float).mean())
    return f"""# Case study 2 · Customer funnel drop-off

{HDR}
## Business problem

Session conversion is {float(f.cumulative_pct.iloc[4]):.2f}%. Leadership wants it higher
and the default proposal is to buy more traffic. Before spending on traffic, it is worth
knowing whether the problem is traffic at all.

## Hypothesis

The funnel has one dominant bottleneck rather than uniform leakage, and it can be
localised to a step, a device or a channel.

## Data required

`fact_sessions` funnel flags, `dim_device`, `dim_channel`.
`sql/traffic/01_conversion_funnel.sql` and `02_funnel_by_device.sql`.

## Method

Each funnel stage is conditional on the one before it, so the step rate is what matters,
not the cumulative rate. A stage converting at 40% is worth more attention than one at 90%
even if the 90% stage sits earlier and has more absolute volume behind it.

## Findings

Overall funnel:

{md_table(f[['stage','sessions_at_stage','step_conversion_pct','step_dropoff_pct','cumulative_pct']])}

By device:

{md_table(d[['device_type','sessions','product_view_pct','cart_pct','checkout_pct','checkout_completion_pct','abandoned_checkouts']])}

**The bottleneck is mobile checkout completion.** Every device browses, adds to cart and
reaches checkout at a near identical rate. The funnel only diverges at the final step,
where {worst.device_type} completes at **{float(worst.checkout_completion_pct):.1f}%**
against {best.device_type} at **{float(best.checkout_completion_pct):.1f}%**, a gap of
**{gap:.1f} points**. {int(worst.abandoned_checkouts):,} {worst.device_type.lower()}
checkouts were abandoned.

That the earlier steps match is the important part. If mobile traffic were simply lower
intent, the gap would appear at product view or add to cart. It does not. The difference
emerges only once a user with demonstrated intent tries to pay.

Returning visitors convert at {ret_cv:.2f}% against {new_cv:.2f}% for new visitors, a
{ret_cv/new_cv:.1f}x difference, so the retention programme is worth more per rupee than
incremental acquisition at the margin.

## Recommendation

Instrument the mobile checkout and session-replay the abandonment step before changing
anything. Do not redesign on this number alone: it tells you where the problem is, not
what it is.

Then run a controlled test. Case study 7 is that test.

## Expected impact

Closing half the gap on {worst.device_type} would convert roughly
**{int(float(worst.abandoned_checkouts) * (gap/100) / 2):,} additional orders** at current
traffic, with no increase in acquisition spend.

## Limitations

- Device is inferred at session level; a user who browses on mobile and buys on desktop
  appears as two sessions, which overstates mobile abandonment.
- The funnel is session-scoped, so a multi-session purchase journey is not tracked.

## Next steps

Segment the mobile abandonment by payment method and order value before designing the fix.
"""


# ============================================================ 3. growth
def cs3():
    d = kpi.run_file("executive/02_revenue_growth_decomposition.sql")
    c = kpi.run_file("executive/03_category_contribution.sql")
    vol = int((d.primary_driver == "volume-led").sum())
    aov = len(d) - vol
    worst = d.loc[d.revenue_delta.astype(float).idxmin()]
    best = d.loc[d.revenue_delta.astype(float).idxmax()]
    return f"""# Case study 3 · Revenue growth decomposition

{HDR}
## Business problem

Revenue moves every month and the monthly review spends its time arguing about why.
Without a decomposition, the explanation defaults to whoever speaks most confidently.

## Hypothesis

Each month's revenue movement can be split cleanly into a volume component and a basket
component, and the split points at a different owner in each case.

## Method

A volume and rate bridge. The volume effect holds average order value at the prior month
and flexes order count. The AOV effect holds order count at the current month and flexes
average order value.

```
volume_effect = (orders_now - orders_prior) x aov_prior
aov_effect    = orders_now x (aov_now - aov_prior)
```

The two sum exactly to the revenue delta. That identity is asserted in the test suite
(`test_growth_decomposition_bridge_closes`), so a bridge that stops closing fails CI
rather than quietly misleading a review.

## Findings

{md_table(d[['month_key','prior_revenue','current_revenue','revenue_delta','volume_effect','aov_effect','primary_driver']], floatfmt=0)}

Across {len(d)} month-on-month movements, **{aov} were AOV-led and {vol} volume-led**.
This business moves on basket size more than on traffic.

The largest decline was {int(worst.month_key)} at {inr(worst.revenue_delta)}, driven
primarily by the {worst.primary_driver.replace('-led','')} component. The largest increase
was {int(best.month_key)} at {inr(best.revenue_delta)}.

Category mix explains part of it:

{md_table(c[['category','net_revenue','revenue_share_pct','profit_share_pct','share_gap_pts','margin_pct']])}

## Recommendation

Route each month's variance to the owner the decomposition implies. A volume-led decline
belongs to demand generation. An AOV-led decline belongs to category, pricing and
discounting. The current monthly review does not make that distinction and so produces
actions aimed at the wrong lever.

## Limitations

- The bridge is two-factor. It does not isolate mix within AOV, so a shift toward a
  cheaper category and a price cut look the same.
- Month boundaries are arbitrary relative to purchase cycles in a B2B context.

## Next steps

Extend to a three-factor bridge separating category mix from price within the AOV effect.
"""


# ============================================================ 4. retention
def cs4():
    co = kpi.run_file("customers/01_cohort_retention.sql")
    rep = kpi.run_file("customers/04_repeat_purchase_rate.sql")
    seg = kpi.run_file("customers/03_segment_profitability.sql")
    m1 = co[co.months_since == 1]
    return f"""# Case study 4 · Customer retention

{HDR}
## Business problem

Acquisition cost is rising (case study 5). When acquisition gets more expensive, retention
stops being a nice-to-have and becomes the thing that determines whether the unit
economics work at all.

## Hypothesis

Repeat purchase behaviour differs materially by acquisition cohort and by customer
segment, and the difference is large enough to target.

## Method

Cohorts are defined by the month of a customer's first completed order. Retention is the
share of that cohort placing an order in each subsequent month. A separate 90-day repeat
measure is used for cohort comparison because it is the same window for every cohort,
unlike "repeated ever", which flatters older cohorts simply by giving them more time.

## Findings

90-day repeat rate by cohort:

{md_table(rep[['cohort_month','new_customers','repeated_90d','repeat_90d_pct','avg_days_to_second_order']])}

Month-one retention by cohort:

{md_table(m1[['cohort_month','cohort_size','active_customers','retention_pct']])}

By segment:

{md_table(seg[['segment','buyers','orders_per_buyer','avg_order_value','revenue_per_customer','margin_pct']])}

The later cohorts have had less time to repeat, so their "repeated ever" figures are
structurally lower. The 90-day measure is the one to read across cohorts, and the final
one or two cohorts should be treated as incomplete rather than as a decline.

## Recommendation

Target the segments with the highest revenue per customer and the lowest orders per buyer
first: those are customers who buy large and buy rarely, where a single additional order
is worth the most.

## Limitations

- Cohorts near the end of the window are incomplete and will mature upward.
- Retention here is transactional only. It cannot distinguish a lapsed customer from one
  on a long natural reorder cycle, which in B2B can be quarterly.
- No contractual or subscription behaviour is modelled.

## Next steps

Build a reorder-cycle model per category so lapse can be defined relative to the expected
cycle rather than a fixed 90 days.
"""


# ============================================================ 5. CAC
def cs5():
    cac = kpi.run_file("campaigns/03_cac_trend.sql").dropna(subset=["cac"])
    ch = kpi.run_file("campaigns/04_channel_performance.sql")
    first, last = float(cac.iloc[0].cac), float(cac.iloc[-1].cac)
    aov_f, aov_l = float(cac.iloc[0].avg_order_value), float(cac.iloc[-1].avg_order_value)
    return f"""# Case study 5 · Rising acquisition cost

{HDR}
## Business problem

Marketing spend is growing. Whether that is a problem depends entirely on whether the cost
of acquiring a customer is growing faster than what that customer is worth.

## Method

CAC is paid spend in the month divided by first orders attributed to a paid campaign in
that month. Organic acquisitions are deliberately excluded from the denominator. Including
them is the most common way this metric gets flattered: organic volume makes paid
acquisition look cheap.

The test suite asserts that the paid denominator is a strict subset of all new customers
(`test_cac_denominator_excludes_organic`), so this cannot silently regress.

## Findings

{md_table(cac[['month_key','paid_spend','paid_new_customers','cac','avg_order_value','cac_to_aov','cac_3m_rolling']], floatfmt=2)}

CAC moved from **{inr(first)}** to **{inr(last)}**, a change of
**{100*(last-first)/first:+.1f}%**. Over the same period average order value moved
{100*(aov_l-aov_f)/aov_f:+.1f}%.

Channel economics, which is where a blended number hides the real story:

{md_table(ch[['channel_name','sessions','session_conv_pct','net_revenue','revenue_per_session','margin_pct']])}

## Recommendation

Do not react to the blended number. A blended CAC rise has two very different causes: every
channel getting more expensive, or the mix shifting toward an expensive channel. The fix
differs completely. Split CAC by channel before any budget decision.

## Limitations

- Monthly attribution of spend to acquisition assumes customers convert in the month they
  are acquired, which compresses longer B2B consideration cycles.
- Does not account for lifetime value, so payback cannot be computed from this alone.

## Next steps

Pair CAC with cohort LTV from case study 4 to compute payback period by channel.
"""


# ============================================================ 6. operations
def cs6():
    dp = kpi.run_file("operations/01_delivery_performance.sql")
    link = kpi.run_file("operations/02_delivery_csat_repeat_link.sql")
    ret = kpi.run_file("operations/03_returns_and_cancellations.sql")
    late = link[link.delivery_outcome == "Late"].iloc[0]
    ok = link[link.delivery_outcome == "On time"].iloc[0]
    byreg = dp.groupby("region").apply(
        lambda g: 100*g.on_time.sum()/g.deliveries.sum()).sort_values()
    worst = byreg.index[0]
    return f"""# Case study 6 · Customer experience and operations

{HDR}
## Business problem

Delivery performance has degraded in one region. The proposal on the table is a logistics
investment justified on the grounds that late delivery causes churn. That justification
needs testing before it is funded.

## Hypothesis

Late delivery is associated with lower satisfaction and lower repeat purchase. The size of
each effect determines whether the business case holds.

## Findings

On-time delivery by region and month:

{md_table(dp.pivot_table(index="month_key", columns="region", values="on_time_pct",
                         aggfunc="max").round(1).reset_index(), floatfmt=1)}

*On-time percentage by region and month.*

**{worst}** is the weakest region at **{float(byreg.iloc[0]):.1f}%** on time across the
period, against **{float(byreg.iloc[1:].mean()):.1f}%** for the others.

Delivery outcome against customer response:

{md_table(link)}

Late deliveries score **{float(late.avg_csat):.2f}** CSAT against
**{float(ok.avg_csat):.2f}** on time, and raise support tickets at
**{float(late.support_ticket_pct):.1f}%** against **{float(ok.support_ticket_pct):.1f}%**.

**The 90-day repeat rate differs by only {float(ok.repeat_90d_pct)-float(late.repeat_90d_pct):.1f} points**
({float(late.repeat_90d_pct):.1f}% against {float(ok.repeat_90d_pct):.1f}%).

Returns by category:

{md_table(ret[['category','units','units_returned','unit_return_rate_pct','value_return_rate_pct','return_adjusted_margin_pct']])}

## The honest conclusion

**This is observational, not causal, and the distinction changes the recommendation.**

Late deliveries are not randomly assigned. They concentrate in specific regions and months
that differ from the rest of the business in other ways: customer mix, order profile,
carrier availability. Any of those could drive both the lateness and the repeat behaviour.

What the data supports: late delivery has a large, immediate and unambiguous effect on how
customers feel, worth {float(ok.avg_csat)-float(late.avg_csat):.2f} CSAT points and a
{float(late.support_ticket_pct)/float(ok.support_ticket_pct):.1f}x increase in support
contact, which carries a real and measurable cost to serve.

What the data does not support: a claim that fixing delivery recovers a large amount of
retained revenue. The measured repeat gap is small.

## Recommendation

Fund the {worst} fix on the service level breach and the support cost, both of which are
directly measured here. Do not fund it on a churn argument this analysis cannot support.
{inr(late.revenue)} of revenue sits on late deliveries, which sizes the exposure, but
exposure is not the same as revenue at risk.

## Next steps

Run a controlled test: upgrade carrier service on a random subset of {worst} orders and
measure repeat purchase against a holdout. That converts the association into an estimate
a business case can rest on.
"""


# ============================================================ 7. experiment
def cs7():
    r = ab_test.run()
    c, t = r["control"], r["treatment"]
    return f"""# Case study 7 · Mobile checkout experiment

{HDR}
## Why an experiment

Case study 2 localised the conversion bottleneck to mobile checkout. Case study 6 showed
the limit of observational evidence. This is the controlled test that case study 2 called
for, and it is the only analysis in this project that can support a causal claim.

## Design

| | |
|---|---|
| Hypothesis | {r['hypothesis']} |
| Primary metric | {r['primary_metric']} |
| Secondary metrics | {', '.join(r['secondary_metrics'])} |
| Guardrail | {r['guardrail']} |
| Randomisation | {r['randomisation']} |
| Significance level | {r['alpha']} |
| Minimum detectable effect | {r['mde_pts']} percentage points |
| Required sample per arm | {r['required_n_per_arm']:,} |

The minimum detectable effect is set by the business, not by the statistics. It is the
smallest improvement that would justify the engineering cost of shipping the change. Fixing
it in advance is what stops a statistically significant but commercially irrelevant result
from being presented as a win.

## Result

| Arm | n | Conversions | Rate |
|---|---|---|---|
| Control | {c['n']:,} | {c['conversions']:,} | {c['rate_pct']:.2f}% |
| Treatment | {t['n']:,} | {t['conversions']:,} | {t['rate_pct']:.2f}% |

- Absolute lift: **{r['absolute_lift_pts']:.2f} percentage points**
- Relative lift: **{r['relative_lift_pct']:.1f}%**
- 95% confidence interval: **{r['ci95_pts'][0]:.2f} to {r['ci95_pts'][1]:.2f}** points
- z = {r['z']}, p = {r['p_value']:.6f}
- Statistically significant: **{r['statistically_significant']}**
- Practically significant (whole interval clears the MDE): **{r['practically_significant']}**
- Reached planned sample: **{r['powered']}**

## Recommendation

{r['recommendation']}

## Why the confidence interval matters more than the point estimate

The point estimate is the single most likely value, but a rollout plan built on it is a
plan with no margin. The lower bound is the pessimistic case the business case should
survive. Where a test reaches significance below its planned sample size, the point
estimate is additionally subject to the winner's curse: among underpowered tests, the ones
that reach significance are disproportionately those where noise happened to favour the
treatment. Planning against the lower bound handles both problems at once.

## Assumptions

{chr(10).join('- ' + a for a in r['assumptions'])}

## Limitations

- Session-level randomisation, so a returning user can appear in both arms. User-level
  randomisation would be cleaner and is the standard fix.
- One primary metric and a short window; no long-run effect on repeat purchase is measured.
- The treatment effect is simulated. This demonstrates the method and the reasoning, not a
  real product result.
"""


if __name__ == "__main__":
    files = {
        "01_campaign_optimisation.md": cs1,
        "02_funnel_dropoff.md": cs2,
        "03_revenue_decomposition.md": cs3,
        "04_customer_retention.md": cs4,
        "05_acquisition_cost.md": cs5,
        "06_experience_and_operations.md": cs6,
        "07_mobile_checkout_experiment.md": cs7,
    }
    for name, fn in files.items():
        (OUT / name).write_text(fn())
        print(f"{name:42s} {len((OUT/name).read_text().splitlines()):>4} lines")
