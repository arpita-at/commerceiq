"""Fact generation for CommerceIQ.  Depends on dimension CSVs already written.

All planted business scenarios live here and are listed in
docs/SIMULATION_ASSUMPTIONS.md so an analyst can verify what was seeded
versus what the analysis discovered.
"""
from __future__ import annotations
import sys, datetime as dt
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator import config as C   # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "data" / "generated"
rng = np.random.default_rng(C.SEED + 1)
S = C.SCENARIO


def load(name): return pd.read_csv(OUT / f"{name}.csv")


def main():
    dates = load("dim_date")
    channels = load("dim_channel")
    devices = load("dim_device")
    products = load("dim_product")
    campaigns = load("dim_campaign")
    customers = load("dim_customer")

    dates["full_date"] = pd.to_datetime(dates.full_date)
    campaigns["start_date"] = pd.to_datetime(campaigns.start_date)
    campaigns["end_date"] = pd.to_datetime(campaigns.end_date)
    customers["signup_date"] = pd.to_datetime(customers.signup_date)
    # surrogate keys mirror load order (1-based) so CSV joins stay stable
    customers["customer_key"] = np.arange(1, len(customers) + 1)
    products["product_key"] = np.arange(1, len(products) + 1)
    campaigns["campaign_key"] = np.arange(1, len(campaigns) + 1)

    n = C.N_SESSIONS
    # ---------------- session date: seasonality + weekday effect ----------
    day_w = np.ones(len(dates))
    day_w *= np.where(dates.is_weekend, 0.55, 1.0)            # B2B weekday skew
    day_w *= np.where(dates.is_festive_season, S["festive_lift"], 1.0)
    day_w *= np.linspace(0.80, 1.30, len(dates))              # organic growth
    day_w /= day_w.sum()
    di = rng.choice(len(dates), size=n, p=day_w)
    s_date_key = dates.date_key.to_numpy()[di]
    s_month_key = dates.month_key.to_numpy()[di]
    s_is_festive = dates.is_festive_season.to_numpy()[di]
    s_full = dates.full_date.to_numpy()[di]

    # ---------------- channel, device, geography --------------------------
    ch_names = list(C.CHANNELS)
    ch_idx = rng.choice(len(ch_names), n, p=np.array([C.CHANNELS[c]["w"] for c in ch_names]))
    s_channel_key = channels.channel_key.to_numpy()[ch_idx]
    ch_conv = np.array([C.CHANNELS[c]["conv"] for c in ch_names])[ch_idx]
    is_paid = np.array([C.CHANNELS[c]["paid"] for c in ch_names])[ch_idx]

    dev_names = list(C.DEVICES)
    dev_idx = rng.choice(len(dev_names), n, p=np.array(list(C.DEVICES.values())))
    s_device_key = devices.device_key.to_numpy()[dev_idx]
    dev_name = np.array(dev_names)[dev_idx]

    s_geo = rng.integers(1, len(C.GEOGRAPHIES) + 1, n)

    # ---------------- campaign attribution --------------------------------
    # paid sessions attribute to a campaign live on that date, same channel
    camp_key = np.full(n, -1, dtype=np.int64)
    camp_flag = np.array([""] * n, dtype=object)
    cmp_by_channel = {c: campaigns[campaigns.channel == c] for c in campaigns.channel.unique()}
    s_full_dt = pd.to_datetime(s_full)
    for ci, cname in enumerate(ch_names):
        if not C.CHANNELS[cname]["paid"] and cname != "Email":
            continue
        mask = ch_idx == ci
        if not mask.any() or cname not in cmp_by_channel:
            continue
        pool = cmp_by_channel[cname]
        pos = np.flatnonzero(mask)
        sd = pool.start_date.to_numpy(); ed = pool.end_date.to_numpy()
        ck = pool.campaign_key.to_numpy(); fl = pool._flag.to_numpy()
        dts = s_full_dt[pos].to_numpy()
        for j, d in zip(pos, dts):
            live = np.flatnonzero((sd <= d) & (ed >= d))
            if live.size:
                pick = live[rng.integers(0, live.size)]
                camp_key[j] = ck[pick]
                camp_flag[j] = fl[pick]

    # ---------------- returning vs new ------------------------------------
    is_returning = rng.random(n) < S["returning_share"]

    # customer link: returning sessions attach to a customer who had signed up
    cust_keys = customers.customer_key.to_numpy()
    cust_signup = customers.signup_date.to_numpy()
    cust_seg = customers.segment.to_numpy()
    s_customer_key = np.full(n, -1, dtype=np.int64)
    eligible_order = np.argsort(cust_signup)
    sorted_signup = cust_signup[eligible_order]
    pick_ret = np.flatnonzero(is_returning)
    hi = np.searchsorted(sorted_signup, s_full_dt.to_numpy()[pick_ret], side="right")
    hi = np.maximum(hi, 1)
    draw = (rng.random(pick_ret.size) * hi).astype(int)
    s_customer_key[pick_ret] = cust_keys[eligible_order[draw]]

    # ---------------- funnel ----------------------------------------------
    seg_mult = np.ones(n)
    has_cust = s_customer_key > 0
    seg_of_session = np.array([""] * n, dtype=object)
    seg_of_session[has_cust] = cust_seg[s_customer_key[has_cust] - 1]
    for seg, m in C.SEGMENT_CONV_MULT.items():
        seg_mult[seg_of_session == seg] = m

    p_view = np.clip(0.70 * ch_conv / 1.2 + 0.08 * is_returning, 0.25, 0.95)
    viewed = rng.random(n) < p_view

    p_cart = np.clip(0.195 * ch_conv / 1.2 * seg_mult
                     * np.where(is_returning, 1.35, 1.0)
                     * np.where(camp_flag == "low_conversion", S["low_conv_penalty"] + 0.45, 1.0),
                     0.03, 0.85)
    added = viewed & (rng.random(n) < p_cart)

    p_checkout = np.clip(0.62 * np.where(is_returning, 1.12, 1.0), 0.05, 0.95)
    checkout = added & (rng.random(n) < p_checkout)

    completion = np.select(
        [dev_name == "Mobile", dev_name == "Tablet"],
        [S["mobile_checkout_completion"], S["tablet_checkout_completion"]],
        default=S["desktop_checkout_completion"])
    completion = completion * np.where(is_returning, S["returning_conv_multiplier"] / 1.4, 1.0)
    completion = completion * np.where(camp_flag == "low_conversion", S["low_conv_penalty"], 1.0)
    completion = np.clip(completion, 0.02, 0.97)
    converted = checkout & (rng.random(n) < completion)

    sessions = pd.DataFrame({
        "session_id": [f"S{i+1:07d}" for i in range(n)],
        "date_key": s_date_key,
        "customer_key": np.where(s_customer_key > 0, s_customer_key, np.nan),
        "channel_key": s_channel_key,
        "campaign_key": np.where(camp_key > 0, camp_key, np.nan),
        "device_key": s_device_key,
        "geography_key": s_geo,
        "is_returning": is_returning,
        "session_start": pd.to_datetime(s_full) + pd.to_timedelta(rng.integers(0, 86400, n), unit="s"),
        "duration_seconds": np.clip((rng.lognormal(4.6, 0.9, n)).astype(int), 5, 5400),
        "page_views": np.clip(rng.poisson(3.2, n) + 1, 1, 60),
        "viewed_product": viewed,
        "added_to_cart": added,
        "reached_checkout": checkout,
        "converted": converted,
    })
    sessions.to_csv(OUT / "fact_sessions.csv", index=False)
    print(f"{'fact_sessions':28s} {len(sessions):>8,}  conv={converted.mean():.4f}")

    np.save(OUT / "_conv_idx.npy", np.flatnonzero(converted))
    sessions.to_pickle(OUT / "_sessions.pkl")
    customers.to_pickle(OUT / "_customers.pkl")
    products.to_pickle(OUT / "_products.pkl")
    campaigns.to_pickle(OUT / "_campaigns.pkl")
    dates.to_pickle(OUT / "_dates.pkl")


if __name__ == "__main__":
    main()
