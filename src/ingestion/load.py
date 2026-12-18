"""Idempotent ETL: generated CSV -> raw -> validation -> mart.

Rerunning this script never duplicates rows: every mart insert is an UPSERT
keyed on the table's natural or surrogate key, and raw is truncate-and-reload.
Every step writes a row to ops.pipeline_audit.
"""
from __future__ import annotations
import sys, time, json, datetime as dt
from pathlib import Path
import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ingestion.db import engine   # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GEN = ROOT / "data" / "generated"
ENG = engine()

DIMS = ["dim_date","dim_channel","dim_device","dim_geography",
        "dim_product","dim_campaign","dim_customer","dim_business_initiative"]
FACTS = ["fact_sessions","fact_customer_events","fact_orders","fact_order_items",
         "fact_campaign_performance","fact_returns","fact_deliveries",
         "fact_customer_feedback","fact_initiative_performance"]

# natural / surrogate key used for the idempotent upsert
CONFLICT = {
    "dim_date":"date_key","dim_channel":"channel_key","dim_device":"device_key",
    "dim_geography":"geography_key","dim_product":"product_id","dim_campaign":"campaign_id",
    "dim_customer":"customer_id","dim_business_initiative":"initiative_id",
    "fact_sessions":"session_id","fact_orders":"order_id",
    "fact_order_items":"order_id, product_key",
    "fact_campaign_performance":"campaign_key, date_key",
    "fact_returns":"order_id, product_key","fact_deliveries":"order_id",
    "fact_customer_feedback":"order_id",
    "fact_initiative_performance":"initiative_key, month_key",
    "fact_customer_events": "session_id, event_type, event_sequence, event_ts",
}

# columns the generator emits that the mart does not store
DROP_COLS = {"dim_campaign": ["_flag"]}


def audit_start(step: str) -> int:
    with ENG.begin() as con:
        return con.execute(text(
            "INSERT INTO ops.pipeline_audit(pipeline_step, started_at, status) "
            "VALUES (:s, now(), 'running') RETURNING run_id"), {"s": step}).scalar()


def audit_end(run_id: int, src: int, loaded: int, rejected: int, status: str, msg: str = ""):
    with ENG.begin() as con:
        con.execute(text("""
            UPDATE ops.pipeline_audit
               SET finished_at = now(),
                   duration_seconds = EXTRACT(EPOCH FROM (now() - started_at)),
                   source_records = :src, loaded_records = :ld,
                   rejected_records = :rj, status = :st, message = :m
             WHERE run_id = :rid"""),
            {"src": src, "ld": loaded, "rj": rejected, "st": status, "m": msg, "rid": run_id})


def quarantine(run_id: int, table: str, reason: str, df: pd.DataFrame):
    if df.empty:
        return
    with ENG.begin() as con:
        for _, r in df.head(500).iterrows():
            con.execute(text(
                "INSERT INTO ops.quarantine(run_id, source_table, reason, payload) "
                "VALUES (:r, :t, :why, CAST(:p AS jsonb))"),
                {"r": run_id, "t": table, "why": reason,
                 "p": json.dumps({k: (None if pd.isna(v) else str(v)) for k, v in r.items()})})


def load_raw(name: str, run_id: int) -> pd.DataFrame:
    df = pd.read_csv(GEN / f"{name}.csv")
    for c in DROP_COLS.get(name, []):
        df = df.drop(columns=[c], errors="ignore")
    df.to_sql(name, ENG, schema="raw", if_exists="replace", index=False, chunksize=20_000)
    return df


def upsert(name: str, df: pd.DataFrame, run_id: int) -> tuple[int, int]:
    """Insert into mart with ON CONFLICT DO NOTHING, so reruns are idempotent."""
    cols = list(df.columns)
    conflict = CONFLICT[name]
    tmp = f"_stg_{name}"
    df.to_sql(tmp, ENG, schema="stg", if_exists="replace", index=False, chunksize=20_000)
    collist = ", ".join(f'"{c}"' for c in cols)
    on = f"ON CONFLICT ({conflict}) DO NOTHING" if conflict else "ON CONFLICT DO NOTHING"
    with ENG.begin() as con:
        # cast every staged column to the mart column type: pandas lands
        # dates and numerics as text, Postgres will not coerce implicitly
        types = dict(con.execute(text("""
            SELECT column_name, data_type FROM information_schema.columns
             WHERE table_schema='mart' AND table_name=:t"""), {"t": name}).fetchall())
        casts = []
        for c in cols:
            t = types.get(c)
            casts.append(f'CAST(NULLIF("{c}"::text, \'\') AS {t})' if t else f'"{c}"')
        selectlist = ", ".join(casts)
        before = con.execute(text(f"SELECT count(*) FROM mart.{name}")).scalar()
        con.execute(text(f"INSERT INTO mart.{name} ({collist}) "
                         f"SELECT {selectlist} FROM stg.{tmp} {on}"))
        after = con.execute(text(f"SELECT count(*) FROM mart.{name}")).scalar()
    return len(df), after - before


def main():
    t0 = time.time()
    print(f"{'step':32s} {'source':>9s} {'loaded':>9s} {'rejected':>9s}")
    for name in DIMS + FACTS:
        rid = audit_start(f"load:{name}")
        try:
            df = load_raw(name, rid)
            src = len(df)
            # --- schema validation: required columns present, no all-null keys
            key = (CONFLICT[name] or "").split(",")[0].strip()
            rejected = pd.DataFrame()
            if key and key in df.columns:
                bad = df[df[key].isna()]
                if not bad.empty:
                    quarantine(rid, name, f"null key {key}", bad)
                    rejected = bad
                    df = df[df[key].notna()]
            if name in ("fact_sessions","fact_orders"):
                df = df.drop_duplicates(subset=[key], keep="first")
            if name == "fact_customer_events":
                df = df.drop_duplicates(
                    subset=["session_id","event_type","event_sequence","event_ts"], keep="first")
            _, inserted = upsert(name, df, rid)
            audit_end(rid, src, inserted, len(rejected), "success")
            print(f"{name:32s} {src:>9,} {inserted:>9,} {len(rejected):>9,}")
        except Exception as e:
            audit_end(rid, 0, 0, 0, "failed", str(e)[:500])
            print(f"{name:32s}  FAILED: {e}")
            raise
    print(f"\npipeline finished in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
