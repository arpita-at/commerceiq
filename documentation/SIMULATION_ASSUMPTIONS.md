# Simulation assumptions

Everything in this project is generated. This file states exactly what was seeded, so a
reader can separate what the simulator put in from what the analysis recovered. That
distinction is the whole point: an analysis that "discovers" something nobody planted is
suspicious, and an analysis that cannot recover what was planted does not work.

All values live in `src/generator/config.py`. The seed is `CIQ_RANDOM_SEED`, default
`20261218`. The same seed always produces byte-identical CSVs, asserted by
`tests/test_generator.py::test_generator_is_deterministic`.

## Shape of the business

| Parameter | Value |
|---|---|
| Period | 1 Dec 2025 to 30 Nov 2026, 365 days |
| Customers | 20,000 business accounts |
| Products | 1,000 across 7 categories |
| Campaigns | 100 |
| Sessions | 150,000 |
| Events | 857,808 |
| Orders | 10,453 (9,989 completed, 4.3% cancelled) |
| Order lines | 28,790 |

## Behavioural parameters

| Parameter | Value | Reasoning |
|---|---|---|
| Base session conversion | 5.2% before multipliers | B2B marketplaces run lower than B2C retail |
| Weekend traffic | 0.55x weekday | B2B buying happens in working hours |
| Festive lift | 1.55x in Oct and Nov | Indian festive season |
| Organic growth | 0.80x to 1.30x across the year | a business growing modestly |
| Returning visitor share | 38% | |
| Returning conversion | 1.9x new | established accounts buy with less friction |
| Cancellation rate | 4.3% | |
| Feedback response rate | 42% of completed orders | |

## Segment parameters

AOV multipliers: Enterprise 3.10, Healthcare 1.35, Retailer 1.25, Education 1.10,
SMB 1.00, Hospitality 0.95, Independent Professional 0.62.

Conversion multipliers: Enterprise 1.45, Retailer 1.12, Healthcare 1.05, SMB 1.00,
Education 0.90, Hospitality 0.88, Independent Professional 0.82.

Category margins: Packaging 26-44%, Cleaning 24-41%, Furniture 22-40%, Industrial 20-38%,
Office 18-32%, IT Accessories 12-26%, Electronics 7-17%.

## Planted scenarios

These are the findings the analysis is expected to recover.

| # | Scenario | Parameter | Recovered by |
|---|---|---|---|
| 1 | Mobile checkout abandonment | completion 41% mobile, 77% desktop, 63% tablet | `sql/traffic/02_funnel_by_device.sql`, agent rule AG-01 |
| 2 | Campaigns buying unconverting traffic | 12% of campaigns at 0.28x conversion and 2.4x clicks | `sql/campaigns/02_high_traffic_low_conversion.sql`, AG-02 |
| 3 | Deep discounting destroying margin | 10% of campaigns discount 22-34% | `sql/executive/03_category_contribution.sql`, AG-04 |
| 4 | Rising acquisition cost | 46% CAC inflation across the year | `sql/campaigns/03_cac_trend.sql`, AG-03 |
| 5 | Regional delivery degradation | East on-time 86% to 61% from month 7 | `sql/operations/01_delivery_performance.sql`, AG-05 |
| 6 | Bulk orders carry larger baskets | 2.35x AOV multiplier | `sql/executive/03_category_contribution.sql` |
| 7 | Seasonal category growth | 1.55x on Electronics and IT Accessories in Oct-Nov | executive view |
| 8 | Returning visitors convert better | 1.9x multiplier | `sql/traffic/03_new_vs_returning.sql` |
| 9 | Initiatives behind plan | INIT-03, INIT-04, INIT-07 run at 0.62x | initiative tracker, AG-07 |

## What is deliberately not modelled

Stating the gaps matters as much as stating the parameters.

- **No multi-touch journeys.** Attribution is last touch because the simulator does not
  model a customer touching several campaigns before converting. Any multi-touch analysis
  on this data would be measuring the simulator, not a behaviour.
- **No price elasticity.** Discount depth does not change conversion probability, so this
  data cannot answer whether discounting works, only what it costs.
- **No competitor effects, stock-outs or lead times.**
- **No causal link from delivery to churn.** The two are generated with only a weak
  association. Case study 6 says so explicitly, which is why its recommendation does not
  rest on a churn argument.
- **No seasonality in cost.** Supplier costs are fixed per product all year.

## One number worth explaining

Blended gross margin lands at **7.7%**, which is low for B2B distribution. It is the
product of three parameters interacting: Electronics carries the thinnest margin band
(7-17%), bulk orders multiply quantity by 6 to 40x and concentrate in high-value
categories, and the discount campaigns take a further 22-34% off. The result is realistic
for a marketplace chasing volume and is the condition that makes the margin dilution
finding (AG-04) visible. It was not tuned to be flattering.
