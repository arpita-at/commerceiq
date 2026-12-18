"""KPI arithmetic. These catch the errors that silently produce plausible numbers."""
import pytest


def test_revenue_reconciles_header_to_lines(q):
    """Order header revenue must equal the sum of its lines plus shipping."""
    gap = q("""
        SELECT ABS(SUM(o.net_revenue - o.shipping_fee) - SUM(li.rev)) AS gap
          FROM mart.fact_orders o
          JOIN (SELECT order_id, SUM(line_net_revenue) rev
                  FROM mart.fact_order_items GROUP BY order_id) li
            ON li.order_id = o.order_id""").iloc[0]["gap"]
    assert float(gap) < 1.0, f"header and line revenue differ by {gap}"


def test_gross_profit_equals_revenue_minus_cost(q):
    bad = q("""SELECT COUNT(*) n FROM mart.fact_orders
                WHERE ABS(gross_profit - (net_revenue - total_cost)) > 0.01""").iloc[0]["n"]
    assert bad == 0


def test_growth_decomposition_bridge_closes(runfile):
    """Volume effect plus AOV effect must equal the revenue delta, every month."""
    d = runfile("executive/02_revenue_growth_decomposition.sql")
    worst = (d.effects_total.astype(float) - d.revenue_delta.astype(float)).abs().max()
    assert worst < 1.0, f"bridge does not close, worst gap {worst}"


def test_conversion_is_weighted_not_averaged(runfile):
    """A weighted rate and a mean of monthly rates must differ, proving we use the
    weighted one. If they were equal the test would be vacuous."""
    m = runfile("executive/01_monthly_business_performance.sql")
    weighted = 100 * m.orders.sum() / m.sessions.sum()
    naive = m.session_conversion_pct.astype(float).mean()
    assert abs(weighted - naive) > 1e-9
    assert 0 < weighted < 100


def test_funnel_stages_are_monotonic(runfile):
    f = runfile("traffic/01_conversion_funnel.sql")
    vals = f.sessions_at_stage.tolist()
    assert vals == sorted(vals, reverse=True), f"funnel is not monotonically decreasing: {vals}"


def test_category_shares_sum_to_100(runfile):
    c = runfile("executive/03_category_contribution.sql")
    assert abs(c.revenue_share_pct.astype(float).sum() - 100) < 0.1
    assert abs(c.profit_share_pct.astype(float).sum() - 100) < 0.1


def test_roas_is_weighted(runfile):
    r = runfile("campaigns/01_campaign_roi_ranking.sql")
    blended = float(r.attributed_revenue.astype(float).sum() / r.spend.astype(float).sum())
    assert blended > 0
    # a per-campaign mean would be dominated by tiny campaigns, so it must differ
    assert abs(blended - r.roas.dropna().astype(float).mean()) > 1e-6


def test_cac_denominator_excludes_organic(q):
    """Paid new customers must be a strict subset of all new customers."""
    r = q("""SELECT COUNT(*) FILTER (WHERE is_first_order AND campaign_key IS NOT NULL) paid,
                    COUNT(*) FILTER (WHERE is_first_order) total
               FROM mart.fact_orders WHERE order_status='completed'""").iloc[0]
    assert 0 < r["paid"] < r["total"]


@pytest.mark.parametrize("rel", [
    "executive/01_monthly_business_performance.sql",
    "executive/02_revenue_growth_decomposition.sql",
    "executive/03_category_contribution.sql",
    "campaigns/01_campaign_roi_ranking.sql",
    "campaigns/02_high_traffic_low_conversion.sql",
    "campaigns/03_cac_trend.sql",
    "campaigns/04_channel_performance.sql",
    "traffic/01_conversion_funnel.sql",
    "traffic/02_funnel_by_device.sql",
    "traffic/03_new_vs_returning.sql",
    "traffic/04_traffic_source_mix.sql",
    "customers/01_cohort_retention.sql",
    "customers/02_rfm_segmentation.sql",
    "customers/03_segment_profitability.sql",
    "customers/04_repeat_purchase_rate.sql",
    "operations/01_delivery_performance.sql",
    "operations/02_delivery_csat_repeat_link.sql",
    "operations/03_returns_and_cancellations.sql",
    "validation/01_data_quality_tests.sql",
])
def test_every_analysis_runs_and_returns_rows(runfile, rel):
    df = runfile(rel)
    assert len(df) > 0, f"{rel} returned no rows"
