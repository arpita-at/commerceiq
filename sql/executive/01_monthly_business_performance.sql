-- ============================================================================
-- Business question : How did the business perform month by month, and what is
--                     driving the movement in revenue?
-- Grain of result   : one row per calendar month
-- Interpretation    : net revenue is GMV less discount plus shipping; gross
--                     profit is net revenue less product cost.  Conversion is
--                     a weighted rate (orders / sessions), never an average of
--                     daily percentages.
-- Stakeholder action: months where order growth is positive but revenue growth
--                     is negative indicate an AOV or mix problem, not a demand
--                     problem.  Route those to category and pricing.
-- ============================================================================
WITH monthly_orders AS (
    SELECT d.month_key,
           d.month_name,
           d.year_num,
           COUNT(*)                                        AS orders,
           COUNT(DISTINCT o.customer_key)                  AS active_customers,
           SUM(o.gross_merchandise_value)                  AS gmv,
           SUM(o.net_revenue)                              AS net_revenue,
           SUM(o.gross_profit)                             AS gross_profit,
           SUM(o.discount_amount)                          AS discount
      FROM mart.fact_orders o
      JOIN mart.dim_date d ON d.date_key = o.date_key
     WHERE o.order_status = 'completed'
     GROUP BY d.month_key, d.month_name, d.year_num
),
monthly_sessions AS (
    SELECT d.month_key, COUNT(*) AS sessions
      FROM mart.fact_sessions s
      JOIN mart.dim_date d ON d.date_key = s.date_key
     GROUP BY d.month_key
)
SELECT o.month_key,
       o.month_name,
       o.year_num,
       s.sessions,
       o.orders,
       o.active_customers,
       ROUND(o.gmv, 2)                                          AS gmv,
       ROUND(o.net_revenue, 2)                                  AS net_revenue,
       ROUND(o.gross_profit, 2)                                 AS gross_profit,
       ROUND(100.0 * o.gross_profit / NULLIF(o.net_revenue,0),2) AS gross_margin_pct,
       ROUND(o.net_revenue / NULLIF(o.orders,0), 2)              AS avg_order_value,
       ROUND(100.0 * o.orders / NULLIF(s.sessions,0), 3)         AS session_conversion_pct,
       ROUND(100.0 * o.discount / NULLIF(o.gmv,0), 2)            AS discount_rate_pct,
       ROUND(100.0 * (o.net_revenue - LAG(o.net_revenue) OVER (ORDER BY o.month_key))
             / NULLIF(LAG(o.net_revenue) OVER (ORDER BY o.month_key),0), 2) AS revenue_mom_pct,
       ROUND(100.0 * (o.orders - LAG(o.orders) OVER (ORDER BY o.month_key))
             / NULLIF(LAG(o.orders) OVER (ORDER BY o.month_key),0), 2)      AS orders_mom_pct,
       ROUND(SUM(o.net_revenue) OVER (PARTITION BY o.year_num ORDER BY o.month_key), 2) AS revenue_ytd
  FROM monthly_orders o
  JOIN monthly_sessions s ON s.month_key = o.month_key
 ORDER BY o.month_key;
