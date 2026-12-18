-- ============================================================================
-- Business question : Where is delivery performance failing, and is it getting
--                     worse?
-- Grain of result   : one row per region per month
-- Interpretation    : on_time_pct is deliveries meeting the promised date as a
--                     share of all deliveries in that region-month.
-- Stakeholder action: a region whose on_time_pct breaks below the 85% service
--                     level for two consecutive months is an escalation.
-- ============================================================================
SELECT d.month_key, g.region,
       COUNT(*)                                                    AS deliveries,
       COUNT(*) FILTER (WHERE fd.delivered_on_time)                AS on_time,
       ROUND(100.0*COUNT(*) FILTER (WHERE fd.delivered_on_time)/COUNT(*),2) AS on_time_pct,
       ROUND(AVG(fd.actual_days),2)                                AS avg_actual_days,
       ROUND(AVG(fd.promised_days),2)                              AS avg_promised_days,
       ROUND(AVG(fd.actual_days - fd.promised_days),2)             AS avg_slippage_days,
       ROUND(100.0*COUNT(*) FILTER (WHERE fd.delivered_on_time)/COUNT(*)
             - LAG(ROUND(100.0*COUNT(*) FILTER (WHERE fd.delivered_on_time)/COUNT(*),2))
               OVER (PARTITION BY g.region ORDER BY d.month_key),2) AS on_time_mom_pts
  FROM mart.fact_deliveries fd
  JOIN mart.dim_date d      ON d.date_key = fd.date_key
  JOIN mart.dim_geography g ON g.geography_key = fd.geography_key
 GROUP BY d.month_key, g.region
 ORDER BY g.region, d.month_key;
