-- ============================================================================
-- Business question : Which campaigns return the most revenue and profit per
--                     rupee of spend, and which should lose budget?
-- Grain of result   : one row per campaign
-- Interpretation    : ROAS is total attributed net revenue divided by total
--                     spend, a weighted ratio.  Never the mean of daily ROAS.
--                     Attribution is last-touch on the converting session.
-- Stakeholder action: campaigns in the bottom quartile of ROAS with above
--                     median spend are the budget reallocation shortlist.
-- ============================================================================
WITH spend AS (
    SELECT campaign_key,
           SUM(impressions) AS impressions,
           SUM(clicks)      AS clicks,
           SUM(spend_inr)   AS spend
      FROM mart.fact_campaign_performance
     GROUP BY campaign_key
), rev AS (
    SELECT o.campaign_key,
           COUNT(*)                         AS orders,
           COUNT(DISTINCT o.customer_key)   AS customers,
           SUM(o.net_revenue)               AS net_revenue,
           SUM(o.gross_profit)              AS gross_profit
      FROM mart.fact_orders o
     WHERE o.order_status = 'completed' AND o.campaign_key IS NOT NULL
     GROUP BY o.campaign_key
), sess AS (
    SELECT campaign_key, COUNT(*) AS sessions
      FROM mart.fact_sessions WHERE campaign_key IS NOT NULL GROUP BY campaign_key
)
SELECT c.campaign_id, c.campaign_name, c.objective, c.channel,
       sp.impressions, sp.clicks, se.sessions,
       COALESCE(r.orders,0) AS orders,
       ROUND(100.0*sp.clicks/NULLIF(sp.impressions,0),3)        AS ctr_pct,
       ROUND(sp.spend/NULLIF(sp.clicks,0),2)                    AS cost_per_click,
       ROUND(sp.spend,2)                                        AS spend,
       ROUND(COALESCE(r.net_revenue,0),2)                       AS attributed_revenue,
       ROUND(COALESCE(r.gross_profit,0),2)                      AS attributed_gross_profit,
       ROUND(COALESCE(r.net_revenue,0)/NULLIF(sp.spend,0),2)    AS roas,
       ROUND((COALESCE(r.gross_profit,0)-sp.spend)/NULLIF(sp.spend,0),3) AS profit_roi,
       ROUND(sp.spend/NULLIF(r.customers,0),2)                  AS cost_per_acquisition,
       ROUND(100.0*COALESCE(r.orders,0)/NULLIF(se.sessions,0),3) AS campaign_conv_pct,
       ROUND(COALESCE(r.gross_profit,0) - sp.spend, 2)          AS contribution_after_spend,
       NTILE(4) OVER (ORDER BY COALESCE(r.net_revenue,0)/NULLIF(sp.spend,0)) AS roas_quartile,
       DENSE_RANK() OVER (ORDER BY COALESCE(r.net_revenue,0)/NULLIF(sp.spend,0) DESC) AS roas_rank
  FROM mart.dim_campaign c
  JOIN spend sp ON sp.campaign_key = c.campaign_key
  LEFT JOIN rev  r ON r.campaign_key = c.campaign_key
  LEFT JOIN sess se ON se.campaign_key = c.campaign_key
 ORDER BY roas DESC NULLS LAST;
