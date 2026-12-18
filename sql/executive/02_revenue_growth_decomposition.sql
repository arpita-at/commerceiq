-- ============================================================================
-- Business question : Is revenue movement driven by order volume or by average
--                     order value?
-- Grain of result   : one row per month
-- Interpretation    : classic volume vs rate bridge.  volume_effect holds AOV
--                     at the prior month and flexes orders; aov_effect holds
--                     orders at the current month and flexes AOV.  The two
--                     effects sum to the actual revenue delta.
-- Stakeholder action: a volume-led decline is a demand or traffic problem.  An
--                     AOV-led decline is a mix, discount or basket problem.
-- ============================================================================
WITH m AS (
    SELECT d.month_key,
           COUNT(*)                          AS orders,
           SUM(o.net_revenue)                AS net_revenue,
           SUM(o.net_revenue)/COUNT(*)       AS aov
      FROM mart.fact_orders o
      JOIN mart.dim_date d ON d.date_key = o.date_key
     WHERE o.order_status = 'completed'
     GROUP BY d.month_key
), b AS (
    SELECT month_key, orders, net_revenue, aov,
           LAG(orders)      OVER (ORDER BY month_key) AS prev_orders,
           LAG(net_revenue) OVER (ORDER BY month_key) AS prev_revenue,
           LAG(aov)         OVER (ORDER BY month_key) AS prev_aov
      FROM m
)
SELECT month_key,
       ROUND(prev_revenue,2)                              AS prior_revenue,
       ROUND(net_revenue,2)                               AS current_revenue,
       ROUND(net_revenue - prev_revenue,2)                AS revenue_delta,
       ROUND((orders - prev_orders) * prev_aov, 2)        AS volume_effect,
       ROUND(orders * (aov - prev_aov), 2)                AS aov_effect,
       ROUND(((orders - prev_orders) * prev_aov)
             + (orders * (aov - prev_aov)), 2)            AS effects_total,
       CASE WHEN ABS((orders - prev_orders) * prev_aov) >= ABS(orders * (aov - prev_aov))
            THEN 'volume-led' ELSE 'AOV-led' END          AS primary_driver
  FROM b
 WHERE prev_revenue IS NOT NULL
 ORDER BY month_key;
