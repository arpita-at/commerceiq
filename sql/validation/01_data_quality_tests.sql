-- ============================================================================
-- Data quality test suite.  Every row is one assertion.  passed=false is a
-- defect that must be investigated before any number is published.
-- ============================================================================
WITH t AS (
  SELECT 'orphan_orders_without_customer' AS test_name, 'referential' AS category,
         (SELECT COUNT(*) FROM mart.fact_orders o
            LEFT JOIN mart.dim_customer c ON c.customer_key=o.customer_key
           WHERE c.customer_key IS NULL)::numeric AS observed, 0::numeric AS threshold
  UNION ALL
  SELECT 'orphan_items_without_order','referential',
         (SELECT COUNT(*) FROM mart.fact_order_items i
            LEFT JOIN mart.fact_orders o ON o.order_id=i.order_id
           WHERE o.order_id IS NULL),0
  UNION ALL
  SELECT 'duplicate_order_ids','uniqueness',
         (SELECT COUNT(*) FROM (SELECT order_id FROM mart.fact_orders
                                 GROUP BY order_id HAVING COUNT(*)>1) x),0
  UNION ALL
  SELECT 'duplicate_session_ids','uniqueness',
         (SELECT COUNT(*) FROM (SELECT session_id FROM mart.fact_sessions
                                 GROUP BY session_id HAVING COUNT(*)>1) x),0
  UNION ALL
  SELECT 'duplicate_order_item_lines','uniqueness',
         (SELECT COUNT(*) FROM (SELECT order_id,product_key FROM mart.fact_order_items
                                 GROUP BY 1,2 HAVING COUNT(*)>1) x),0
  UNION ALL
  SELECT 'negative_revenue_orders','validity',
         (SELECT COUNT(*) FROM mart.fact_orders WHERE net_revenue < 0),0
  UNION ALL
  SELECT 'discount_exceeds_gmv','validity',
         (SELECT COUNT(*) FROM mart.fact_orders WHERE discount_amount > gross_merchandise_value),0
  UNION ALL
  SELECT 'cost_above_price_on_line','validity',
         (SELECT COUNT(*) FROM mart.fact_order_items WHERE unit_cost >= unit_price),0
  UNION ALL
  SELECT 'orders_outside_date_dimension','completeness',
         (SELECT COUNT(*) FROM mart.fact_orders o
            LEFT JOIN mart.dim_date d ON d.date_key=o.date_key WHERE d.date_key IS NULL),0
  UNION ALL
  SELECT 'clicks_exceed_impressions','validity',
         (SELECT COUNT(*) FROM mart.fact_campaign_performance WHERE clicks > impressions),0
  UNION ALL
  SELECT 'returns_without_delivery','consistency',
         (SELECT COUNT(*) FROM mart.fact_returns r
            LEFT JOIN mart.fact_deliveries d ON d.order_id=r.order_id WHERE d.order_id IS NULL),0
  UNION ALL
  SELECT 'funnel_logic_violation','consistency',
         (SELECT COUNT(*) FROM mart.fact_sessions
           WHERE (converted AND NOT reached_checkout)
              OR (reached_checkout AND NOT added_to_cart)
              OR (added_to_cart AND NOT viewed_product)),0
  UNION ALL
  SELECT 'order_header_vs_lines_revenue_gap','reconciliation',
         (SELECT COALESCE(ROUND(ABS(SUM(o.net_revenue - o.shipping_fee) - SUM(li.rev)),2),0)
            FROM mart.fact_orders o
            JOIN (SELECT order_id, SUM(line_net_revenue) rev
                    FROM mart.fact_order_items GROUP BY order_id) li ON li.order_id=o.order_id),1.00
  UNION ALL
  SELECT 'purchase_events_vs_orders','reconciliation',
         (SELECT ABS((SELECT COUNT(*) FROM mart.fact_customer_events WHERE event_type='purchase')
                   - (SELECT COUNT(*) FROM mart.fact_orders))),0
  UNION ALL
  SELECT 'customers_with_future_signup','validity',
         (SELECT COUNT(*) FROM mart.dim_customer c
            JOIN mart.dim_date d ON d.date_key=c.signup_date_key
           WHERE d.full_date > (SELECT MAX(full_date) FROM mart.dim_date)),0
)
SELECT test_name, category, observed, threshold,
       (observed <= threshold) AS passed
  FROM t ORDER BY passed, category, test_name;
