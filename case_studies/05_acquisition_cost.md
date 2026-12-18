# Case study 5 · Rising acquisition cost

> Figures in this document are computed from the warehouse when the file is
> generated, not typed by hand. Data is synthetic. Independent portfolio project.

## Business problem

Marketing spend is growing. Whether that is a problem depends entirely on whether the cost
of acquiring a customer is growing faster than what that customer is worth.

## Method

CAC is paid spend in the month divided by first orders attributed to a paid campaign in
that month. Organic acquisitions are deliberately excluded from the denominator. Including
them is the most common way this metric gets flattered: organic volume makes paid
acquisition look cheap.

The test suite asserts that the paid denominator is a strict subset of all new customers
(`test_cac_denominator_excludes_organic`), so this cannot silently regress.

## Findings

| month key | paid spend | paid new customers | cac | avg order value | cac to aov | cac 3m rolling |
|---|---|---|---|---|---|---|
| 202512 | 1,939,753.91 | 48 | 40,411.54 | 142,872.00 | 0.28 | 40,411.54 |
| 202601 | 3,509,835.99 | 90 | 38,998.18 | 180,284.83 | 0.22 | 39,704.86 |
| 202602 | 4,646,648.39 | 138 | 33,671.37 | 168,472.96 | 0.20 | 37,693.69 |
| 202603 | 2,604,963.44 | 172 | 15,145.14 | 143,076.79 | 0.11 | 29,271.56 |
| 202604 | 3,944,083.62 | 189 | 20,868.17 | 131,730.02 | 0.16 | 23,228.22 |
| 202605 | 8,775,572.33 | 201 | 43,659.56 | 124,093.43 | 0.35 | 26,557.62 |
| 202606 | 6,462,275.06 | 208 | 31,068.63 | 131,478.98 | 0.24 | 31,865.45 |
| 202607 | 11,253,636.33 | 206 | 54,629.30 | 152,293.62 | 0.36 | 43,119.17 |
| 202608 | 10,070,280.40 | 228 | 44,167.90 | 157,004.44 | 0.28 | 43,288.61 |
| 202609 | 11,930,193.51 | 242 | 49,298.32 | 149,490.99 | 0.33 | 49,365.17 |
| 202610 | 10,473,770.35 | 480 | 21,820.35 | 178,036.15 | 0.12 | 38,428.86 |
| 202611 | 8,220,376.28 | 418 | 19,665.97 | 183,071.77 | 0.11 | 30,261.55 |

CAC moved from **INR 40,412** to **INR 19,666**, a change of
**-51.3%**. Over the same period average order value moved
+28.1%.

Channel economics, which is where a blended number hides the real story:

| channel name | sessions | session conv pct | net revenue | revenue per session | margin pct |
|---|---|---|---|---|---|
| Organic Search | 40,588 | 7.62 | 529,544,471.69 | 13,046.82 | 8.01 |
| Direct | 23,861 | 10.38 | 384,637,185.60 | 16,119.91 | 8.77 |
| Email | 18,093 | 11.31 | 276,043,364.70 | 15,256.92 | 5.80 |
| Paid Search | 31,495 | 5.05 | 195,495,658.59 | 6,207.20 | 7.47 |
| Referral | 7,529 | 8.25 | 77,691,380.57 | 10,318.95 | 6.91 |
| Marketplace Promotions | 11,823 | 2.97 | 58,241,310.23 | 4,926.10 | 8.00 |
| Social Media | 16,611 | 1.64 | 42,908,026.86 | 2,583.11 | 7.36 |

## Recommendation

Do not react to the blended number. A blended CAC rise has two very different causes: every
channel getting more expensive, or the mix shifting toward an expensive channel. The fix
differs completely. Split CAC by channel before any budget decision.

## Limitations

- Monthly attribution of spend to acquisition assumes customers convert in the month they
  are acquired, which compresses longer B2B consideration cycles.
- Does not account for lifetime value, so payback cannot be computed from this alone.

## Next steps

Pair CAC with cohort LTV from case study 4 to compute payback period by channel.
