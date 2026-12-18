# Case study 6 · Customer experience and operations

> Figures in this document are computed from the warehouse when the file is
> generated, not typed by hand. Data is synthetic. Independent portfolio project.

## Business problem

Delivery performance has degraded in one region. The proposal on the table is a logistics
investment justified on the grounds that late delivery causes churn. That justification
needs testing before it is funded.

## Hypothesis

Late delivery is associated with lower satisfaction and lower repeat purchase. The size of
each effect determines whether the business case holds.

## Findings

On-time delivery by region and month:

| month key | East | North | South | West |
|---|---|---|---|---|
| 202512 | 85.5 | 87.0 | 92.4 | 93.3 |
| 202601 | 82.8 | 96.9 | 92.5 | 94.1 |
| 202602 | 83.3 | 94.7 | 93.2 | 94.2 |
| 202603 | 89.5 | 91.9 | 91.1 | 91.7 |
| 202604 | 90.7 | 91.8 | 97.4 | 94.6 |
| 202605 | 83.3 | 95.7 | 92.5 | 92.4 |
| 202606 | 85.9 | 92.3 | 95.9 | 92.2 |
| 202607 | 61.9 | 94.9 | 90.5 | 98.3 |
| 202608 | 57.0 | 90.5 | 94.1 | 95.0 |
| 202609 | 58.8 | 95.1 | 93.0 | 92.4 |
| 202610 | 62.2 | 91.6 | 93.3 | 95.5 |
| 202611 | 59.6 | 91.4 | 93.1 | 92.0 |

*On-time percentage by region and month.*

**East** is the weakest region at **72.6%** on time across the
period, against **93.2%** for the others.

Delivery outcome against customer response:

| delivery outcome | orders | avg csat | feedback count | support ticket pct | repeat 90d pct | revenue |
|---|---|---|---|---|---|---|
| Late | 1,190 | 2.69 | 486 | 57.61 | 22.52 | 197,276,108.93 |
| On time | 8,799 | 4.24 | 3,710 | 9.97 | 24.45 | 1,367,285,289.31 |

Late deliveries score **2.69** CSAT against
**4.24** on time, and raise support tickets at
**57.6%** against **10.0%**.

**The 90-day repeat rate differs by only 1.9 points**
(22.5% against 24.4%).

Returns by category:

| category | units | units returned | unit return rate pct | value return rate pct | return adjusted margin pct |
|---|---|---|---|---|---|
| Packaging Materials | 20,140 | 779 | 3.87 | 7.53 | 14.19 |
| Industrial Supplies | 33,625 | 1,476 | 4.39 | 4.46 | 14.75 |
| IT Accessories | 54,584 | 2,159 | 3.96 | 4.26 | 6.12 |
| Cleaning Supplies | 29,937 | 1,086 | 3.63 | 3.52 | 18.54 |
| Electronics | 40,612 | 1,225 | 3.02 | 3.38 | -2.18 |
| Furniture | 15,544 | 521 | 3.35 | 3.06 | 16.33 |
| Office Supplies | 60,542 | 1,900 | 3.14 | 2.50 | 13.98 |

## The honest conclusion

**This is observational, not causal, and the distinction changes the recommendation.**

Late deliveries are not randomly assigned. They concentrate in specific regions and months
that differ from the rest of the business in other ways: customer mix, order profile,
carrier availability. Any of those could drive both the lateness and the repeat behaviour.

What the data supports: late delivery has a large, immediate and unambiguous effect on how
customers feel, worth 1.55 CSAT points and a
5.8x increase in support
contact, which carries a real and measurable cost to serve.

What the data does not support: a claim that fixing delivery recovers a large amount of
retained revenue. The measured repeat gap is small.

## Recommendation

Fund the East fix on the service level breach and the support cost, both of which are
directly measured here. Do not fund it on a churn argument this analysis cannot support.
INR 19.73 Cr of revenue sits on late deliveries, which sizes the exposure, but
exposure is not the same as revenue at risk.

## Next steps

Run a controlled test: upgrade carrier service on a random subset of East orders and
measure repeat purchase against a holdout. That converts the association into an estimate
a business case can rest on.
