-- ============================================================================
-- Business question : Is customer acquisition getting more expensive?
-- Grain of result   : one row per month
-- Interpretation    : CAC is paid spend in the month divided by first orders
--                     attributed to a paid campaign in that month.  Organic
--                     acquisitions are excluded from the denominator so the
--                     ratio is not flattered.
-- Stakeholder action: CAC rising faster than AOV erodes payback.  Compare the
--                     cac_to_aov column against the target payback period.
-- ============================================================================
WITH spend AS (
    SELECT d.month_key, SUM(f.spend_inr) AS paid_spend
      FROM mart.fact_campaign_performance f
      JOIN mart.dim_date d ON d.date_key = f.date_key
     GROUP BY d.month_key
), acq AS (
    SELECT d.month_key,
           COUNT(*) FILTER (WHERE o.is_first_order AND o.campaign_key IS NOT NULL) AS paid_new_customers,
           COUNT(*) FILTER (WHERE o.is_first_order)                                AS all_new_customers,
           AVG(o.net_revenue)                                                      AS aov
      FROM mart.fact_orders o
      JOIN mart.dim_date d ON d.date_key = o.date_key
     WHERE o.order_status='completed'
     GROUP BY d.month_key
)
SELECT s.month_key,
       ROUND(s.paid_spend,2) AS paid_spend,
       a.paid_new_customers, a.all_new_customers,
       ROUND(s.paid_spend/NULLIF(a.paid_new_customers,0),2) AS cac,
       ROUND(a.aov,2) AS avg_order_value,
       ROUND((s.paid_spend/NULLIF(a.paid_new_customers,0))/NULLIF(a.aov,0),3) AS cac_to_aov,
       ROUND(AVG(s.paid_spend/NULLIF(a.paid_new_customers,0))
             OVER (ORDER BY s.month_key ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS cac_3m_rolling,
       ROUND(100.0*((s.paid_spend/NULLIF(a.paid_new_customers,0))
             - LAG(s.paid_spend/NULLIF(a.paid_new_customers,0)) OVER (ORDER BY s.month_key))
             / NULLIF(LAG(s.paid_spend/NULLIF(a.paid_new_customers,0)) OVER (ORDER BY s.month_key),0),2) AS cac_mom_pct
  FROM spend s JOIN acq a ON a.month_key = s.month_key
 ORDER BY s.month_key;
