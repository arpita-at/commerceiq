"""Customer interaction events, derived from the session funnel so the two
always reconcile, plus monthly initiative performance."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator import config as C  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "data" / "generated"
rng = np.random.default_rng(C.SEED + 3)

sessions = pd.read_pickle(OUT / "_sessions.pkl")
products = pd.read_pickle(OUT / "_products.pkl")
dates = pd.read_pickle(OUT / "_dates.pkl")
orders = pd.read_csv(OUT / "fact_orders.csv")

sid = sessions.session_id.to_numpy()
dk = sessions.date_key.to_numpy()
ts = pd.to_datetime(sessions.session_start).to_numpy()
pv = sessions.page_views.to_numpy()
viewed = sessions.viewed_product.to_numpy()
added = sessions.added_to_cart.to_numpy()
checkout = sessions.reached_checkout.to_numpy()
converted = sessions.converted.to_numpy()
pkeys = products.product_key.to_numpy()

# page_view count is capped so total events land near the 500k target
n_pv = np.clip(pv, 1, 4)
parts = []

def block(mask, etype, count_arr, offset_base):
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return
    counts = count_arr[idx] if hasattr(count_arr, "__len__") else np.full(idx.size, count_arr)
    rep = np.repeat(idx, counts)
    seq = np.concatenate([np.arange(1, c + 1) for c in counts]) if idx.size else np.array([])
    secs = (offset_base + seq * rng.integers(5, 90, rep.size)).astype("timedelta64[s]")
    parts.append(pd.DataFrame({
        "session_id": sid[rep],
        "date_key": dk[rep],
        "event_type": etype,
        "event_ts": ts[rep] + secs,
        "product_key": (pkeys[rng.integers(0, pkeys.size, rep.size)]
                        if etype in ("product_view", "add_to_cart", "purchase") else np.nan),
        "event_sequence": seq.astype(int),
    }))

block(np.ones(len(sessions), bool), "page_view", n_pv, 0)
block(viewed, "product_view", np.where(viewed, np.clip(rng.poisson(1.4, len(sessions)) + 1, 1, 6), 0), 60)
block(added, "add_to_cart", 1, 180)
block(checkout, "checkout_start", 1, 300)
block(converted, "purchase", 1, 420)
search_mask = rng.random(len(sessions)) < 0.33
block(search_mask, "search", 1, 20)

events = pd.concat(parts, ignore_index=True)
events = events.sort_values(["session_id", "event_ts"]).reset_index(drop=True)
events.to_csv(OUT / "fact_customer_events.csv", index=False)
print(f"{'fact_customer_events':28s} {len(events):>8,}")
print(events.event_type.value_counts().to_string())

# ------------------------------------------------- INITIATIVE PERFORMANCE
init = pd.read_csv(OUT / "dim_business_initiative.csv")
init["start_date"] = pd.to_datetime(init.start_date)
init["end_date"] = pd.to_datetime(init.end_date)
months = sorted(dates.month_key.unique())
rows = []
for r in init.itertuples():
    live = [m for m in months
            if int(r.start_date.strftime("%Y%m")) <= m <= int(r.end_date.strftime("%Y%m"))]
    if not live:
        continue
    monthly_target = float(r.target_kpi_value) / len(live)
    monthly_budget = float(r.budget_inr) / len(live)
    # three initiatives deliberately run behind target so the tracker has reds
    behind = r.initiative_id in ("INIT-03", "INIT-04", "INIT-07")
    for i, m in enumerate(live):
        ramp = 0.55 + 0.45 * (i + 1) / len(live)
        perf = ramp * (0.62 if behind else 1.06) * float(np.clip(rng.normal(1.0, 0.12), 0.6, 1.45))
        rows.append({
            "initiative_key": int(r.initiative_key), "month_key": int(m),
            "target_value": round(monthly_target, 2),
            "actual_value": round(monthly_target * perf, 2),
            "budget_allocated": round(monthly_budget, 2),
            "budget_spent": round(monthly_budget * float(np.clip(rng.normal(0.93, 0.14), 0.4, 1.3)), 2),
            "milestone_completed": bool(rng.random() < (0.45 if behind else 0.82)),
        })
ip = pd.DataFrame(rows)
ip.to_csv(OUT / "fact_initiative_performance.csv", index=False)
print(f"{'fact_initiative_performance':28s} {len(ip):>8,}")
