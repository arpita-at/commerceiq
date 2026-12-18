-- ============================================================================
-- Business question : Which campaigns buy a lot of traffic that does not buy?
-- Grain of result   : one row per campaign
-- Interpretation    : flags campaigns whose session share is well above their
--                     order share.  traffic_efficiency below 0.6 means the
--                     campaign consumes far more traffic than it converts.
-- Stakeholder action: review creative, landing page and audience before
--                     renewing budget.  These are the first budget cuts.
-- ============================================================================
WITH s AS (SELECT campaign_key, COUNT(*) sessions,
                  SUM(CASE WHEN converted THEN 1 ELSE 0 END) conv
             FROM mart.fact_sessions WHERE campaign_key IS NOT NULL GROUP BY 1),
     sp AS (SELECT campaign_key, SUM(spend_inr) spend, SUM(clicks) clicks
              FROM mart.fact_campaign_performance GROUP BY 1),
     tot AS (SELECT SUM(sessions) s, SUM(conv) c FROM s)
SELECT c.campaign_id, c.campaign_name, c.channel, c.objective,
       s.sessions, s.conv AS conversions,
       ROUND(100.0*s.conv/NULLIF(s.sessions,0),3) AS conv_rate_pct,
       ROUND(100.0*s.sessions/t.s,3)              AS session_share_pct,
       ROUND(100.0*s.conv/NULLIF(t.c,0),3)        AS order_share_pct,
       ROUND((1.0*s.conv/NULLIF(t.c,0))/NULLIF(1.0*s.sessions/t.s,0),3) AS traffic_efficiency,
       ROUND(sp.spend,2) AS spend,
       ROUND(sp.spend/NULLIF(s.conv,0),2) AS spend_per_conversion,
       CASE WHEN (1.0*s.conv/NULLIF(t.c,0))/NULLIF(1.0*s.sessions/t.s,0) < 0.6
            THEN 'REVIEW: low converting traffic' ELSE 'ok' END AS flag
  FROM s
  JOIN mart.dim_campaign c ON c.campaign_key = s.campaign_key
  JOIN sp ON sp.campaign_key = s.campaign_key
 CROSS JOIN tot t
 ORDER BY traffic_efficiency ASC, s.sessions DESC;
