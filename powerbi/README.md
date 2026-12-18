# Power BI deliverables

**No `.pbix` file is included, and none is fabricated.** Power BI Desktop is a Windows
application and cannot be driven from the environment this project was built in. What is
here is everything needed to build the report in roughly twenty minutes: the source data,
the semantic model, the Power Query steps, and every DAX measure written and ready to paste.

---

## 1. Source data

`powerbi/data/` holds one CSV per model table, 180,031 rows in total, exported by
`src/reporting/export_powerbi.py` from the same warehouse the rest of the project reads.

Sessions are exported at a daily grain (`FactSessionsDaily`, 97,795 rows) rather than
150,000 individual rows. Nothing in the report needs session-level detail, and the smaller
table keeps the model responsive.

## 2. Load

Get Data → Text/CSV → select all files in `powerbi/data/`. Or point Power Query at the
Postgres warehouse directly:

```
Get Data → PostgreSQL database
Server:   localhost:5432
Database: commerceiq
Schema:   mart
```

Direct connection refreshes; the CSVs do not.

## 3. Relationships

All single direction, one to many, from dimension to fact. Do not set any to both
directions: bidirectional filters on a star schema cause ambiguous paths once you have
more than one fact table, and this model has seven.

| From (1) | To (many) | Key |
|---|---|---|
| DimDate | FactOrders | date_key |
| DimDate | FactOrderItems | date_key |
| DimDate | FactSessionsDaily | date_key |
| DimDate | FactCampaignPerformance | date_key |
| DimDate | FactDeliveries | date_key |
| DimDate | FactReturns | date_key |
| DimCustomer | FactOrders | customer_key |
| DimCustomer | FactOrderItems | customer_key |
| DimProduct | FactOrderItems | product_key |
| DimProduct | FactReturns | product_key |
| DimCampaign | FactOrders | campaign_key |
| DimCampaign | FactCampaignPerformance | campaign_key |
| DimChannel | FactOrders | channel_key |
| DimChannel | FactSessionsDaily | channel_key |
| DimDevice | FactOrders | device_key |
| DimDevice | FactSessionsDaily | device_key |
| DimGeography | FactOrders | geography_key |
| DimGeography | FactDeliveries | geography_key |
| DimInitiative | FactInitiative | initiative_key |

`FactOrders[campaign_key]` and `FactSessionsDaily[campaign_key]` contain blanks for
organic traffic. Leave the relationship as is; blanks fall into the unknown member and
organic rows are simply not filtered by a campaign slicer. Do not replace them with a
zero: that would silently attribute organic orders to a campaign.

## 4. Mark the date table

Model view → DimDate → Mark as date table → `full_date`. Without this, time intelligence
functions (`TOTALYTD`, `SAMEPERIODLASTYEAR`) return wrong results rather than errors,
which is worse.

## 5. Power Query steps

```m
// DimDate: enforce the date type, which the CSV import leaves as text
let
    Source = Csv.Document(File.Contents("...\powerbi\data\DimDate.csv"),
                          [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted,{
        {"date_key", Int64.Type}, {"full_date", type date},
        {"month_key", Int64.Type}, {"year_num", Int64.Type},
        {"is_weekend", type logical}, {"is_festive_season", type logical}})
in
    Typed

// FactOrders: filter to completed at the query level so no measure has to
// remember to.  Cancelled orders stay available in a separate query if needed.
let
    Source = Csv.Document(File.Contents("...\powerbi\data\FactOrders.csv"),
                          [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted,{
        {"net_revenue", Currency.Type}, {"gross_profit", Currency.Type},
        {"gross_merchandise_value", Currency.Type}, {"discount_amount", Currency.Type},
        {"date_key", Int64.Type}, {"customer_key", Int64.Type}}),
    Completed = Table.SelectRows(Typed, each [order_status] = "completed")
in
    Completed
```

## 6. DAX measures

Create a blank table named `_Measures` and put all of these in it, so measures are not
scattered across fact tables.

```dax
// ---------- core
Net Revenue = SUM(FactOrders[net_revenue])
Gross Profit = SUM(FactOrders[gross_profit])
GMV = SUM(FactOrders[gross_merchandise_value])
Discount = SUM(FactOrders[discount_amount])
Orders = COUNTROWS(FactOrders)
Active Customers = DISTINCTCOUNT(FactOrders[customer_key])

Gross Margin % = DIVIDE([Gross Profit], [Net Revenue])
Average Order Value = DIVIDE([Net Revenue], [Orders])
Discount Rate % = DIVIDE([Discount], [GMV])

// ---------- traffic and funnel
Sessions = SUM(FactSessionsDaily[sessions])
Product Views = SUM(FactSessionsDaily[product_views])
Add To Cart = SUM(FactSessionsDaily[add_to_cart])
Reached Checkout = SUM(FactSessionsDaily[reached_checkout])
Conversions = SUM(FactSessionsDaily[conversions])

Session Conversion % = DIVIDE([Conversions], [Sessions])
Cart Rate % = DIVIDE([Add To Cart], [Product Views])
Checkout Rate % = DIVIDE([Reached Checkout], [Add To Cart])
Checkout Completion % = DIVIDE([Conversions], [Reached Checkout])
Abandoned Checkouts = [Reached Checkout] - [Conversions]

// ---------- marketing
Marketing Spend = SUM(FactCampaignPerformance[spend_inr])
Impressions = SUM(FactCampaignPerformance[impressions])
Clicks = SUM(FactCampaignPerformance[clicks])

CTR % = DIVIDE([Clicks], [Impressions])
CPC = DIVIDE([Marketing Spend], [Clicks])
ROAS = DIVIDE([Net Revenue], [Marketing Spend])
Contribution After Spend = [Gross Profit] - [Marketing Spend]

// CAC counts only first orders attributed to a paid campaign, so organic
// acquisition does not flatter the ratio.
New Paid Customers =
CALCULATE(
    DISTINCTCOUNT(FactOrders[customer_key]),
    FactOrders[is_first_order] = TRUE(),
    NOT ISBLANK(FactOrders[campaign_key])
)
CAC = DIVIDE([Marketing Spend], [New Paid Customers])
CAC to AOV = DIVIDE([CAC], [Average Order Value])

// ---------- time intelligence
Revenue YTD = TOTALYTD([Net Revenue], DimDate[full_date])
Revenue PM = CALCULATE([Net Revenue], DATEADD(DimDate[full_date], -1, MONTH))
Revenue MoM % = DIVIDE([Net Revenue] - [Revenue PM], [Revenue PM])
Orders PM = CALCULATE([Orders], DATEADD(DimDate[full_date], -1, MONTH))
Orders MoM % = DIVIDE([Orders] - [Orders PM], [Orders PM])

// Volume and rate bridge. The two effects sum to the revenue delta.
AOV PM = DIVIDE([Revenue PM], [Orders PM])
Volume Effect = ([Orders] - [Orders PM]) * [AOV PM]
AOV Effect = [Orders] * ([Average Order Value] - [AOV PM])

// ---------- plan
Plan Revenue = 1680000000
Plan Orders = 11000
Revenue Attainment % = DIVIDE([Net Revenue], [Plan Revenue])
Orders Attainment % = DIVIDE([Orders], [Plan Orders])

// ---------- operations
Deliveries = COUNTROWS(FactDeliveries)
On Time Deliveries = CALCULATE([Deliveries], FactDeliveries[delivered_on_time] = TRUE())
On Time % = DIVIDE([On Time Deliveries], [Deliveries])
Refunds = SUM(FactReturns[refund_amount])
Return Rate % = DIVIDE([Refunds], [Net Revenue])
Return Adjusted Profit = [Gross Profit] - [Refunds]
Avg CSAT = AVERAGE(FactFeedback[csat_score])

// ---------- RAG, matching the console's documented rule
Initiative Attainment % =
DIVIDE(SUM(FactInitiative[actual_value]), SUM(FactInitiative[target_value]))

Initiative RAG =
VAR a = [Initiative Attainment %]
RETURN SWITCH(TRUE(), a >= 0.95, "Green", a >= 0.80, "Amber", "Red")
```

**Why `DIVIDE` everywhere.** It returns blank on a zero denominator instead of an error,
so a visual with an empty slicer selection shows nothing rather than breaking the page.

**Why ratios are measures, never calculated columns.** A column computes row by row and
then gets averaged when aggregated, which produces the average-of-percentages error the
rest of this project is careful to avoid. A measure recomputes at every filter context.

## 7. Suggested report pages

| Page | Visuals |
|---|---|
| Executive | KPI cards (Net Revenue, Gross Margin %, Orders, AOV), gauge on Revenue Attainment %, combo column and line of revenue and orders by month, bar of revenue by category |
| Campaigns | Scatter of Marketing Spend against Net Revenue sized by Orders, table of campaigns with ROAS and CAC, line of CAC by month |
| Funnel | Funnel visual, clustered column of funnel steps by device, line of conversion for new against returning |
| Customers | Matrix of cohort by months-since with Retention %, scatter of AOV against revenue per customer by segment |
| Operations | Line of On Time % by region with a constant line at 85%, bar of Return Rate % by category |
| Initiatives | Table with Initiative RAG conditional formatting, bullet-style bars of actual against target |

## 8. Conditional formatting

On the initiative table, format by field value using a measure that returns a hex code,
which is more reliable than rule-based formatting when the thresholds have to match the
console exactly:

```dax
Initiative RAG Colour =
VAR a = [Initiative Attainment %]
RETURN SWITCH(TRUE(), a >= 0.95, "#2FB37A", a >= 0.80, "#E0A32E", "#E0564F")
```

## 9. Drill-through

Create a drill-through page keyed on `DimCampaign[campaign_id]` showing daily spend,
clicks, impressions and attributed orders for the selected campaign. Add
`DimProduct[category]` as a second drill-through target from the category bar.

## 10. Checking the model is right

After building, these three numbers must match the console at
https://arpita-at.github.io/commerceiq/ exactly:

| Measure | Expected |
|---|---|
| Net Revenue | 1,564,561,398 |
| Orders | 9,989 |
| Session Conversion % | 6.66% |

If they do not match, the usual cause is the completed-order filter missing from
`FactOrders`, or a bidirectional relationship creating a double count.
