"""Export every analytical result to static JSON for the public web console.

The Streamlit app queries Postgres live.  The GitHub Pages console reads these
files, so it needs no server and a reviewer can open it from a link.
Both read the same SQL, so the two cannot disagree.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analytics import kpi  # noqa: E402

OUT = ROOT / "docs" / "data"
OUT.mkdir(parents=True, exist_ok=True)


def _coerce(o):
    """Postgres NUMERIC arrives as Decimal, and date/datetime are not JSON types."""
    if isinstance(o, Decimal):
        return float(o)
    if isinstance(o, (dt.date, dt.datetime)):
        return o.isoformat()
    if hasattr(o, "item"):
        return o.item()
    raise TypeError(f"not JSON serialisable: {type(o).__name__}")


def jsonable(df: pd.DataFrame):
    """Postgres NUMERIC arrives as Decimal, which pandas serialises as a string.
    Coerce those columns to float so the browser never has to parse numbers."""
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object:
            sample = df[c].dropna()
            if len(sample) and isinstance(sample.iloc[0], Decimal):
                df[c] = df[c].astype(float)
    return json.loads(df.to_json(orient="records", date_format="iso", double_precision=4))


FILES = {
    "monthly":        "executive/01_monthly_business_performance.sql",
    "decomposition":  "executive/02_revenue_growth_decomposition.sql",
    "category":       "executive/03_category_contribution.sql",
    "campaign_roi":   "campaigns/01_campaign_roi_ranking.sql",
    "campaign_lowconv":"campaigns/02_high_traffic_low_conversion.sql",
    "cac":            "campaigns/03_cac_trend.sql",
    "channel":        "campaigns/04_channel_performance.sql",
    "funnel":         "traffic/01_conversion_funnel.sql",
    "funnel_device":  "traffic/02_funnel_by_device.sql",
    "new_returning":  "traffic/03_new_vs_returning.sql",
    "traffic_mix":    "traffic/04_traffic_source_mix.sql",
    "cohort":         "customers/01_cohort_retention.sql",
    "segment":        "customers/03_segment_profitability.sql",
    "repeat":         "customers/04_repeat_purchase_rate.sql",
    "delivery":       "operations/01_delivery_performance.sql",
    "delivery_link":  "operations/02_delivery_csat_repeat_link.sql",
    "returns":        "operations/03_returns_and_cancellations.sql",
    "dq":             "validation/01_data_quality_tests.sql",
}

bundle = {}
for key, rel in FILES.items():
    df = kpi.run_file(rel)
    bundle[key] = jsonable(df)
    print(f"{key:18s} {len(df):>6,} rows")

# RFM is 6,657 rows; the console only needs the aggregate
rfm = kpi.run_file("customers/02_rfm_segmentation.sql")
bundle["rfm"] = jsonable(
    rfm.groupby("rfm_segment", as_index=False)
       .agg(customers=("customer_id", "count"),
            revenue=("monetary", "sum"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"))
       .sort_values("revenue", ascending=False))

bundle["headline"] = kpi.executive_summary({"month_from": 0, "month_to": 99999999})

bundle["regions"] = jsonable(kpi.q("""
    SELECT g.region, COUNT(*) orders, SUM(o.net_revenue) net_revenue,
           SUM(o.gross_profit) gross_profit
      FROM mart.fact_orders o
      JOIN mart.dim_geography g ON g.geography_key=o.geography_key
     WHERE o.order_status='completed' GROUP BY 1 ORDER BY 3 DESC"""))

bundle["bulk"] = jsonable(kpi.q("""
    SELECT CASE WHEN is_bulk_order THEN 'Bulk' ELSE 'Standard' END order_type,
           COUNT(*) orders, AVG(net_revenue) aov, SUM(net_revenue) revenue,
           100.0*SUM(gross_profit)/NULLIF(SUM(net_revenue),0) margin_pct
      FROM mart.fact_orders WHERE order_status='completed' GROUP BY 1"""))

bundle["top_products"] = jsonable(kpi.q("""
    SELECT p.product_name, p.category, SUM(i.quantity) units,
           SUM(i.line_net_revenue) revenue, SUM(i.line_gross_profit) gross_profit
      FROM mart.fact_order_items i
      JOIN mart.fact_orders o ON o.order_id=i.order_id AND o.order_status='completed'
      JOIN mart.dim_product p ON p.product_key=i.product_key
     GROUP BY 1,2 ORDER BY gross_profit DESC LIMIT 15"""))

bundle["initiatives"] = jsonable(kpi.q("""
    SELECT i.initiative_id, i.initiative_name, i.business_objective, i.owner_role,
           i.start_date, i.end_date, i.target_kpi_name,
           SUM(f.target_value) target_value, SUM(f.actual_value) actual_value,
           SUM(f.budget_allocated) budget_allocated, SUM(f.budget_spent) budget_spent,
           COUNT(*) FILTER (WHERE f.milestone_completed) milestones_done,
           COUNT(*) months_tracked
      FROM mart.dim_business_initiative i
      JOIN mart.fact_initiative_performance f ON f.initiative_key=i.initiative_key
     GROUP BY 1,2,3,4,5,6,7 ORDER BY 1"""))

bundle["pipeline"] = jsonable(kpi.q("""
    SELECT pipeline_step, started_at, duration_seconds, source_records,
           loaded_records, rejected_records, status
      FROM ops.pipeline_audit ORDER BY run_id DESC LIMIT 25"""))

bundle["rowcounts"] = jsonable(kpi.q("""
    SELECT 'fact_customer_events' t, COUNT(*) n FROM mart.fact_customer_events
    UNION ALL SELECT 'fact_sessions', COUNT(*) FROM mart.fact_sessions
    UNION ALL SELECT 'fact_order_items', COUNT(*) FROM mart.fact_order_items
    UNION ALL SELECT 'dim_customer', COUNT(*) FROM mart.dim_customer
    UNION ALL SELECT 'fact_orders', COUNT(*) FROM mart.fact_orders
    UNION ALL SELECT 'fact_deliveries', COUNT(*) FROM mart.fact_deliveries
    UNION ALL SELECT 'fact_campaign_performance', COUNT(*) FROM mart.fact_campaign_performance
    UNION ALL SELECT 'fact_customer_feedback', COUNT(*) FROM mart.fact_customer_feedback
    UNION ALL SELECT 'fact_returns', COUNT(*) FROM mart.fact_returns
    UNION ALL SELECT 'dim_product', COUNT(*) FROM mart.dim_product
    ORDER BY n DESC"""))

sys.path.insert(0, str(ROOT / "src"))
from generator import config as GC  # noqa: E402

bundle["plan"] = GC.PLAN

from analytics import agent as _agent  # noqa: E402

bundle["agent"] = _agent.run()
print(f"{'agent findings':18s} {len(bundle['agent']):>6,}")

bundle["generated_at"] = dt.datetime.now().isoformat(timespec="seconds")

(OUT / "commerceiq.json").write_text(json.dumps(bundle, separators=(",", ":"), default=_coerce))
size = (OUT / "commerceiq.json").stat().st_size
print(f"\nwrote docs/data/commerceiq.json  {size/1024:.1f} KB  keys={len(bundle)}")
