-- ============================================================================
-- Business question : Does the funnel behave differently on mobile?
-- Grain of result   : one row per device type
-- Interpretation    : checkout_completion_pct is purchases divided by sessions
--                     that reached checkout.  This isolates the payment and
--                     checkout step from earlier browsing behaviour.
-- Stakeholder action: a large desktop-to-mobile gap at checkout completion,
--                     with no gap earlier in the funnel, points at the
--                     checkout experience rather than at traffic quality.
-- ============================================================================
SELECT dv.device_type,
       COUNT(*)                                            AS sessions,
       ROUND(100.0*COUNT(*) FILTER (WHERE s.viewed_product)/COUNT(*),2)                                AS product_view_pct,
       ROUND(100.0*COUNT(*) FILTER (WHERE s.added_to_cart)/NULLIF(COUNT(*) FILTER (WHERE s.viewed_product),0),2)   AS cart_pct,
       ROUND(100.0*COUNT(*) FILTER (WHERE s.reached_checkout)/NULLIF(COUNT(*) FILTER (WHERE s.added_to_cart),0),2) AS checkout_pct,
       ROUND(100.0*COUNT(*) FILTER (WHERE s.converted)/NULLIF(COUNT(*) FILTER (WHERE s.reached_checkout),0),2)     AS checkout_completion_pct,
       ROUND(100.0*COUNT(*) FILTER (WHERE s.converted)/COUNT(*),3)                                     AS session_conv_pct,
       COUNT(*) FILTER (WHERE s.reached_checkout AND NOT s.converted)                                  AS abandoned_checkouts
  FROM mart.fact_sessions s
  JOIN mart.dim_device dv ON dv.device_key = s.device_key
 GROUP BY dv.device_type
 ORDER BY sessions DESC;
