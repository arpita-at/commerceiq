-- ============================================================================
-- Business question : Which product categories carry revenue and which carry
--                     profit, and are they the same categories?
-- Grain of result   : one row per category
-- Interpretation    : revenue share and profit share are computed against the
--                     completed-order total.  A category whose profit share is
--                     materially below its revenue share is diluting margin.
-- Stakeholder action: categories with negative share_gap below -3 points are
--                     candidates for a pricing or discount review.
-- ============================================================================
WITH line AS (
    SELECT p.category,
           SUM(i.line_net_revenue)  AS net_revenue,
           SUM(i.line_gross_profit) AS gross_profit,
           SUM(i.quantity)          AS units,
           COUNT(DISTINCT i.order_id) AS orders
      FROM mart.fact_order_items i
      JOIN mart.fact_orders o  ON o.order_id = i.order_id
      JOIN mart.dim_product p  ON p.product_key = i.product_key
     WHERE o.order_status = 'completed'
     GROUP BY p.category
), tot AS (SELECT SUM(net_revenue) r, SUM(gross_profit) g FROM line)
SELECT l.category,
       l.orders, l.units,
       ROUND(l.net_revenue,2)  AS net_revenue,
       ROUND(l.gross_profit,2) AS gross_profit,
       ROUND(100.0*l.gross_profit/NULLIF(l.net_revenue,0),2) AS margin_pct,
       ROUND(100.0*l.net_revenue/t.r,2)                      AS revenue_share_pct,
       ROUND(100.0*l.gross_profit/t.g,2)                     AS profit_share_pct,
       ROUND(100.0*l.gross_profit/t.g - 100.0*l.net_revenue/t.r,2) AS share_gap_pts,
       RANK() OVER (ORDER BY l.net_revenue DESC) AS revenue_rank,
       RANK() OVER (ORDER BY l.gross_profit DESC) AS profit_rank
  FROM line l CROSS JOIN tot t
 ORDER BY l.net_revenue DESC;
