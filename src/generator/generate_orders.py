"""Orders, order items, events, campaign spend, returns, deliveries, feedback."""
from __future__ import annotations
import sys, datetime as dt
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator import config as C   # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "data" / "generated"
rng = np.random.default_rng(C.SEED + 2)
S = C.SCENARIO

sessions = pd.read_pickle(OUT / "_sessions.pkl")
customers = pd.read_pickle(OUT / "_customers.pkl")
products = pd.read_pickle(OUT / "_products.pkl")
campaigns = pd.read_pickle(OUT / "_campaigns.pkl")
dates = pd.read_pickle(OUT / "_dates.pkl")

date_lut = dates.set_index("date_key")
cust_lut = customers.set_index("customer_key")

# ---------------------------------------------------------------- ORDERS
conv = sessions[sessions.converted].reset_index(drop=True).copy()
n_ord = len(conv)

# anonymous converting sessions still need a buyer: assign a customer who had
# signed up by that date (a guest checkout that resolves to an account)
need = conv.customer_key.isna().to_numpy()
sign = customers.signup_date.to_numpy()
order_c = np.argsort(sign)
sorted_sign = sign[order_c]
sess_dt = pd.to_datetime(conv.session_start).to_numpy()
hi = np.maximum(np.searchsorted(sorted_sign, sess_dt[need], side="right"), 1)
conv.loc[need, "customer_key"] = customers.customer_key.to_numpy()[order_c[(rng.random(need.sum()) * hi).astype(int)]]
conv["customer_key"] = conv.customer_key.astype(int)

seg = cust_lut.segment.reindex(conv.customer_key).to_numpy()
is_bulk_buyer = cust_lut.is_bulk_buyer.reindex(conv.customer_key).to_numpy()
aov_mult = np.array([C.SEGMENT_AOV_MULT[s] for s in seg])
is_bulk_order = is_bulk_buyer & (rng.random(n_ord) < 0.62)
aov_mult = aov_mult * np.where(is_bulk_order, S["bulk_aov_multiplier"], 1.0)

month_key = date_lut.month_key.reindex(conv.date_key).to_numpy()
is_festive = date_lut.is_festive_season.reindex(conv.date_key).to_numpy()

# line count per order
n_lines = np.clip(rng.poisson(1.6, n_ord) + 1, 1, 9)
n_lines = np.where(is_bulk_order, n_lines + rng.integers(0, 3, n_ord), n_lines)

# campaign discount behaviour
camp_flag = pd.Series(index=campaigns.campaign_key, data=campaigns._flag.to_numpy())
ck = conv.campaign_key.to_numpy()
flag = np.array([camp_flag.get(k, "") if not np.isnan(k) else "" for k in ck], dtype=object)
deep = flag == "deep_discount"
disc_rate = np.where(deep,
                     rng.uniform(*S["deep_discount_rate"], n_ord),
                     np.clip(rng.beta(1.6, 14, n_ord), 0, 0.22))

# festive demand skews to Electronics and IT Accessories
prod = products.reset_index(drop=True)
fest_mask = prod.category.isin(S["festive_categories"]).to_numpy()
w_base = np.where(fest_mask, 1.0, 1.0)
p_normal = w_base / w_base.sum()
w_fest = np.where(fest_mask, S["festive_lift"], 1.0)
p_fest = w_fest / w_fest.sum()

order_ids, item_rows = [], []
for i in range(n_ord):
    oid = f"ORD{i+1:07d}"
    order_ids.append(oid)
    k = int(n_lines[i])
    p = p_fest if is_festive[i] else p_normal
    picks = rng.choice(len(prod), size=k, replace=False, p=p)
    for pi in picks:
        row = prod.iloc[pi]
        base_qty = 1 + rng.poisson(0.6)
        qty = int(base_qty * (rng.integers(6, 40) if is_bulk_order[i] else 1))
        qty = max(1, min(qty, 400))
        uc = float(row.unit_cost)
        # price jitter must never fall to or below cost: thin-margin SKUs
        # (Electronics can sit at 7% margin) would otherwise invert.
        up = float(row.unit_price) * float(np.clip(rng.normal(1.0, 0.03), 0.9, 1.1))
        up = max(up, uc * 1.01)
        gmv = up * qty
        ld = gmv * disc_rate[i]
        item_rows.append((oid, int(conv.date_key.iloc[i]), int(row.product_key),
                          int(conv.customer_key.iloc[i]), qty, round(up, 2), round(uc, 2),
                          round(ld, 2), round(gmv, 2), round(gmv - ld, 2),
                          round(uc * qty, 2), round(gmv - ld - uc * qty, 2)))

items = pd.DataFrame(item_rows, columns=[
    "order_id","date_key","product_key","customer_key","quantity","unit_price","unit_cost",
    "line_discount","line_gmv","line_net_revenue","line_cost","line_gross_profit"])

agg = items.groupby("order_id", as_index=False).agg(
    gross_merchandise_value=("line_gmv","sum"),
    discount_amount=("line_discount","sum"),
    total_cost=("line_cost","sum"))
agg["shipping_fee"] = np.where(agg.gross_merchandise_value > 5000, 0.0,
                               np.round(rng.uniform(40, 180, len(agg)), 2))
agg["net_revenue"] = (agg.gross_merchandise_value - agg.discount_amount + agg.shipping_fee).round(2)
agg["gross_profit"] = (agg.net_revenue - agg.total_cost).round(2)

orders = conv[["date_key","session_start","customer_key","session_id","channel_key",
               "campaign_key","device_key","geography_key"]].copy()
orders.insert(0, "order_id", order_ids)
orders = orders.rename(columns={"session_start":"order_ts"})
orders["is_bulk_order"] = is_bulk_order
orders = orders.merge(agg, on="order_id", how="left")
orders["order_status"] = np.where(rng.random(n_ord) < 0.043, "cancelled", "completed")
first_flag = ~orders.duplicated(subset=["customer_key"], keep="first")
orders["is_first_order"] = first_flag.to_numpy()

orders.to_csv(OUT / "fact_orders.csv", index=False)
items.to_csv(OUT / "fact_order_items.csv", index=False)
print(f"{'fact_orders':28s} {len(orders):>8,}   GMV={orders.gross_merchandise_value.sum():,.0f}")
print(f"{'fact_order_items':28s} {len(items):>8,}")

# ------------------------------------------------- CAMPAIGN PERFORMANCE
rows = []
total_days = (C.END_DATE - C.START_DATE).days
sess_by_cd = sessions.dropna(subset=["campaign_key"]).groupby(
    ["campaign_key","date_key"]).size().rename("sess").reset_index()
sess_lut = {(int(r.campaign_key), int(r.date_key)): int(r.sess) for r in sess_by_cd.itertuples()}
for c in campaigns.rename(columns={"_flag":"flag"}).itertuples():
    drange = pd.date_range(c.start_date, c.end_date, freq="D")
    if len(drange) == 0:
        continue
    daily_budget = float(c.planned_budget_inr) / len(drange)
    for d in drange:
        dk = int(d.strftime("%Y%m%d"))
        progress = (d.date() - C.START_DATE).days / max(total_days, 1)
        cac_infl = 1 + S["cac_inflation_annual"] * progress
        sess = sess_lut.get((int(c.campaign_key), dk), 0)
        base_clicks = max(sess, int(rng.poisson(3)))
        clicks = int(base_clicks * (2.4 if c.flag == "low_conversion" else 1.0))
        ctr = float(np.clip(rng.normal(0.021, 0.006), 0.004, 0.08))
        impressions = int(clicks / ctr) if clicks else int(rng.integers(200, 4000))
        spend = daily_budget * cac_infl * float(np.clip(rng.normal(1.0, 0.18), 0.4, 1.9))
        if c.flag == "low_conversion":
            spend *= 1.45
        rows.append((int(c.campaign_key), dk, impressions, min(clicks, impressions), round(spend, 2)))
camp_perf = pd.DataFrame(rows, columns=["campaign_key","date_key","impressions","clicks","spend_inr"])
camp_perf = camp_perf.groupby(["campaign_key","date_key"], as_index=False).agg(
    impressions=("impressions","sum"), clicks=("clicks","sum"), spend_inr=("spend_inr","sum"))
camp_perf.to_csv(OUT / "fact_campaign_performance.csv", index=False)
print(f"{'fact_campaign_performance':28s} {len(camp_perf):>8,}  spend={camp_perf.spend_inr.sum():,.0f}")

# ------------------------------------------------------------ DELIVERIES
done = orders[orders.order_status == "completed"].copy()
geo_region = {i+1: g[2] for i, g in enumerate(C.GEOGRAPHIES)}
region = done.geography_key.map(geo_region).to_numpy()
mk = date_lut.month_key.reindex(done.date_key).to_numpy()
month_index = pd.Series(sorted(dates.month_key.unique())).reset_index().set_index(0)["index"]
mi = np.array([month_index.get(m, 0) for m in mk])
east = region == "East"
p_ontime = np.where(east,
                    np.where(mi >= S["east_delay_from_month"], S["east_ontime_after"], S["east_ontime_before"]),
                    S["other_ontime"])
on_time = rng.random(len(done)) < p_ontime
promised = np.where(np.isin(region, ["South","West"]), 3, np.where(region == "North", 4, 5))
actual = promised + np.where(on_time, -rng.integers(0, 2, len(done)), rng.integers(1, 7, len(done)))
actual = np.maximum(actual, 1)
deliveries = pd.DataFrame({
    "order_id": done.order_id.to_numpy(),
    "date_key": done.date_key.to_numpy(),
    "geography_key": done.geography_key.to_numpy(),
    "promised_days": promised, "actual_days": actual,
    "delivered_on_time": on_time,
    "carrier": rng.choice(["BlueDart","Delhivery","Ecom Express","XpressBees","India Post"], len(done)),
})
deliveries.to_csv(OUT / "fact_deliveries.csv", index=False)
print(f"{'fact_deliveries':28s} {len(deliveries):>8,}  on_time={on_time.mean():.3f}")

# --------------------------------------------------------------- RETURNS
it_done = items[items.order_id.isin(set(done.order_id))].copy()
late_orders = set(deliveries.loc[~deliveries.delivered_on_time, "order_id"])
p_ret = np.where(it_done.order_id.isin(late_orders), 0.14, 0.055)
ret_mask = rng.random(len(it_done)) < p_ret
r = it_done[ret_mask].copy()
r["quantity_returned"] = np.maximum(1, (r.quantity * rng.uniform(0.2, 1.0, len(r))).astype(int))
r["refund_amount"] = (r.line_net_revenue * r.quantity_returned / r.quantity).round(2)
r["return_reason"] = rng.choice(
    ["Damaged in transit","Wrong item","Late delivery","Quality not as expected","Ordered by mistake"],
    len(r), p=[0.28,0.17,0.21,0.24,0.10])
returns = r[["order_id","product_key","date_key","return_reason","quantity_returned","refund_amount"]]
returns = returns.drop_duplicates(subset=["order_id","product_key"])
returns.to_csv(OUT / "fact_returns.csv", index=False)
print(f"{'fact_returns':28s} {len(returns):>8,}")

# -------------------------------------------------------------- FEEDBACK
fb_mask = rng.random(len(done)) < 0.42
fb = done[fb_mask].copy()
late = fb.order_id.isin(late_orders).to_numpy()
base = np.where(late, rng.normal(2.7, 0.9, len(fb)), rng.normal(4.3, 0.75, len(fb)))
csat = np.clip(np.round(base), 1, 5).astype(int)
ticket = (csat <= 3) & (rng.random(len(fb)) < 0.72)
feedback = pd.DataFrame({
    "order_id": fb.order_id.to_numpy(),
    "customer_key": fb.customer_key.to_numpy(),
    "date_key": fb.date_key.to_numpy(),
    "csat_score": csat,
    "raised_support_ticket": ticket,
    "ticket_category": np.where(ticket, rng.choice(
        ["Delivery delay","Damaged goods","Invoice query","Return request","Product query"], len(fb)), None),
})
feedback.to_csv(OUT / "fact_customer_feedback.csv", index=False)
print(f"{'fact_customer_feedback':28s} {len(feedback):>8,}  csat={csat.mean():.2f}")
