# KPI definitions

One definition per measure, with the formula, the source and the decision behind it.
Anything not written down here is not a defined measure and should not appear in a review.

## The rule that governs all of them

**Every ratio is `sum(numerator) / sum(denominator)`.** Never the mean of per-row
percentages. A mean of rates weights a day with 10 sessions the same as a day with 10,000,
which produces a number that is wrong in a way nobody notices.

This is enforced, not just documented:
`tests/test_kpi_calculations.py::test_conversion_is_weighted_not_averaged` asserts that the
weighted and naive figures differ, so the test would fail if someone switched to an average.

## Revenue and profitability

| Measure | Formula | Source | Decisions |
|---|---|---|---|
| GMV | `sum(gross_merchandise_value)` | fact_orders | before discount, including shipping |
| Net revenue | `GMV - discount + shipping_fee` | fact_orders | completed orders only |
| Gross profit | `net_revenue - total_cost` | fact_orders | product cost only; marketing is not a COGS |
| Gross margin % | `gross_profit / net_revenue` | fact_orders | weighted |
| Contribution after spend | `gross_profit - marketing_spend` | derived | the number that says whether growth paid |
| Average order value | `net_revenue / orders` | fact_orders | completed only |
| Discount rate % | `discount / GMV` | fact_orders | against GMV, not net revenue |
| Return-adjusted margin | `(gross_profit - refunds) / net_revenue` | + fact_returns | the honest category margin |

## Traffic and conversion

| Measure | Formula | Decisions |
|---|---|---|
| Session conversion % | `orders / sessions` | weighted across the period |
| Product view rate | `product_views / sessions` | |
| Cart rate | `add_to_cart / product_views` | conditional on the prior step |
| Checkout rate | `reached_checkout / add_to_cart` | conditional |
| Checkout completion % | `purchases / reached_checkout` | isolates the payment step from browsing |
| Abandoned checkouts | `reached_checkout - purchases` | |

Every funnel rate is conditional on the step before it. A cumulative rate hides where the
loss happens, which is the only thing the funnel is for.

## Marketing

| Measure | Formula | Decisions |
|---|---|---|
| CTR % | `clicks / impressions` | |
| CPC | `spend / clicks` | |
| ROAS | `attributed_revenue / spend` | last touch on the converting session |
| CPA | `spend / acquired customers` | |
| CAC | `paid_spend / first orders attributed to a paid campaign` | **organic excluded from the denominator** |
| Traffic efficiency | `order share / session share` | below 0.6 flags, with a volume guard |

**Why CAC excludes organic.** Dividing total paid spend by all new customers, organic
included, is the most common way this metric gets flattered. A business with strong organic
acquisition can show a falling CAC while every paid channel gets more expensive.
`tests/test_kpi_calculations.py::test_cac_denominator_excludes_organic` asserts the paid
count is a strict subset.

**Why traffic efficiency has a volume guard.** The ratio is unstable at low volume: one
order moves a 50-session campaign by two points of share. Campaigns must clear 300 sessions
and INR 5 lakh of spend before being flagged. Campaigns that breach the ratio but fail the
guard are reported as suppressed, not hidden.

## Customers

| Measure | Formula | Decisions |
|---|---|---|
| Activation rate | `buyers / registered accounts` | |
| Orders per buyer | `orders / distinct buyers` | |
| Revenue per customer | `net_revenue / distinct buyers` | historical, not predictive |
| 90-day repeat rate | `customers ordering again within 90 days / new customers in cohort` | same window for every cohort |
| Cohort retention % | `active customers in month N / original cohort size` | cohort is first completed order month |
| RFM score | NTILE(5) on recency, frequency, monetary | recency inverted so 5 is always best |

**Why 90 days and not "repeated ever".** "Repeated ever" gives older cohorts more time and
makes retention look like it is declining when it is only immature. A fixed window is
comparable across cohorts. The most recent one or two cohorts are still incomplete and
should be read as such.

## Operations

| Measure | Formula | Decisions |
|---|---|---|
| On-time delivery % | `on-time deliveries / all deliveries` | 85% service level |
| Average slippage | `mean(actual_days - promised_days)` | negative is early |
| Unit return rate | `units returned / units sold` | |
| Value return rate | `refunds / net revenue` | the one that matters commercially |
| CSAT | `mean(csat_score)` | 1 to 5, 42% response rate |
| Support ticket rate | `tickets / feedback responses` | denominator is responses, not orders |

## Governance

| Measure | Formula | Decisions |
|---|---|---|
| Initiative attainment | `cumulative actual / cumulative target` | |
| Budget utilisation | `budget spent / budget allocated` | |
| RAG status | Green ≥ 95%, Amber 80-95%, Red < 80% | one rule, applied identically in console, Excel and Power BI |
| Plan attainment | `actual / annual operating plan` | plan is a documented assumption in config |

## Exclusions applied throughout

- Cancelled orders are excluded from every revenue, margin and conversion measure.
- Anonymous sessions that convert are resolved to a customer account at order time.
- Campaign attribution is blank for organic traffic and stays blank; it is never
  defaulted to zero, which would silently attribute organic orders to a campaign.
