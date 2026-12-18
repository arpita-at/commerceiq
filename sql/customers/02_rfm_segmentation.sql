-- ============================================================================
-- Business question : Which customers are most valuable, and which are at risk?
-- Grain of result   : one row per customer
-- Interpretation    : RFM quintiles computed with NTILE over the completed
--                     order base.  Recency is inverted so 5 is always best.
-- Stakeholder action: "At risk high value" customers carry the largest
--                     revenue at stake and should be the retention priority.
-- ============================================================================
WITH base AS (
    SELECT o.customer_key,
           MAX(d.full_date)         AS last_order_date,
           COUNT(*)                 AS frequency,
           SUM(o.net_revenue)       AS monetary,
           SUM(o.gross_profit)      AS profit
      FROM mart.fact_orders o
      JOIN mart.dim_date d ON d.date_key = o.date_key
     WHERE o.order_status='completed'
     GROUP BY o.customer_key
), scored AS (
    SELECT b.*,
           (SELECT MAX(full_date) FROM mart.dim_date) - b.last_order_date AS recency_days,
           NTILE(5) OVER (ORDER BY (SELECT MAX(full_date) FROM mart.dim_date) - b.last_order_date DESC) AS r_score,
           NTILE(5) OVER (ORDER BY b.frequency) AS f_score,
           NTILE(5) OVER (ORDER BY b.monetary)  AS m_score
      FROM base b
)
SELECT c.customer_id, c.segment, c.industry, g.city, g.region,
       s.recency_days, s.frequency,
       ROUND(s.monetary,2) AS monetary, ROUND(s.profit,2) AS gross_profit,
       s.r_score, s.f_score, s.m_score,
       (s.r_score + s.f_score + s.m_score) AS rfm_total,
       CASE WHEN s.r_score>=4 AND s.f_score>=4 AND s.m_score>=4 THEN 'Champion'
            WHEN s.r_score>=4 AND s.m_score>=3                  THEN 'Loyal'
            WHEN s.r_score<=2 AND s.m_score>=4                  THEN 'At risk high value'
            WHEN s.r_score<=2                                   THEN 'Lapsing'
            WHEN s.f_score=1  AND s.r_score>=3                  THEN 'New'
            ELSE 'Developing' END AS rfm_segment
  FROM scored s
  JOIN mart.dim_customer c  ON c.customer_key = s.customer_key
  JOIN mart.dim_geography g ON g.geography_key = c.geography_key
 ORDER BY s.monetary DESC;
