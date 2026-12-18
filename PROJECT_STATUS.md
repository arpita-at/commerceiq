# Project status

Last updated 19 December 2026.

## Complete

| Phase | Deliverable | Evidence |
|---|---|---|
| 1 | PostgreSQL star schema, 8 dims, 9 facts, ops tables | `database/schemas/`, grain on every table |
| 1 | Seeded synthetic generator, 1,088,040 rows | `src/generator/`, reproducible from `CIQ_RANDOM_SEED` |
| 2 | Idempotent ETL, audit, quarantine, validation | `src/ingestion/load.py`, rerun inserts 0 rows |
| 2 | 15 data quality assertions | `sql/validation/`, 15/15 pass |
| 3 | 19 documented SQL analyses across 6 folders | `sql/`, question + interpretation + action on each |
| 3 | KPI layer shared by every output | `src/analytics/kpi.py` |
| 4 | Streamlit app, 8 pages, live database | `dashboard/app.py` |
| 4 | Static console, 9 views, GitHub Pages | `docs/`, live link in README |
| 4 | Analyst agent, 8 deterministic rules | `src/analytics/agent.py` |
| 5 | Excel management pack, 10 sheets | `excel/` |
| 5 | Power BI extracts and semantic model | `powerbi/`, 180,031 rows, 40+ DAX measures |
| 6 | 6 business case studies, figures computed live | `case_studies/01` to `06` |
| 6 | A/B test with power, CI and practical significance | `case_studies/07`, `src/analytics/ab_test.py` |
| 7 | 53 pytest tests | `tests/`, all passing |
| 8 | README, data dictionary, KPI definitions, assumptions | `README.md`, `documentation/` |
| 9 | Interview guide, 42 questions | `INTERVIEW_GUIDE.md` |
| 9 | Resume bullets from measured figures | `RESUME_BULLETS.md` |

## Design decisions worth defending

**Two front ends, not one.** Streamlit needs a running server, so a reviewer cannot open
it from a link. The static console ships the same analysis as a URL. Both read the same
KPI layer, and a test asserts the console JSON matches a live warehouse query.

**Documentation lives in `documentation/`, not `docs/`.** GitHub Pages serves `/docs`, so
that folder is the website. Putting the written docs there would mix the two.

**`FactSessionsDaily` is pre-aggregated for Power BI.** 150,000 session rows down to
97,795 daily rows. Nothing in the report needs session-level detail.

**No `.pbix` file.** Power BI Desktop is Windows-only and cannot be driven from this
environment. The model is fully documented instead, and `powerbi/README.md` says plainly
that the report must be built in Desktop. Fabricating a file would be worse than not
having one.

**No Amazon branding.** The brief references an Amazon role, but implying affiliation is
the one thing that would get the project dismissed rather than read.

## Bugs found and fixed during the build

1. **Event duplication on rerun.** `fact_customer_events` had a surrogate key and no
   natural key, so `ON CONFLICT` had nothing to match and the second load inserted all
   857,808 rows again. Added a uniqueness constraint on session, type, sequence and
   timestamp, plus a test asserting the constraint exists.
2. **Cost above price on 8 order lines.** Found by the data quality suite. The price
   jitter in the order generator was not floored against unit cost, so thin-margin
   electronics could invert. Fixed in the generator, data reloaded.
3. **Campaign rule flagged 39 of 100 campaigns.** The traffic efficiency ratio is unstable
   below about a hundred sessions. Added a volume guard of 300 sessions and INR 5 lakh
   spend, cutting it to 20 real cases, with suppressed campaigns reported rather than hidden.
4. **Percent signs in SQL comments broke pandas.** A documented comment containing "85%"
   was read as a bind parameter. Switched the query layer to the raw psycopg2 cursor.
5. **Gauge direction wrong for cost measures.** Marketing spend at 107% of plan rendered
   green. Added a `lowerIsBetter` flag so overspend reads as a miss.

## Known limitations

- The data is simulated and the analysis recovers relationships that were seeded. The
  value is the method, the schema and the query craft, not an unknown discovery.
- Attribution is single touch.
- The delivery and retention relationship is observational, labelled as such everywhere.
- Customer lifetime value is a historical sum, not a predictive model.
- No slowly changing dimensions; customer attributes are current-state only.

## If I continued

1. dbt for declarative transformations and tests.
2. Multi-touch attribution to compare against last touch.
3. SCD type 2 on `dim_customer` so segment migration is trackable.
4. A predictive churn model to replace the observational retention analysis.
