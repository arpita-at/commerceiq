-- ============================================================================
-- Business question : Where do buyers drop out of the purchase funnel?
-- Grain of result   : one row per funnel stage
-- Interpretation    : each stage is conditional on the previous one, so
--                     step_conversion_pct is the rate at that step and
--                     cumulative_pct is survival from session one.
-- Stakeholder action: the stage with the lowest step_conversion_pct is the
--                     bottleneck.  Fixing a 40% step beats fixing a 90% step.
-- ============================================================================
WITH f AS (
    SELECT COUNT(*)                                     AS sessions,
           COUNT(*) FILTER (WHERE viewed_product)       AS product_views,
           COUNT(*) FILTER (WHERE added_to_cart)        AS add_to_cart,
           COUNT(*) FILTER (WHERE reached_checkout)     AS checkout,
           COUNT(*) FILTER (WHERE converted)            AS purchase
      FROM mart.fact_sessions
), s AS (
    SELECT 1 AS step_no, 'Session'      AS stage, sessions      AS n, sessions AS prev FROM f
    UNION ALL SELECT 2, 'Product view',  product_views, sessions      FROM f
    UNION ALL SELECT 3, 'Add to cart',   add_to_cart,   product_views FROM f
    UNION ALL SELECT 4, 'Checkout',      checkout,      add_to_cart   FROM f
    UNION ALL SELECT 5, 'Purchase',      purchase,      checkout      FROM f
)
SELECT step_no, stage, n AS sessions_at_stage,
       prev - n                                        AS dropped,
       ROUND(100.0*n/NULLIF(prev,0),2)                 AS step_conversion_pct,
       ROUND(100.0*(prev-n)/NULLIF(prev,0),2)          AS step_dropoff_pct,
       ROUND(100.0*n/(SELECT sessions FROM f),3)       AS cumulative_pct
  FROM s ORDER BY step_no;
