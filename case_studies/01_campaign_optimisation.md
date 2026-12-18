# Case study 1 · Campaign optimisation

> Figures in this document are computed from the warehouse when the file is
> generated, not typed by hand. Data is synthetic. Independent portfolio project.

## Business problem

Marketing spends INR 8.38 Cr across 100 campaigns. Management can see total
spend and total revenue but cannot say which campaigns earn their budget. The question is
not "which campaign has the most revenue", because the largest campaigns also spend the
most. The question is which campaigns return the least per rupee, and whether moving their
budget would be worth the disruption.

## Hypothesis

A subset of campaigns buys a disproportionate share of sessions relative to the orders
they produce. If so, their budget is being converted into traffic rather than into revenue.

## Data required

`fact_sessions` for session counts by campaign, `fact_orders` for attributed orders and
revenue, `fact_campaign_performance` for daily spend, impressions and clicks.
`sql/campaigns/01_campaign_roi_ranking.sql` and `02_high_traffic_low_conversion.sql`.

## Method

Traffic efficiency is defined as a campaign's share of orders divided by its share of
sessions. A campaign carrying 5% of sessions and producing 5% of orders scores 1.0. Below
1.0 it is consuming more traffic than it converts.

Two decisions matter here.

**ROAS is weighted.** It is total attributed revenue over total spend, not the mean of
per-campaign ROAS. The mean would be dominated by small campaigns where one order swings
the ratio.

**A volume guard is applied.** The first version of this analysis flagged
39 campaigns. Many had fewer than a hundred sessions, where the
efficiency ratio is noise: a single order moves it by half. Requiring at least 300
sessions and INR 5.00 L of spend before a campaign can be called inefficient cut the
list to 20 and removed the false positives. 19 campaigns breach the
ratio but fall under the guard; they are reported as suppressed rather than hidden.

## Findings

Blended ROAS across all campaigns is **6.68x**.

**20 campaigns of material size convert at under 0.6x their fair share**,
consuming **INR 3.46 Cr**, which is **41.3%** of total spend.

Worst performers:

| campaign name | channel | sessions | conversions | conv rate pct | traffic efficiency | spend |
|---|---|---|---|---|---|---|
| Enterprise Onboarding Aug 2026 #038 | Social Media | 497 | 2 | 0.40 | 0.07 | 2,629,913.56 |
| Enterprise Onboarding Apr 2026 #037 | Social Media | 374 | 2 | 0.54 | 0.10 | 1,820,293.79 |
| Business Customer Acquisition May 2026 #078 | Marketplace Promotions | 884 | 7 | 0.79 | 0.14 | 1,886,788.99 |
| Enterprise Onboarding Sep 2026 #031 | Paid Search | 2,137 | 22 | 1.03 | 0.18 | 2,539,224.53 |
| Category Push Sep 2026 #039 | Social Media | 1,453 | 17 | 1.17 | 0.21 | 2,426,096.06 |
| Category Push Aug 2026 #061 | Social Media | 1,304 | 16 | 1.23 | 0.22 | 783,724.08 |
| Seasonal Promotion May 2026 #074 | Paid Search | 1,236 | 17 | 1.38 | 0.25 | 3,589,661.91 |
| Seasonal Promotion Jul 2026 #002 | Social Media | 576 | 8 | 1.39 | 0.25 | 1,336,664.71 |

Best performers by ROAS:

| campaign name | spend | attributed revenue | roas | cost per acquisition |
|---|---|---|---|---|
| Seasonal Promotion Aug 2026 #025 | 121,716.85 | 26,536,153.80 | 218.02 | 590.86 |
| Seasonal Promotion Jan 2026 #012 | 69,815.51 | 13,091,834.66 | 187.52 | 646.44 |
| Seasonal Promotion Jul 2026 #092 | 136,832.02 | 25,459,122.55 | 186.06 | 1,121.57 |
| First Order Incentive Oct 2026 #009 | 242,311.73 | 22,994,988.60 | 94.90 | 1,878.39 |
| Seasonal Promotion Mar 2026 #035 | 166,577.98 | 14,475,595.39 | 86.90 | 2,031.44 |
| Business Customer Acquisition Dec 2025 #022 | 116,180.97 | 8,312,747.90 | 71.55 | 3,319.46 |
| First Order Incentive Dec 2025 #050 | 232,124.66 | 16,227,272.34 | 69.91 | 2,637.78 |
| Category Push Aug 2026 #026 | 111,185.77 | 7,371,413.67 | 66.30 | 2,269.10 |

## Recommendation

Reallocate the flagged budget in stages, not in one move. Shift 25% first, hold for a full
purchase cycle, and measure whether the receiving campaigns hold their efficiency at
higher spend.

## Expected impact, and the assumption that makes it fragile

At blended ROAS, INR 3.46 Cr of reallocated spend corresponds to roughly
**INR 23.11 Cr** of revenue.

**That number assumes the receiving campaigns maintain their current ROAS at a higher
budget, which is the weakest assumption in this analysis.** Paid channels saturate: the
marginal customer costs more than the average one. The staged rollout above exists
precisely to test that assumption rather than to bet on it.

## Limitations

- Attribution is last touch on the converting session. A campaign that introduces a
  customer who later converts through Direct receives no credit here.
- Spend is modelled daily from campaign budget; real platform spend varies more.
- No brand or halo effect is measured. A campaign with poor direct ROAS may still pay for
  itself through assisted conversions this model cannot see.

## Next steps

Build a multi-touch attribution comparison before the second tranche of reallocation, so
the decision is not resting on a single attribution model.
