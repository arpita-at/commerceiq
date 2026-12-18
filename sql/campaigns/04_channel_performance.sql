-- ============================================================================
-- Business question : Which acquisition channels bring customers who buy, and
--                     which bring customers who only browse?
-- Grain of result   : one row per channel
-- Stakeholder action: compare revenue_per_session across channels before
--                     shifting budget; a high conversion channel with low AOV
--                     may still be worth less than a low conversion channel
--                     with enterprise baskets.
-- ============================================================================
WITH s AS (
    SELECT ch.channel_name, ch.channel_group, ch.is_paid,
           COUNT(*) AS sessions,
           COUNT(*) FILTER (WHERE fs.viewed_product)   AS product_views,
           COUNT(*) FILTER (WHERE fs.added_to_cart)    AS carts,
           COUNT(*) FILTER (WHERE fs.reached_checkout) AS checkouts,
           COUNT(*) FILTER (WHERE fs.converted)        AS conversions
      FROM mart.fact_sessions fs
      JOIN mart.dim_channel ch ON ch.channel_key = fs.channel_key
     GROUP BY 1,2,3
), r AS (
    SELECT ch.channel_name,
           SUM(o.net_revenue) AS net_revenue,
           SUM(o.gross_profit) AS gross_profit,
           COUNT(*) AS orders
      FROM mart.fact_orders o
      JOIN mart.dim_channel ch ON ch.channel_key = o.channel_key
     WHERE o.order_status='completed'
     GROUP BY 1
)
SELECT s.channel_name, s.channel_group, s.is_paid, s.sessions,
       ROUND(100.0*s.product_views/NULLIF(s.sessions,0),2) AS product_view_rate_pct,
       ROUND(100.0*s.carts/NULLIF(s.product_views,0),2)    AS cart_rate_pct,
       ROUND(100.0*s.checkouts/NULLIF(s.carts,0),2)        AS checkout_rate_pct,
       ROUND(100.0*s.conversions/NULLIF(s.checkouts,0),2)  AS checkout_completion_pct,
       ROUND(100.0*s.conversions/NULLIF(s.sessions,0),3)   AS session_conv_pct,
       COALESCE(r.orders,0) AS orders,
       ROUND(COALESCE(r.net_revenue,0),2) AS net_revenue,
       ROUND(COALESCE(r.net_revenue,0)/NULLIF(s.sessions,0),2) AS revenue_per_session,
       ROUND(100.0*COALESCE(r.gross_profit,0)/NULLIF(r.net_revenue,0),2) AS margin_pct
  FROM s LEFT JOIN r ON r.channel_name = s.channel_name
 ORDER BY net_revenue DESC;
