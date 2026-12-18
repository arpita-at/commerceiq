-- Business question : How is the traffic mix shifting across the year?
-- Grain             : one row per month per channel
-- Action            : a rising share of a low converting channel explains a
--                     blended conversion decline without anything breaking.
SELECT d.month_key, ch.channel_name,
       COUNT(*) AS sessions,
       ROUND(100.0*COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY d.month_key),2) AS share_of_month_pct,
       ROUND(100.0*COUNT(*) FILTER (WHERE s.converted)/COUNT(*),3) AS conv_pct
  FROM mart.fact_sessions s
  JOIN mart.dim_date d    ON d.date_key = s.date_key
  JOIN mart.dim_channel ch ON ch.channel_key = s.channel_key
 GROUP BY d.month_key, ch.channel_name
 ORDER BY d.month_key, sessions DESC;
