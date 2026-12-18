-- CommerceIQ analytical warehouse: layer separation
-- raw  : landed synthetic extracts, no constraints beyond types
-- stg  : cleaned, typed, deduplicated
-- mart : star schema consumed by SQL analytics, dashboard, Power BI, Excel
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS mart;
CREATE SCHEMA IF NOT EXISTS ops;   -- pipeline audit and data quality
