"""KPI layer.  Every figure the dashboard, Excel and Power BI show comes from
here, so the three outputs cannot disagree.

Weighting rule: ratio KPIs are computed as sum(numerator)/sum(denominator).
Never the mean of per-row percentages.  See docs/KPI_DEFINITIONS.md.
"""
from __future__ import annotations
import sys
from pathlib import Path
from functools import lru_cache
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ingestion.db import engine   # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SQLDIR = ROOT / "sql"
ENG = engine()


def q(sql: str, **params) -> pd.DataFrame:
    """Run SQL and return a DataFrame.

    Uses the raw psycopg2 cursor rather than pandas.read_sql or SQLAlchemy
    exec_driver_sql.  Both of those treat a bare % as a parameter placeholder,
    and our documented SQL comments legitimately contain percent signs
    ("below the 85% service level"), which would otherwise raise.
    """
    raw = ENG.raw_connection()
    try:
        with raw.cursor() as cur:
            if params:
                cur.execute(sql, params)
            else:
                cur.execute(sql)
            cols = [d[0] for d in cur.description]
            return pd.DataFrame(cur.fetchall(), columns=cols)
    finally:
        raw.close()


def run_file(relpath: str) -> pd.DataFrame:
    return q((SQLDIR / relpath).read_text())


# ----------------------------------------------------------------- filters
def filter_clause(f: dict, alias_date="d", alias_geo="g", alias_prod="p",
                  alias_camp="c", alias_cust="cu", alias_chan="ch") -> str:
    """Build a WHERE fragment from the dashboard filter dict."""
    w = []
    if f.get("month_from"): w.append(f"{alias_date}.month_key >= {int(f['month_from'])}")
    if f.get("month_to"):   w.append(f"{alias_date}.month_key <= {int(f['month_to'])}")
    if f.get("regions"):    w.append(f"{alias_geo}.region IN ({_inlist(f['regions'])})")
    if f.get("categories"): w.append(f"{alias_prod}.category IN ({_inlist(f['categories'])})")
    if f.get("segments"):   w.append(f"{alias_cust}.segment IN ({_inlist(f['segments'])})")
    if f.get("channels"):   w.append(f"{alias_chan}.channel_name IN ({_inlist(f['channels'])})")
    return (" AND " + " AND ".join(w)) if w else ""


def _inlist(vals) -> str:
    return ", ".join("'" + str(v).replace("'", "''") + "'" for v in vals)


# -------------------------------------------------------------- executive
def executive_summary(f: dict) -> dict:
    where = filter_clause(f)
    sql = f"""
    WITH o AS (
      SELECT o.*, d.month_key
        FROM mart.fact_orders o
        JOIN mart.dim_date d      ON d.date_key = o.date_key
        JOIN mart.dim_geography g ON g.geography_key = o.geography_key
        JOIN mart.dim_customer cu ON cu.customer_key = o.customer_key
        JOIN mart.dim_channel ch  ON ch.channel_key = o.channel_key
       WHERE o.order_status='completed' {where}
    ), s AS (
      SELECT COUNT(*) AS sessions
        FROM mart.fact_sessions fs
        JOIN mart.dim_date d      ON d.date_key = fs.date_key
        JOIN mart.dim_geography g ON g.geography_key = fs.geography_key
        JOIN mart.dim_channel ch  ON ch.channel_key = fs.channel_key
       WHERE 1=1 {filter_clause({k:v for k,v in f.items() if k not in ('categories','segments')})}
    ), sp AS (
      SELECT COALESCE(SUM(spend_inr),0) AS spend
        FROM mart.fact_campaign_performance cp
        JOIN mart.dim_date d ON d.date_key = cp.date_key
       WHERE 1=1 {filter_clause({k:v for k,v in f.items() if k in ('month_from','month_to')})}
    )
    SELECT (SELECT COUNT(*) FROM o)                                   AS orders,
           (SELECT COUNT(DISTINCT customer_key) FROM o)               AS active_customers,
           (SELECT COALESCE(SUM(gross_merchandise_value),0) FROM o)   AS gmv,
           (SELECT COALESCE(SUM(net_revenue),0) FROM o)               AS net_revenue,
           (SELECT COALESCE(SUM(gross_profit),0) FROM o)              AS gross_profit,
           (SELECT COALESCE(SUM(discount_amount),0) FROM o)           AS discount,
           (SELECT sessions FROM s)                                   AS sessions,
           (SELECT spend FROM sp)                                     AS marketing_spend
    """
    r = {k: (float(v) if v is not None else 0.0)
         for k, v in q(sql).iloc[0].to_dict().items()}   # NUMERIC -> Decimal -> float
    r["avg_order_value"] = r["net_revenue"] / r["orders"] if r["orders"] else 0
    r["gross_margin_pct"] = 100 * r["gross_profit"] / r["net_revenue"] if r["net_revenue"] else 0
    r["conversion_pct"] = 100 * r["orders"] / r["sessions"] if r["sessions"] else 0
    r["contribution_margin"] = r["gross_profit"] - r["marketing_spend"]
    r["roas"] = r["net_revenue"] / r["marketing_spend"] if r["marketing_spend"] else 0
    r["discount_rate_pct"] = 100 * r["discount"] / r["gmv"] if r["gmv"] else 0
    return r


def monthly_trend(f: dict) -> pd.DataFrame:
    where = filter_clause(f)
    return q(f"""
    WITH o AS (
      SELECT d.month_key, o.net_revenue, o.gross_profit, o.order_id, o.customer_key
        FROM mart.fact_orders o
        JOIN mart.dim_date d      ON d.date_key=o.date_key
        JOIN mart.dim_geography g ON g.geography_key=o.geography_key
        JOIN mart.dim_customer cu ON cu.customer_key=o.customer_key
        JOIN mart.dim_channel ch  ON ch.channel_key=o.channel_key
       WHERE o.order_status='completed' {where}
    ), s AS (
      SELECT d.month_key, COUNT(*) sessions
        FROM mart.fact_sessions fs
        JOIN mart.dim_date d ON d.date_key=fs.date_key
        JOIN mart.dim_geography g ON g.geography_key=fs.geography_key
        JOIN mart.dim_channel ch ON ch.channel_key=fs.channel_key
       WHERE 1=1 {filter_clause({k:v for k,v in f.items() if k not in ('categories','segments')})}
       GROUP BY 1
    )
    SELECT o.month_key,
           COUNT(*) AS orders,
           COUNT(DISTINCT o.customer_key) AS customers,
           SUM(o.net_revenue)  AS net_revenue,
           SUM(o.gross_profit) AS gross_profit,
           MAX(s.sessions)     AS sessions,
           SUM(o.net_revenue)/COUNT(*) AS aov,
           100.0*COUNT(*)/NULLIF(MAX(s.sessions),0) AS conversion_pct
      FROM o LEFT JOIN s ON s.month_key=o.month_key
     GROUP BY o.month_key ORDER BY o.month_key""")


def options() -> dict:
    return {
        "months": q("SELECT DISTINCT month_key FROM mart.dim_date ORDER BY 1").month_key.tolist(),
        "regions": q("SELECT DISTINCT region FROM mart.dim_geography ORDER BY 1").region.tolist(),
        "categories": q("SELECT DISTINCT category FROM mart.dim_product ORDER BY 1").category.tolist(),
        "segments": q("SELECT DISTINCT segment FROM mart.dim_customer ORDER BY 1").segment.tolist(),
        "channels": q("SELECT DISTINCT channel_name FROM mart.dim_channel ORDER BY 1").channel_name.tolist(),
    }
