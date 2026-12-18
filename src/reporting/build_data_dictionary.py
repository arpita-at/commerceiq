"""Generate the data dictionary from the live schema, so it cannot drift."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analytics import kpi  # noqa: E402

GRAIN = {
    "dim_date": "one row per calendar date",
    "dim_customer": "one row per business customer account",
    "dim_product": "one row per sellable product",
    "dim_campaign": "one row per marketing campaign",
    "dim_channel": "one row per traffic acquisition channel",
    "dim_geography": "one row per city",
    "dim_device": "one row per device category",
    "dim_business_initiative": "one row per tracked business initiative",
    "fact_sessions": "one row per website session",
    "fact_customer_events": "one row per interaction event within a session",
    "fact_orders": "one row per order header",
    "fact_order_items": "one row per order line (order_id + product)",
    "fact_campaign_performance": "one row per campaign per day",
    "fact_returns": "one row per returned order line",
    "fact_deliveries": "one row per delivered order",
    "fact_customer_feedback": "one row per feedback submission",
    "fact_initiative_performance": "one row per initiative per month",
}

cols = kpi.q("""
    SELECT table_name, ordinal_position, column_name, data_type,
           is_nullable, character_maximum_length, numeric_precision, numeric_scale
      FROM information_schema.columns
     WHERE table_schema='mart' ORDER BY table_name, ordinal_position""")
counts = kpi.q("""
    SELECT relname AS table_name, n_live_tup AS rows
      FROM pg_stat_user_tables WHERE schemaname='mart'""")
cons = kpi.q("""
    SELECT tc.table_name, tc.constraint_type, kcu.column_name,
           ccu.table_name AS ref_table, ccu.column_name AS ref_column
      FROM information_schema.table_constraints tc
      LEFT JOIN information_schema.key_column_usage kcu
             ON kcu.constraint_name = tc.constraint_name
      LEFT JOIN information_schema.constraint_column_usage ccu
             ON ccu.constraint_name = tc.constraint_name
                AND tc.constraint_type = 'FOREIGN KEY'
     WHERE tc.table_schema='mart' AND tc.constraint_type IN ('PRIMARY KEY','FOREIGN KEY')""")

rowmap = {r.table_name: int(r.rows) for r in counts.itertuples()}
pk = {(r.table_name, r.column_name) for r in cons.itertuples() if r.constraint_type == "PRIMARY KEY"}
fk = {(r.table_name, r.column_name): (r.ref_table, r.ref_column)
      for r in cons.itertuples() if r.constraint_type == "FOREIGN KEY" and r.ref_table}

out = [f"""# Data dictionary

Generated from the live `mart` schema on {dt.date.today():%d %B %Y}. This file is produced
by `src/reporting/build_data_dictionary.py` rather than maintained by hand, so it cannot
drift away from the database.

Legend: **PK** primary key, **FK** foreign key, **null** nullable.
"""]

for table in sorted(GRAIN, key=lambda t: (not t.startswith("dim"), t)):
    sub = cols[cols.table_name == table]
    if sub.empty:
        continue
    n = rowmap.get(table, 0)
    out.append(f"\n## `mart.{table}`\n")
    out.append(f"**Grain:** {GRAIN[table]}  \n**Rows:** {n:,}\n")
    out.append("| # | Column | Type | Key | Null | References |")
    out.append("|---|---|---|---|---|---|")
    for r in sub.itertuples():
        t = r.data_type
        if r.numeric_precision and t == "numeric":
            t = f"numeric({int(r.numeric_precision)},{int(r.numeric_scale or 0)})"
        key = "PK" if (table, r.column_name) in pk else ("FK" if (table, r.column_name) in fk else "")
        ref = ""
        if (table, r.column_name) in fk:
            rt, rc = fk[(table, r.column_name)]
            ref = f"`{rt}.{rc}`"
        out.append(f"| {r.ordinal_position} | `{r.column_name}` | {t} | {key} | "
                   f"{'yes' if r.is_nullable=='YES' else 'no'} | {ref} |")

ops = kpi.q("""SELECT table_name, ordinal_position, column_name, data_type
                 FROM information_schema.columns WHERE table_schema='ops'
                ORDER BY table_name, ordinal_position""")
out.append("\n## Operations schema\n")
for table in sorted(ops.table_name.unique()):
    sub = ops[ops.table_name == table]
    out.append(f"\n### `ops.{table}`\n")
    out.append("| Column | Type |")
    out.append("|---|---|")
    for r in sub.itertuples():
        out.append(f"| `{r.column_name}` | {r.data_type} |")

p = ROOT / "documentation" / "DATA_DICTIONARY.md"
p.write_text("\n".join(out))
print(f"wrote {p.relative_to(ROOT)}  ({len(out)} lines)")
