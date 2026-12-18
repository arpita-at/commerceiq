-- ============================================================================
-- Business question : Do late deliveries reduce satisfaction and repeat buying?
-- Grain of result   : one row per delivery outcome
-- Interpretation    : this is an OBSERVATIONAL comparison, not a causal test.
--                     Late deliveries are not randomly assigned: they cluster
--                     in specific regions and periods that differ in other
--                     ways.  Treat the gap as an association to investigate.
-- Stakeholder action: size the revenue associated with late deliveries before
--                     funding a logistics fix; pair with a controlled test.
-- ============================================================================
WITH base AS (
    SELECT fd.order_id, fd.delivered_on_time, o.customer_key, o.net_revenue,
           d.full_date
      FROM mart.fact_deliveries fd
      JOIN mart.fact_orders o ON o.order_id = fd.order_id
      JOIN mart.dim_date d    ON d.date_key = fd.date_key
), nxt AS (
    SELECT b.*,
           EXISTS (SELECT 1 FROM mart.fact_orders o2
                     JOIN mart.dim_date d2 ON d2.date_key=o2.date_key
                    WHERE o2.customer_key=b.customer_key
                      AND o2.order_status='completed'
                      AND d2.full_date > b.full_date
                      AND d2.full_date <= b.full_date + 90) AS repurchased_90d
      FROM base b
)
SELECT CASE WHEN n.delivered_on_time THEN 'On time' ELSE 'Late' END AS delivery_outcome,
       COUNT(*)                                        AS orders,
       ROUND(AVG(f.csat_score),2)                      AS avg_csat,
       COUNT(f.feedback_id)                            AS feedback_count,
       ROUND(100.0*COUNT(*) FILTER (WHERE f.raised_support_ticket)
             /NULLIF(COUNT(f.feedback_id),0),2)        AS support_ticket_pct,
       ROUND(100.0*COUNT(*) FILTER (WHERE n.repurchased_90d)/COUNT(*),2) AS repeat_90d_pct,
       ROUND(SUM(n.net_revenue),2)                     AS revenue
  FROM nxt n
  LEFT JOIN mart.fact_customer_feedback f ON f.order_id = n.order_id
 GROUP BY 1 ORDER BY 1;
