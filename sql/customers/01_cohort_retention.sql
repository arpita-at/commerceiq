-- ============================================================================
-- Business question : Do customers come back, and are newer cohorts retaining
--                     better or worse than older ones?
-- Grain of result   : one row per acquisition cohort month per months-since
-- Interpretation    : cohort is the month of the customer's first completed
--                     order.  retention_pct is active buyers in that month as
--                     a share of the cohort's original size.
-- Stakeholder action: a cohort whose month-1 retention falls below the
--                     trailing average signals an onboarding or experience
--                     problem introduced in that month.
-- ============================================================================
WITH first_order AS (
    SELECT o.customer_key,
           MIN(d.month_key) AS cohort_month
      FROM mart.fact_orders o
      JOIN mart.dim_date d ON d.date_key = o.date_key
     WHERE o.order_status='completed'
     GROUP BY o.customer_key
), activity AS (
    SELECT DISTINCT o.customer_key, d.month_key
      FROM mart.fact_orders o
      JOIN mart.dim_date d ON d.date_key = o.date_key
     WHERE o.order_status='completed'
), sized AS (
    SELECT cohort_month, COUNT(*) AS cohort_size FROM first_order GROUP BY cohort_month
)
SELECT f.cohort_month,
       s.cohort_size,
       (EXTRACT(YEAR FROM to_date(a.month_key::text,'YYYYMM'))*12
        + EXTRACT(MONTH FROM to_date(a.month_key::text,'YYYYMM')))
     - (EXTRACT(YEAR FROM to_date(f.cohort_month::text,'YYYYMM'))*12
        + EXTRACT(MONTH FROM to_date(f.cohort_month::text,'YYYYMM'))) AS months_since,
       COUNT(DISTINCT a.customer_key) AS active_customers,
       ROUND(100.0*COUNT(DISTINCT a.customer_key)/s.cohort_size,2) AS retention_pct
  FROM first_order f
  JOIN activity a ON a.customer_key = f.customer_key
  JOIN sized s    ON s.cohort_month = f.cohort_month
 GROUP BY f.cohort_month, s.cohort_size, 3
 ORDER BY f.cohort_month, months_since;
