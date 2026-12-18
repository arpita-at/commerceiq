-- Business question : What share of each month's new customers buy again
--                     within 90 days?
-- Grain             : one row per acquisition month
-- Action            : a falling 90-day repeat rate is an early warning that
--                     shows up in revenue two quarters later.
WITH firsts AS (
    SELECT o.customer_key, MIN(d.full_date) AS first_date
      FROM mart.fact_orders o JOIN mart.dim_date d ON d.date_key=o.date_key
     WHERE o.order_status='completed' GROUP BY o.customer_key
), repeats AS (
    SELECT f.customer_key, f.first_date,
           MIN(d.full_date) FILTER (WHERE d.full_date > f.first_date) AS second_date
      FROM firsts f
      JOIN mart.fact_orders o ON o.customer_key=f.customer_key
      JOIN mart.dim_date d ON d.date_key=o.date_key AND d.full_date > f.first_date
     WHERE o.order_status='completed'
     GROUP BY f.customer_key, f.first_date
)
SELECT to_char(f.first_date,'YYYYMM')::int AS cohort_month,
       COUNT(*) AS new_customers,
       COUNT(r.second_date) AS repeated_ever,
       COUNT(*) FILTER (WHERE r.second_date IS NOT NULL
                          AND r.second_date - f.first_date <= 90) AS repeated_90d,
       ROUND(100.0*COUNT(*) FILTER (WHERE r.second_date IS NOT NULL
                          AND r.second_date - f.first_date <= 90)/COUNT(*),2) AS repeat_90d_pct,
       ROUND(AVG(r.second_date - f.first_date),1) AS avg_days_to_second_order
  FROM firsts f LEFT JOIN repeats r ON r.customer_key=f.customer_key
 GROUP BY 1 ORDER BY 1;
