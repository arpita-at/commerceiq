# Data dictionary

Generated from the live `mart` schema on 19 December 2026. This file is produced
by `src/reporting/build_data_dictionary.py` rather than maintained by hand, so it cannot
drift away from the database.

Legend: **PK** primary key, **FK** foreign key, **null** nullable.


## `mart.dim_business_initiative`

**Grain:** one row per tracked business initiative  
**Rows:** 8

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `initiative_key` | integer | PK | no |  |
| 2 | `initiative_id` | text |  | no |  |
| 3 | `initiative_name` | text |  | no |  |
| 4 | `business_objective` | text |  | no |  |
| 5 | `owner_role` | text |  | no |  |
| 6 | `start_date` | date |  | no |  |
| 7 | `end_date` | date |  | no |  |
| 8 | `target_kpi_name` | text |  | no |  |
| 9 | `target_kpi_value` | numeric(14,2) |  | no |  |
| 10 | `budget_inr` | numeric(14,2) |  | no |  |

## `mart.dim_campaign`

**Grain:** one row per marketing campaign  
**Rows:** 100

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `campaign_key` | bigint | PK | no |  |
| 2 | `campaign_id` | text |  | no |  |
| 3 | `campaign_name` | text |  | no |  |
| 4 | `objective` | text |  | no |  |
| 5 | `channel` | text |  | no |  |
| 6 | `start_date` | date |  | no |  |
| 7 | `end_date` | date |  | no |  |
| 8 | `planned_budget_inr` | numeric(14,2) |  | no |  |
| 9 | `target_category` | text |  | yes |  |
| 10 | `target_segment` | text |  | yes |  |
| 11 | `initiative_id` | text |  | yes |  |

## `mart.dim_channel`

**Grain:** one row per traffic acquisition channel  
**Rows:** 7

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `channel_key` | integer | PK | no |  |
| 2 | `channel_name` | text |  | no |  |
| 3 | `channel_group` | text |  | no |  |
| 4 | `is_paid` | boolean |  | no |  |

## `mart.dim_customer`

**Grain:** one row per business customer account  
**Rows:** 20,000

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `customer_key` | bigint | PK | no |  |
| 2 | `customer_id` | text |  | no |  |
| 3 | `segment` | text |  | no |  |
| 4 | `industry` | text |  | no |  |
| 5 | `employee_band` | text |  | no |  |
| 6 | `signup_date` | date |  | no |  |
| 7 | `signup_date_key` | integer | FK | no | `dim_date.date_key` |
| 8 | `acquisition_channel` | text |  | no |  |
| 9 | `acquisition_campaign_id` | text |  | yes |  |
| 10 | `geography_key` | integer |  | no |  |
| 11 | `is_bulk_buyer` | boolean |  | no |  |
| 12 | `credit_terms_days` | smallint |  | no |  |

## `mart.dim_date`

**Grain:** one row per calendar date  
**Rows:** 365

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `date_key` | integer | PK | no |  |
| 2 | `full_date` | date |  | no |  |
| 3 | `day_of_week` | smallint |  | no |  |
| 4 | `day_name` | text |  | no |  |
| 5 | `is_weekend` | boolean |  | no |  |
| 6 | `week_of_year` | smallint |  | no |  |
| 7 | `month_num` | smallint |  | no |  |
| 8 | `month_name` | text |  | no |  |
| 9 | `month_key` | integer |  | no |  |
| 10 | `quarter_num` | smallint |  | no |  |
| 11 | `year_num` | smallint |  | no |  |
| 12 | `fiscal_year` | smallint |  | no |  |
| 13 | `fiscal_quarter` | smallint |  | no |  |
| 14 | `is_festive_season` | boolean |  | no |  |

## `mart.dim_device`

**Grain:** one row per device category  
**Rows:** 3

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `device_key` | integer | PK | no |  |
| 2 | `device_type` | text |  | no |  |

## `mart.dim_geography`

**Grain:** one row per city  
**Rows:** 20

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `geography_key` | integer | PK | no |  |
| 2 | `city` | text |  | no |  |
| 3 | `state` | text |  | no |  |
| 4 | `region` | text |  | no |  |
| 5 | `tier` | smallint |  | no |  |

## `mart.dim_product`

**Grain:** one row per sellable product  
**Rows:** 1,000

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `product_key` | bigint | PK | no |  |
| 2 | `product_id` | text |  | no |  |
| 3 | `product_name` | text |  | no |  |
| 4 | `category` | text |  | no |  |
| 5 | `sub_category` | text |  | no |  |
| 6 | `brand` | text |  | no |  |
| 7 | `unit_price` | numeric(12,2) |  | no |  |
| 8 | `unit_cost` | numeric(12,2) |  | no |  |
| 9 | `is_bulk_eligible` | boolean |  | no |  |
| 10 | `launch_date` | date |  | no |  |

## `mart.fact_campaign_performance`

**Grain:** one row per campaign per day  
**Rows:** 5,513

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `campaign_key` | bigint | PK | no | `dim_campaign.campaign_key` |
| 2 | `date_key` | integer | PK | no | `dim_date.date_key` |
| 3 | `impressions` | integer |  | no |  |
| 4 | `clicks` | integer |  | no |  |
| 5 | `spend_inr` | numeric(14,2) |  | no |  |

## `mart.fact_customer_events`

**Grain:** one row per interaction event within a session  
**Rows:** 857,808

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `event_id` | bigint | PK | no |  |
| 2 | `session_id` | text | FK | no | `fact_sessions.session_id` |
| 3 | `date_key` | integer | FK | no | `dim_date.date_key` |
| 4 | `event_type` | text |  | no |  |
| 5 | `event_ts` | timestamp without time zone |  | no |  |
| 6 | `product_key` | bigint | FK | yes | `dim_product.product_key` |
| 7 | `event_sequence` | smallint |  | no |  |

## `mart.fact_customer_feedback`

**Grain:** one row per feedback submission  
**Rows:** 4,196

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `feedback_id` | bigint | PK | no |  |
| 2 | `order_id` | text | FK | no | `fact_orders.order_id` |
| 3 | `customer_key` | bigint | FK | no | `dim_customer.customer_key` |
| 4 | `date_key` | integer | FK | no | `dim_date.date_key` |
| 5 | `csat_score` | smallint |  | no |  |
| 6 | `raised_support_ticket` | boolean |  | no |  |
| 7 | `ticket_category` | text |  | yes |  |

## `mart.fact_deliveries`

**Grain:** one row per delivered order  
**Rows:** 9,989

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `order_id` | text | PK | no | `fact_orders.order_id` |
| 2 | `date_key` | integer | FK | no | `dim_date.date_key` |
| 3 | `geography_key` | integer | FK | no | `dim_geography.geography_key` |
| 4 | `promised_days` | smallint |  | no |  |
| 5 | `actual_days` | smallint |  | no |  |
| 6 | `delivered_on_time` | boolean |  | no |  |
| 7 | `carrier` | text |  | no |  |

## `mart.fact_initiative_performance`

**Grain:** one row per initiative per month  
**Rows:** 59

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `initiative_key` | integer | PK | no | `dim_business_initiative.initiative_key` |
| 2 | `month_key` | integer | PK | no |  |
| 3 | `target_value` | numeric(14,2) |  | no |  |
| 4 | `actual_value` | numeric(14,2) |  | no |  |
| 5 | `budget_allocated` | numeric(14,2) |  | no |  |
| 6 | `budget_spent` | numeric(14,2) |  | no |  |
| 7 | `milestone_completed` | boolean |  | no |  |

## `mart.fact_order_items`

**Grain:** one row per order line (order_id + product)  
**Rows:** 28,790

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `order_item_id` | bigint | PK | no |  |
| 2 | `order_id` | text | FK | no | `fact_orders.order_id` |
| 3 | `date_key` | integer | FK | no | `dim_date.date_key` |
| 4 | `product_key` | bigint | FK | no | `dim_product.product_key` |
| 5 | `customer_key` | bigint | FK | no | `dim_customer.customer_key` |
| 6 | `quantity` | integer |  | no |  |
| 7 | `unit_price` | numeric(12,2) |  | no |  |
| 8 | `unit_cost` | numeric(12,2) |  | no |  |
| 9 | `line_discount` | numeric(12,2) |  | no |  |
| 10 | `line_gmv` | numeric(14,2) |  | no |  |
| 11 | `line_net_revenue` | numeric(14,2) |  | no |  |
| 12 | `line_cost` | numeric(14,2) |  | no |  |
| 13 | `line_gross_profit` | numeric(14,2) |  | no |  |

## `mart.fact_orders`

**Grain:** one row per order header  
**Rows:** 10,453

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `order_id` | text | PK | no |  |
| 2 | `date_key` | integer | FK | no | `dim_date.date_key` |
| 3 | `order_ts` | timestamp without time zone |  | no |  |
| 4 | `customer_key` | bigint | FK | no | `dim_customer.customer_key` |
| 5 | `session_id` | text | FK | yes | `fact_sessions.session_id` |
| 6 | `channel_key` | integer | FK | no | `dim_channel.channel_key` |
| 7 | `campaign_key` | bigint | FK | yes | `dim_campaign.campaign_key` |
| 8 | `device_key` | integer | FK | no | `dim_device.device_key` |
| 9 | `geography_key` | integer | FK | no | `dim_geography.geography_key` |
| 10 | `is_bulk_order` | boolean |  | no |  |
| 11 | `gross_merchandise_value` | numeric(14,2) |  | no |  |
| 12 | `discount_amount` | numeric(14,2) |  | no |  |
| 13 | `shipping_fee` | numeric(12,2) |  | no |  |
| 14 | `net_revenue` | numeric(14,2) |  | no |  |
| 15 | `total_cost` | numeric(14,2) |  | no |  |
| 16 | `gross_profit` | numeric(14,2) |  | no |  |
| 17 | `order_status` | text |  | no |  |
| 18 | `is_first_order` | boolean |  | no |  |

## `mart.fact_returns`

**Grain:** one row per returned order line  
**Rows:** 1,733

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `return_id` | bigint | PK | no |  |
| 2 | `order_id` | text | FK | no | `fact_orders.order_id` |
| 3 | `product_key` | bigint | FK | no | `dim_product.product_key` |
| 4 | `date_key` | integer | FK | no | `dim_date.date_key` |
| 5 | `return_reason` | text |  | no |  |
| 6 | `quantity_returned` | integer |  | no |  |
| 7 | `refund_amount` | numeric(14,2) |  | no |  |

## `mart.fact_sessions`

**Grain:** one row per website session  
**Rows:** 150,000

| # | Column | Type | Key | Null | References |
|---|---|---|---|---|---|
| 1 | `session_id` | text | PK | no |  |
| 2 | `date_key` | integer | FK | no | `dim_date.date_key` |
| 3 | `customer_key` | bigint | FK | yes | `dim_customer.customer_key` |
| 4 | `channel_key` | integer | FK | no | `dim_channel.channel_key` |
| 5 | `campaign_key` | bigint | FK | yes | `dim_campaign.campaign_key` |
| 6 | `device_key` | integer | FK | no | `dim_device.device_key` |
| 7 | `geography_key` | integer | FK | no | `dim_geography.geography_key` |
| 8 | `is_returning` | boolean |  | no |  |
| 9 | `session_start` | timestamp without time zone |  | no |  |
| 10 | `duration_seconds` | integer |  | no |  |
| 11 | `page_views` | smallint |  | no |  |
| 12 | `viewed_product` | boolean |  | no |  |
| 13 | `added_to_cart` | boolean |  | no |  |
| 14 | `reached_checkout` | boolean |  | no |  |
| 15 | `converted` | boolean |  | no |  |

## Operations schema


### `ops.dq_results`

| Column | Type |
|---|---|
| `dq_id` | bigint |
| `run_id` | bigint |
| `test_name` | text |
| `test_category` | text |
| `passed` | boolean |
| `observed_value` | numeric |
| `threshold_value` | numeric |
| `detail` | text |
| `checked_at` | timestamp without time zone |

### `ops.pipeline_audit`

| Column | Type |
|---|---|
| `run_id` | bigint |
| `pipeline_step` | text |
| `started_at` | timestamp without time zone |
| `finished_at` | timestamp without time zone |
| `duration_seconds` | numeric |
| `source_records` | bigint |
| `loaded_records` | bigint |
| `rejected_records` | bigint |
| `status` | text |
| `message` | text |

### `ops.quarantine`

| Column | Type |
|---|---|
| `quarantine_id` | bigint |
| `run_id` | bigint |
| `source_table` | text |
| `reason` | text |
| `payload` | jsonb |
| `created_at` | timestamp without time zone |