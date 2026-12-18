# Case study 3 · Revenue growth decomposition

> Figures in this document are computed from the warehouse when the file is
> generated, not typed by hand. Data is synthetic. Independent portfolio project.

## Business problem

Revenue moves every month and the monthly review spends its time arguing about why.
Without a decomposition, the explanation defaults to whoever speaks most confidently.

## Hypothesis

Each month's revenue movement can be split cleanly into a volume component and a basket
component, and the split points at a different owner in each case.

## Method

A volume and rate bridge. The volume effect holds average order value at the prior month
and flexes order count. The AOV effect holds order count at the current month and flexes
average order value.

```
volume_effect = (orders_now - orders_prior) x aov_prior
aov_effect    = orders_now x (aov_now - aov_prior)
```

The two sum exactly to the revenue delta. That identity is asserted in the test suite
(`test_growth_decomposition_bridge_closes`), so a bridge that stops closing fails CI
rather than quietly misleading a review.

## Findings

| month key | prior revenue | current revenue | revenue delta | volume effect | aov effect | primary driver |
|---|---|---|---|---|---|---|
| 202601 | 90,866,590 | 110,514,602 | 19,648,012 | -3,286,056 | 22,934,068 | AOV-led |
| 202602 | 110,514,602 | 101,757,669 | -8,756,933 | -1,622,563 | -7,134,369 | AOV-led |
| 202603 | 101,757,669 | 103,301,442 | 1,543,773 | 19,879,810 | -18,336,036 | volume-led |
| 202604 | 103,301,442 | 92,211,016 | -11,090,426 | -3,147,689 | -7,942,737 | AOV-led |
| 202605 | 92,211,016 | 90,836,388 | -1,374,628 | 4,215,361 | -5,589,989 | AOV-led |
| 202606 | 90,836,388 | 101,896,210 | 11,059,822 | 5,336,017 | 5,723,805 | AOV-led |
| 202607 | 101,896,210 | 117,418,383 | 15,522,173 | -525,916 | 16,048,089 | AOV-led |
| 202608 | 117,418,383 | 124,818,534 | 7,400,150 | 3,655,047 | 3,745,103 | AOV-led |
| 202609 | 124,818,534 | 127,067,343 | 2,248,809 | 8,635,244 | -6,386,435 | volume-led |
| 202610 | 127,067,343 | 250,318,820 | 123,251,477 | 83,116,991 | 40,134,486 | volume-led |
| 202611 | 250,318,820 | 253,554,401 | 3,235,581 | -3,738,759 | 6,974,340 | AOV-led |

Across 11 month-on-month movements, **8 were AOV-led and 3 volume-led**.
This business moves on basket size more than on traffic.

The largest decline was 202604 at -INR 1.11 Cr, driven
primarily by the AOV component. The largest increase
was 202610 at INR 12.33 Cr.

Category mix explains part of it:

| category | net revenue | revenue share pct | profit share pct | share gap pts | margin pct |
|---|---|---|---|---|---|
| Electronics | 899,436,791.84 | 57.50 | 9.01 | -48.49 | 1.20 |
| IT Accessories | 208,902,872.10 | 13.35 | 18.13 | 4.77 | 10.38 |
| Industrial Supplies | 172,507,992.74 | 11.03 | 27.69 | 16.66 | 19.21 |
| Furniture | 135,342,444.35 | 8.65 | 21.93 | 13.28 | 19.39 |
| Office Supplies | 84,841,000.20 | 5.42 | 11.69 | 6.26 | 16.48 |
| Packaging Materials | 34,105,017.81 | 2.18 | 6.19 | 4.01 | 21.72 |
| Cleaning Supplies | 29,154,796.11 | 1.86 | 5.37 | 3.51 | 22.05 |

## Recommendation

Route each month's variance to the owner the decomposition implies. A volume-led decline
belongs to demand generation. An AOV-led decline belongs to category, pricing and
discounting. The current monthly review does not make that distinction and so produces
actions aimed at the wrong lever.

## Limitations

- The bridge is two-factor. It does not isolate mix within AOV, so a shift toward a
  cheaper category and a price cut look the same.
- Month boundaries are arbitrary relative to purchase cycles in a B2B context.

## Next steps

Extend to a three-factor bridge separating category mix from price within the AOV effect.
