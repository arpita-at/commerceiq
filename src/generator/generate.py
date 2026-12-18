"""Deterministic synthetic data generator for CommerceIQ.

Reproducible: the same CIQ_RANDOM_SEED always yields byte-identical CSVs.
Writes to data/generated/ as CSV, which the ingestion step loads into raw.*.

NOTHING here is real business data.  Every figure is simulated.
"""
from __future__ import annotations

import datetime as dt
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator import config as C  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "data" / "generated"
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(C.SEED)


def _choice(keys, weights, size):
    w = np.array(weights, dtype=float)
    return rng.choice(list(keys), size=size, p=w / w.sum())


# ---------------------------------------------------------------- dim_date
def gen_dates() -> pd.DataFrame:
    days = pd.date_range(C.START_DATE, C.END_DATE, freq="D")
    df = pd.DataFrame({"full_date": days})
    df["date_key"] = df.full_date.dt.strftime("%Y%m%d").astype(int)
    df["day_of_week"] = df.full_date.dt.dayofweek + 1
    df["day_name"] = df.full_date.dt.day_name()
    df["is_weekend"] = df.day_of_week >= 6
    df["week_of_year"] = df.full_date.dt.isocalendar().week.astype(int)
    df["month_num"] = df.full_date.dt.month
    df["month_name"] = df.full_date.dt.month_name()
    df["month_key"] = df.full_date.dt.strftime("%Y%m").astype(int)
    df["quarter_num"] = df.full_date.dt.quarter
    df["year_num"] = df.full_date.dt.year
    # India fiscal year runs April to March
    df["fiscal_year"] = np.where(df.month_num >= 4, df.year_num, df.year_num - 1)
    df["fiscal_quarter"] = ((df.month_num - 4) % 12) // 3 + 1
    df["is_festive_season"] = df.month_num.isin([10, 11])
    return df[["date_key","full_date","day_of_week","day_name","is_weekend","week_of_year",
               "month_num","month_name","month_key","quarter_num","year_num",
               "fiscal_year","fiscal_quarter","is_festive_season"]]


# ------------------------------------------------------- small dimensions
def gen_channels() -> pd.DataFrame:
    rows = [{"channel_key": i + 1, "channel_name": k,
             "channel_group": v["group"], "is_paid": v["paid"]}
            for i, (k, v) in enumerate(C.CHANNELS.items())]
    return pd.DataFrame(rows)


def gen_devices() -> pd.DataFrame:
    return pd.DataFrame([{"device_key": i + 1, "device_type": d}
                         for i, d in enumerate(C.DEVICES)])


def gen_geography() -> pd.DataFrame:
    return pd.DataFrame([{"geography_key": i + 1, "city": c, "state": s,
                          "region": r, "tier": t}
                         for i, (c, s, r, t) in enumerate(C.GEOGRAPHIES)])


# ------------------------------------------------------------- dim_product
ADJ = ["Pro","Core","Max","Lite","Prime","Heavy Duty","Compact","Premium","Essential","Industrial"]
NOUN = {
    "Office Supplies": ["A4 Paper Ream","Gel Pen Pack","Stapler","File Folder Set","Whiteboard Marker","Desk Organiser"],
    "IT Accessories": ["USB-C Hub","Wireless Mouse","Mechanical Keyboard","Laptop Stand","HDMI Cable","Webcam"],
    "Electronics": ["Monitor 24in","Laser Printer","Projector","Network Switch","UPS 1kVA","Tablet 10in"],
    "Industrial Supplies": ["Safety Helmet","Tool Kit","Torque Wrench","Work Gloves Box","Inspection Lamp","Caster Wheel Set"],
    "Cleaning Supplies": ["Floor Cleaner 5L","Disinfectant Spray","Microfibre Cloth Pack","Mop Set","Hand Sanitiser 500ml","Trash Liner Roll"],
    "Furniture": ["Ergonomic Chair","Workstation Desk","Storage Cabinet","Conference Table","Filing Rack","Reception Sofa"],
    "Packaging Materials": ["Corrugated Box Pack","Bubble Wrap Roll","Packing Tape Set","Stretch Film","Mailer Bag Pack","Void Fill Paper"],
}
BRANDS = ["Arvoc","Keltra","Nordway","Sarvin","Trezo","Volux","Mirabel","Onstead"]


def gen_products() -> pd.DataFrame:
    cats = _choice(C.CATEGORIES.keys(), [v["w"] for v in C.CATEGORIES.values()], C.N_PRODUCTS)
    rows = []
    for i, cat in enumerate(cats):
        spec = C.CATEGORIES[cat]
        lo, hi = spec["price"]
        price = float(np.round(np.exp(rng.uniform(math.log(lo), math.log(hi))), 2))
        m_lo, m_hi = spec["margin"]
        margin = float(rng.uniform(m_lo, m_hi))
        cost = round(price * (1 - margin), 2)
        noun = NOUN[cat][rng.integers(0, len(NOUN[cat]))]
        rows.append({
            "product_id": f"SKU{i+1:05d}",
            "product_name": f"{BRANDS[rng.integers(0,len(BRANDS))]} {ADJ[rng.integers(0,len(ADJ))]} {noun}",
            "category": cat,
            "sub_category": noun,
            "brand": BRANDS[rng.integers(0, len(BRANDS))],
            "unit_price": price,
            "unit_cost": max(cost, 1.0),
            "is_bulk_eligible": bool(rng.random() < 0.55),
            "launch_date": C.START_DATE - dt.timedelta(days=int(rng.integers(30, 900))),
        })
    return pd.DataFrame(rows)


# ------------------------------------------------------------ dim_customer
INDUSTRIES = ["Manufacturing","IT Services","Retail Trade","Education","Healthcare",
              "Hospitality","Logistics","Professional Services","Construction","Media"]
EMP_BANDS = ["1-10","11-50","51-200","201-1000","1000+"]


def gen_customers(dates: pd.DataFrame, campaigns: pd.DataFrame) -> pd.DataFrame:
    n = C.N_CUSTOMERS
    segs = _choice(C.SEGMENTS.keys(), list(C.SEGMENTS.values()), n)
    chans = _choice(C.CHANNELS.keys(), [v["w"] for v in C.CHANNELS.values()], n)
    # signups skew later in the year; CAC inflation makes later cohorts costlier
    span = (C.END_DATE - C.START_DATE).days
    offs = np.clip((rng.beta(1.6, 1.25, n) * span).astype(int), 0, span)
    signup = [C.START_DATE + dt.timedelta(days=int(o)) for o in offs]
    geo = rng.integers(1, len(C.GEOGRAPHIES) + 1, n)
    emp = []
    for s in segs:
        if s == "Enterprise":
            emp.append(EMP_BANDS[rng.integers(3, 5)])
        elif s == "Independent Professional":
            emp.append(EMP_BANDS[0])
        else:
            emp.append(EMP_BANDS[rng.integers(0, 4)])
    camp_ids = campaigns.campaign_id.to_numpy()
    acq_camp = np.where(rng.random(n) < 0.46, rng.choice(camp_ids, n), None)
    bulk = np.array([rng.random() < (0.55 if s in ("Enterprise","Retailer") else 0.18) for s in segs])
    return pd.DataFrame({
        "customer_id": [f"CUST{i+1:06d}" for i in range(n)],
        "segment": segs,
        "industry": rng.choice(INDUSTRIES, n),
        "employee_band": emp,
        "signup_date": signup,
        "signup_date_key": [int(d.strftime("%Y%m%d")) for d in signup],
        "acquisition_channel": chans,
        "acquisition_campaign_id": acq_camp,
        "geography_key": geo,
        "is_bulk_buyer": bulk,
        "credit_terms_days": np.where(np.isin(segs, ["Enterprise"]), 45,
                               np.where(np.isin(segs, ["Retailer","Healthcare"]), 30, 15)),
    })


# ------------------------------------------------------------ dim_campaign
def gen_campaigns() -> pd.DataFrame:
    n = C.N_CAMPAIGNS
    rows = []
    span = (C.END_DATE - C.START_DATE).days
    paid_channels = [k for k, v in C.CHANNELS.items() if v["paid"]] + ["Email"]
    n_low = int(n * C.SCENARIO["low_conv_campaign_share"])
    n_deep = int(n * C.SCENARIO["deep_discount_campaign_share"])
    flags = np.array(["normal"] * n, dtype=object)
    idx = rng.permutation(n)
    flags[idx[:n_low]] = "low_conversion"
    flags[idx[n_low:n_low + n_deep]] = "deep_discount"
    for i in range(n):
        start_off = int(rng.integers(0, span - 20))
        length = int(rng.integers(14, 95))
        start = C.START_DATE + dt.timedelta(days=start_off)
        end = min(start + dt.timedelta(days=length), C.END_DATE)
        obj = C.CAMPAIGN_OBJECTIVES[rng.integers(0, len(C.CAMPAIGN_OBJECTIVES))]
        budget = float(np.round(np.exp(rng.uniform(math.log(60_000), math.log(2_400_000))), 2))
        rows.append({
            "campaign_id": f"CMP{i+1:04d}",
            "campaign_name": f"{obj} {start.strftime('%b %Y')} #{i+1:03d}",
            "objective": obj,
            "channel": paid_channels[rng.integers(0, len(paid_channels))],
            "start_date": start, "end_date": end,
            "planned_budget_inr": budget,
            "target_category": (list(C.CATEGORIES)[rng.integers(0, len(C.CATEGORIES))]
                                if rng.random() < 0.45 else None),
            "target_segment": (list(C.SEGMENTS)[rng.integers(0, len(C.SEGMENTS))]
                               if rng.random() < 0.40 else None),
            "initiative_id": (C.INITIATIVES[rng.integers(0, len(C.INITIATIVES))][0]
                              if rng.random() < 0.55 else None),
            "_flag": flags[i],
        })
    return pd.DataFrame(rows)


def gen_initiatives() -> pd.DataFrame:
    rows = []
    for i, (iid, name, obj, owner, kpi) in enumerate(C.INITIATIVES):
        start = C.START_DATE + dt.timedelta(days=int(rng.integers(0, 120)))
        end = min(start + dt.timedelta(days=int(rng.integers(150, 330))), C.END_DATE)
        rows.append({
            "initiative_key": i + 1, "initiative_id": iid, "initiative_name": name,
            "business_objective": obj, "owner_role": owner,
            "start_date": start, "end_date": end,
            "target_kpi_name": kpi,
            "target_kpi_value": float(np.round(rng.uniform(100, 100_000), 2)),
            "budget_inr": float(np.round(rng.uniform(500_000, 9_000_000), 2)),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    dates = gen_dates()
    channels, devices, geos = gen_channels(), gen_devices(), gen_geography()
    products = gen_products()
    campaigns = gen_campaigns()
    customers = gen_customers(dates, campaigns)
    initiatives = gen_initiatives()
    for name, df in [("dim_date",dates),("dim_channel",channels),("dim_device",devices),
                     ("dim_geography",geos),("dim_product",products),
                     ("dim_campaign",campaigns),("dim_customer",customers),
                     ("dim_business_initiative",initiatives)]:
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"{name:28s} {len(df):>8,}")
