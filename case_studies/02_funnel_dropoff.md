# Case study 2 · Customer funnel drop-off

> Figures in this document are computed from the warehouse when the file is
> generated, not typed by hand. Data is synthetic. Independent portfolio project.

## Business problem

Session conversion is 6.97%. Leadership wants it higher
and the default proposal is to buy more traffic. Before spending on traffic, it is worth
knowing whether the problem is traffic at all.

## Hypothesis

The funnel has one dominant bottleneck rather than uniform leakage, and it can be
localised to a step, a device or a channel.

## Data required

`fact_sessions` funnel flags, `dim_device`, `dim_channel`.
`sql/traffic/01_conversion_funnel.sql` and `02_funnel_by_device.sql`.

## Method

Each funnel stage is conditional on the one before it, so the step rate is what matters,
not the cumulative rate. A stage converting at 40% is worth more attention than one at 90%
even if the 90% stage sits earlier and has more absolute volume behind it.

## Findings

Overall funnel:

| stage | sessions at stage | step conversion pct | step dropoff pct | cumulative pct |
|---|---|---|---|---|
| Session | 150,000 | 100.00 | 0.00 | 100.00 |
| Product view | 103,599 | 69.07 | 30.93 | 69.07 |
| Add to cart | 23,014 | 22.21 | 77.79 | 15.34 |
| Checkout | 15,074 | 65.50 | 34.50 | 10.05 |
| Purchase | 10,453 | 69.34 | 30.66 | 6.97 |

By device:

| device type | sessions | product view pct | cart pct | checkout pct | checkout completion pct | abandoned checkouts |
|---|---|---|---|---|---|---|
| Mobile | 60,155 | 69.10 | 22.32 | 65.31 | 47.44 | 3,184 |
| Tablet | 12,293 | 68.84 | 22.16 | 65.76 | 74.29 | 317 |
| Desktop | 77,552 | 69.08 | 22.14 | 65.61 | 85.61 | 1,120 |

**The bottleneck is mobile checkout completion.** Every device browses, adds to cart and
reaches checkout at a near identical rate. The funnel only diverges at the final step,
where Mobile completes at **47.4%**
against Desktop at **85.6%**, a gap of
**38.2 points**. 3,184 mobile
checkouts were abandoned.

That the earlier steps match is the important part. If mobile traffic were simply lower
intent, the gap would appear at product view or add to cart. It does not. The difference
emerges only once a user with demonstrated intent tries to pay.

Returning visitors convert at 10.33% against 4.92% for new visitors, a
2.1x difference, so the retention programme is worth more per rupee than
incremental acquisition at the margin.

## Recommendation

Instrument the mobile checkout and session-replay the abandonment step before changing
anything. Do not redesign on this number alone: it tells you where the problem is, not
what it is.

Then run a controlled test. Case study 7 is that test.

## Expected impact

Closing half the gap on Mobile would convert roughly
**607 additional orders** at current
traffic, with no increase in acquisition spend.

## Limitations

- Device is inferred at session level; a user who browses on mobile and buys on desktop
  appears as two sessions, which overstates mobile abandonment.
- The funnel is session-scoped, so a multi-session purchase journey is not tracked.

## Next steps

Segment the mobile abandonment by payment method and order value before designing the fix.
