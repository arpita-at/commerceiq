"""Power BI source extracts.

Writes one CSV per model table, shaped for a star schema import.  Power BI
Desktop is a Windows application and cannot be driven from here, so this
produces the source data and the model is documented in powerbi/README.md.
No .pbix file is fabricated.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analytics import kpi  # noqa: E402

OUT = ROOT / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)

TABLES = {
    "DimDate": "SELECT * FROM mart.dim_date ORDER BY date_key",
    "DimCustomer": "SELECT * FROM mart.dim_customer ORDER BY customer_key",
    "DimProduct": "SELECT * FROM mart.dim_product ORDER BY product_key",
    "DimCampaign": "SELECT * FROM mart.dim_campaign ORDER BY campaign_key",
    "DimChannel": "SELECT * FROM mart.dim_channel ORDER BY channel_key",
    "DimGeography": "SELECT * FROM mart.dim_geography ORDER BY geography_key",
    "DimDevice": "SELECT * FROM mart.dim_device ORDER BY device_key",
    "DimInitiative": "SELECT * FROM mart.dim_business_initiative ORDER BY initiative_key",
    "FactOrders": """SELECT order_id, date_key, customer_key, channel_key, campaign_key,
                            device_key, geography_key, is_bulk_order, is_first_order,
                            order_status, gross_merchandise_value, discount_amount,
                            shipping_fee, net_revenue, total_cost, gross_profit
                       FROM mart.fact_orders""",
    "FactOrderItems": """SELECT order_id, date_key, product_key, customer_key, quantity,
                                line_gmv, line_net_revenue, line_cost, line_gross_profit,
                                line_discount
                           FROM mart.fact_order_items""",
    "FactCampaignPerformance": "SELECT * FROM mart.fact_campaign_performance",
    "FactDeliveries": "SELECT * FROM mart.fact_deliveries",
    "FactReturns": "SELECT * FROM mart.fact_returns",
    "FactFeedback": "SELECT * FROM mart.fact_customer_feedback",
    "FactInitiative": "SELECT * FROM mart.fact_initiative_performance",
    # sessions aggregated to a daily grain: 150k rows import fine, but the model
    # only needs the funnel counts and this keeps the pbix small
    "FactSessionsDaily": """
        SELECT date_key, channel_key, device_key, geography_key, campaign_key,
               COUNT(*) AS sessions,
               COUNT(*) FILTER (WHERE viewed_product)   AS product_views,
               COUNT(*) FILTER (WHERE added_to_cart)    AS add_to_cart,
               COUNT(*) FILTER (WHERE reached_checkout) AS reached_checkout,
               COUNT(*) FILTER (WHERE converted)        AS conversions,
               COUNT(*) FILTER (WHERE is_returning)     AS returning_sessions
          FROM mart.fact_sessions
         GROUP BY date_key, channel_key, device_key, geography_key, campaign_key""",
}

if __name__ == "__main__":
    total = 0
    for name, sql in TABLES.items():
        df = kpi.q(sql)
        df.to_csv(OUT / f"{name}.csv", index=False)
        total += len(df)
        print(f"{name:26s} {len(df):>8,} rows")
    print(f"\n{total:,} rows written to powerbi/data/")
