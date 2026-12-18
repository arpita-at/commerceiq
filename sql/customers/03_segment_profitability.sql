-- Business question : Which business segments are worth acquiring?
-- Grain             : one row per customer segment
-- Action            : compare revenue_per_customer against acquisition cost
--                     before setting segment-level acquisition budgets.
WITH o AS (
    SELECT c.segment,
           COUNT(DISTINCT o.customer_key) AS buyers,
           COUNT(*)                       AS orders,
           SUM(o.net_revenue)             AS net_revenue,
           SUM(o.gross_profit)            AS gross_profit,
           AVG(o.net_revenue)             AS aov
      FROM mart.fact_orders o
      JOIN mart.dim_customer c ON c.customer_key = o.customer_key
     WHERE o.order_status='completed'
     GROUP BY c.segment
), reg AS (SELECT segment, COUNT(*) AS registered FROM mart.dim_customer GROUP BY segment)
SELECT o.segment, r.registered, o.buyers,
       ROUND(100.0*o.buyers/r.registered,2)            AS activation_pct,
       o.orders,
       ROUND(1.0*o.orders/NULLIF(o.buyers,0),2)        AS orders_per_buyer,
       ROUND(o.aov,2)                                  AS avg_order_value,
       ROUND(o.net_revenue,2)                          AS net_revenue,
       ROUND(o.net_revenue/NULLIF(o.buyers,0),2)       AS revenue_per_customer,
       ROUND(100.0*o.gross_profit/NULLIF(o.net_revenue,0),2) AS margin_pct,
       ROUND(100.0*o.net_revenue/SUM(o.net_revenue) OVER (),2) AS revenue_share_pct
  FROM o JOIN reg r ON r.segment = o.segment
 ORDER BY net_revenue DESC;
