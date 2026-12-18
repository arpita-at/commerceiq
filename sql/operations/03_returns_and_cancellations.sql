-- Business question : Which categories lose the most to returns?
-- Grain             : one row per category
-- Action            : return-adjusted margin is the number that matters for
--                     category profitability, not headline margin.
WITH sold AS (
    SELECT p.category, SUM(i.line_net_revenue) rev, SUM(i.line_gross_profit) gp,
           SUM(i.quantity) units
      FROM mart.fact_order_items i
      JOIN mart.fact_orders o ON o.order_id=i.order_id AND o.order_status='completed'
      JOIN mart.dim_product p ON p.product_key=i.product_key
     GROUP BY p.category
), ret AS (
    SELECT p.category, SUM(r.refund_amount) refunds, SUM(r.quantity_returned) qty
      FROM mart.fact_returns r JOIN mart.dim_product p ON p.product_key=r.product_key
     GROUP BY p.category
)
SELECT s.category, s.units, ROUND(s.rev,2) net_revenue,
       COALESCE(ret.qty,0) units_returned,
       ROUND(COALESCE(ret.refunds,0),2) refunds,
       ROUND(100.0*COALESCE(ret.qty,0)/NULLIF(s.units,0),2) AS unit_return_rate_pct,
       ROUND(100.0*COALESCE(ret.refunds,0)/NULLIF(s.rev,0),2) AS value_return_rate_pct,
       ROUND(s.gp,2) gross_profit,
       ROUND(s.gp - COALESCE(ret.refunds,0),2) AS return_adjusted_profit,
       ROUND(100.0*(s.gp-COALESCE(ret.refunds,0))/NULLIF(s.rev,0),2) AS return_adjusted_margin_pct
  FROM sold s LEFT JOIN ret ON ret.category=s.category
 ORDER BY value_return_rate_pct DESC;
