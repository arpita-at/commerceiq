-- ============================================================================
-- Business question : Do returning visitors convert better, and by how much?
-- Grain of result   : one row per visitor type per month
-- Stakeholder action: if returning visitors convert materially better, the
--                     retention and email programmes are worth more per rupee
--                     than incremental paid acquisition.
-- ============================================================================
SELECT d.month_key,
       CASE WHEN s.is_returning THEN 'Returning' ELSE 'New' END AS visitor_type,
       COUNT(*) AS sessions,
       COUNT(*) FILTER (WHERE s.converted) AS conversions,
       ROUND(100.0*COUNT(*) FILTER (WHERE s.converted)/COUNT(*),3) AS conv_pct,
       ROUND(AVG(s.duration_seconds),1) AS avg_duration_sec,
       ROUND(AVG(s.page_views),2)       AS avg_page_views
  FROM mart.fact_sessions s
  JOIN mart.dim_date d ON d.date_key = s.date_key
 GROUP BY d.month_key, s.is_returning
 ORDER BY d.month_key, visitor_type;
