# Case study 4 · Customer retention

> Figures in this document are computed from the warehouse when the file is
> generated, not typed by hand. Data is synthetic. Independent portfolio project.

## Business problem

Acquisition cost is rising (case study 5). When acquisition gets more expensive, retention
stops being a nice-to-have and becomes the thing that determines whether the unit
economics work at all.

## Hypothesis

Repeat purchase behaviour differs materially by acquisition cohort and by customer
segment, and the difference is large enough to target.

## Method

Cohorts are defined by the month of a customer's first completed order. Retention is the
share of that cohort placing an order in each subsequent month. A separate 90-day repeat
measure is used for cohort comparison because it is the same window for every cohort,
unlike "repeated ever", which flatters older cohorts simply by giving them more time.

## Findings

90-day repeat rate by cohort:

| cohort month | new customers | repeated 90d | repeat 90d pct | avg days to second order |
|---|---|---|---|---|
| 202512 | 243 | 208 | 85.60 | 30.30 |
| 202601 | 341 | 211 | 61.88 | 56.80 |
| 202602 | 390 | 136 | 34.87 | 85.50 |
| 202603 | 462 | 150 | 32.47 | 91.60 |
| 202604 | 483 | 117 | 24.22 | 94.40 |
| 202605 | 522 | 116 | 22.22 | 85.60 |
| 202606 | 533 | 90 | 16.89 | 78.60 |
| 202607 | 548 | 75 | 13.69 | 69.10 |
| 202608 | 565 | 97 | 17.17 | 52.30 |
| 202609 | 619 | 95 | 15.35 | 39.10 |
| 202610 | 1,002 | 109 | 10.88 | 24.50 |
| 202611 | 949 | 26 | 2.74 | 11.30 |

Month-one retention by cohort:

| cohort month | cohort size | active customers | retention pct |
|---|---|---|---|
| 202512 | 243 | 127 | 52.26 |
| 202601 | 341 | 96 | 28.15 |
| 202602 | 390 | 65 | 16.67 |
| 202603 | 462 | 55 | 11.90 |
| 202604 | 483 | 45 | 9.32 |
| 202605 | 522 | 49 | 9.39 |
| 202606 | 533 | 34 | 6.38 |
| 202607 | 548 | 32 | 5.84 |
| 202608 | 565 | 40 | 7.08 |
| 202609 | 619 | 52 | 8.40 |
| 202610 | 1,002 | 74 | 7.39 |

By segment:

| segment | buyers | orders per buyer | avg order value | revenue per customer | margin pct |
|---|---|---|---|---|---|
| Retailer | 1,372 | 1.50 | 266,237.53 | 399,550.34 | 8.15 |
| SMB | 2,239 | 1.51 | 126,547.15 | 191,544.57 | 7.47 |
| Independent Professional | 1,011 | 1.47 | 106,760.19 | 157,130.73 | 8.48 |
| Enterprise | 319 | 1.61 | 281,626.21 | 454,663.00 | 7.37 |
| Education | 713 | 1.47 | 120,199.99 | 176,844.02 | 5.63 |
| Healthcare | 556 | 1.49 | 116,417.24 | 173,578.94 | 6.93 |
| Hospitality | 447 | 1.48 | 92,444.99 | 136,495.96 | 8.65 |

The later cohorts have had less time to repeat, so their "repeated ever" figures are
structurally lower. The 90-day measure is the one to read across cohorts, and the final
one or two cohorts should be treated as incomplete rather than as a decline.

## Recommendation

Target the segments with the highest revenue per customer and the lowest orders per buyer
first: those are customers who buy large and buy rarely, where a single additional order
is worth the most.

## Limitations

- Cohorts near the end of the window are incomplete and will mature upward.
- Retention here is transactional only. It cannot distinguish a lapsed customer from one
  on a long natural reorder cycle, which in B2B can be quarterly.
- No contractual or subscription behaviour is modelled.

## Next steps

Build a reorder-cycle model per category so lapse can be defined relative to the expected
cycle rather than a fixed 90 days.
