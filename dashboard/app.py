"""CommerceIQ console.  Eight pages, every figure sourced from src/analytics/kpi.py.

Run:  streamlit run dashboard/app.py
"""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "dashboard"))

import theme as T                      # noqa: E402
from analytics import kpi              # noqa: E402

st.set_page_config(page_title="CommerceIQ", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(T.CSS, unsafe_allow_html=True)

PAGES = ["Executive overview", "Campaign performance", "Traffic & funnel",
         "Customer intelligence", "Product & commercial",
         "Experience & operations", "Initiative tracker", "Data quality"]


@st.cache_data(ttl=600)
def opts(): return kpi.options()


@st.cache_data(ttl=600)
def run(sql: str): return kpi.q(sql)


@st.cache_data(ttl=600)
def runfile(p: str): return kpi.run_file(p)


@st.cache_data(ttl=600)
def exec_summary(f): return kpi.executive_summary(dict(f))


@st.cache_data(ttl=600)
def trend(f): return kpi.monthly_trend(dict(f))


o = opts()

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### CommerceIQ")
    st.markdown('<div class="note">B2B commerce performance console<br>'
                'Synthetic data, portfolio project</div>', unsafe_allow_html=True)
    st.divider()
    page = st.radio("View", PAGES, label_visibility="collapsed")
    st.divider()
    st.markdown("**Filters**")
    months = o["months"]
    mf, mt = st.select_slider("Period", options=months,
                              value=(months[0], months[-1]),
                              format_func=lambda m: f"{str(m)[4:]}/{str(m)[:4]}")
    regions = st.multiselect("Region", o["regions"])
    cats = st.multiselect("Category", o["categories"])
    segs = st.multiselect("Customer segment", o["segments"])
    chans = st.multiselect("Traffic channel", o["channels"])

F = {"month_from": mf, "month_to": mt, "regions": regions,
     "categories": cats, "segments": segs, "channels": chans}
FK = tuple(sorted((k, tuple(v) if isinstance(v, list) else v) for k, v in F.items()))


def dl(df: pd.DataFrame, name: str):
    c1, c2 = st.columns([1, 9])
    with c1:
        st.download_button("CSV", df.to_csv(index=False).encode(),
                           f"{name}.csv", "text/csv", key=f"dl_{name}")


def disclaimer():
    st.markdown('<div class="disclaimer">Synthetic data. This is an independent '
                'portfolio project and is not affiliated with, endorsed by, or '
                'built on data from any company.</div>', unsafe_allow_html=True)


# ============================================================== PAGE 1
if page == "Executive overview":
    st.markdown("# Executive overview")
    st.markdown('<div class="ciq-sub">Business performance against plan, with the '
                'drivers behind the movement.</div>', unsafe_allow_html=True)
    disclaimer()

    s = exec_summary(FK)
    tr = trend(FK)
    mom = None
    if len(tr) >= 2:
        prev, cur = tr.net_revenue.iloc[-2], tr.net_revenue.iloc[-1]
        mom = 100 * (cur - prev) / prev if prev else None

    st.markdown(T.kpi_row([
        T.kpi_card("Net revenue", T.fmt_inr(s["net_revenue"]), mom),
        T.kpi_card("Gross profit", T.fmt_inr(s["gross_profit"])),
        T.kpi_card("Gross margin", f'{s["gross_margin_pct"]:.1f}%'),
        T.kpi_card("Orders", f'{s["orders"]:,.0f}'),
        T.kpi_card("Active customers", f'{s["active_customers"]:,.0f}'),
        T.kpi_card("Avg order value", T.fmt_inr(s["avg_order_value"])),
        T.kpi_card("Conversion", f'{s["conversion_pct"]:.2f}%'),
        T.kpi_card("Contribution", T.fmt_inr(s["contribution_margin"])),
    ]), unsafe_allow_html=True)

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("## Revenue and orders by month")
        fig = go.Figure()
        fig.add_bar(x=tr.month_key.astype(str), y=tr.net_revenue,
                    name="Net revenue", marker_color=T.ACCENT, opacity=.85)
        fig.add_scatter(x=tr.month_key.astype(str), y=tr.orders, name="Orders",
                        yaxis="y2", mode="lines+markers",
                        line=dict(color=T.WARN, width=2))
        fig.update_layout(height=330, yaxis=dict(title="Net revenue"),
                          yaxis2=dict(title="Orders", overlaying="y", side="right",
                                      showgrid=False, tickfont=dict(color=T.MUTED)))
        fig.update_xaxes(type="category")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("## Revenue by category")
        cat = runfile("executive/03_category_contribution.sql")
        fig = px.bar(cat.sort_values("net_revenue"), x="net_revenue", y="category",
                     orientation="h", height=330)
        fig.update_traces(marker_color=T.ACCENT)
        st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("## Growth decomposition")
        d = runfile("executive/02_revenue_growth_decomposition.sql")
        fig = go.Figure()
        fig.add_bar(x=d.month_key.astype(str), y=d.volume_effect, name="Volume effect",
                    marker_color=T.ACCENT)
        fig.add_bar(x=d.month_key.astype(str), y=d.aov_effect, name="AOV effect",
                    marker_color=T.WARN)
        fig.update_layout(barmode="relative", height=300)
        fig.update_xaxes(type="category")
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('<div class="note">The two effects sum exactly to the revenue '
                    'delta, so the bridge always closes.</div>', unsafe_allow_html=True)
    with c2:
        st.markdown("## Regional performance")
        reg = run("""SELECT g.region, COUNT(*) orders, SUM(o.net_revenue) net_revenue,
                            SUM(o.gross_profit) gross_profit
                       FROM mart.fact_orders o
                       JOIN mart.dim_geography g ON g.geography_key=o.geography_key
                      WHERE o.order_status='completed' GROUP BY 1 ORDER BY 3 DESC""")
        fig = px.bar(reg, x="region", y="net_revenue", height=300)
        fig.update_traces(marker_color=T.SERIES[1])
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("## Monthly detail")
    md = runfile("executive/01_monthly_business_performance.sql")
    st.dataframe(md, use_container_width=True, hide_index=True)
    dl(md, "monthly_business_performance")

# ============================================================== PAGE 2
elif page == "Campaign performance":
    st.markdown("# Campaign performance")
    st.markdown('<div class="ciq-sub">Spend efficiency, acquisition cost and the '
                'campaigns that should lose budget.</div>', unsafe_allow_html=True)
    disclaimer()

    r = runfile("campaigns/01_campaign_roi_ranking.sql")
    tot_spend, tot_rev = r.spend.sum(), r.attributed_revenue.sum()
    tot_profit = r.attributed_gross_profit.sum()
    st.markdown(T.kpi_row([
        T.kpi_card("Marketing spend", T.fmt_inr(tot_spend)),
        T.kpi_card("Attributed revenue", T.fmt_inr(tot_rev)),
        T.kpi_card("Blended ROAS", f"{tot_rev/tot_spend:.2f}x" if tot_spend else "n/a"),
        T.kpi_card("Profit after spend", T.fmt_inr(tot_profit - tot_spend),
                   good_is_up=True),
        T.kpi_card("Impressions", f"{r.impressions.sum():,.0f}"),
        T.kpi_card("Clicks", f"{r.clicks.sum():,.0f}"),
        T.kpi_card("Blended CTR", f"{100*r.clicks.sum()/r.impressions.sum():.2f}%"),
        T.kpi_card("Campaigns live", f"{len(r):,}"),
    ]), unsafe_allow_html=True)

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("## Spend versus attributed revenue")
        fig = px.scatter(r, x="spend", y="attributed_revenue", size="orders",
                         color="roas", hover_name="campaign_name",
                         color_continuous_scale=["#D9534F", "#D99A26", "#2FAE6B"],
                         height=380)
        mx = max(r.spend.max(), 1)
        fig.add_scatter(x=[0, mx], y=[0, mx], mode="lines", name="break-even 1.0x",
                        line=dict(color=T.MUTED, dash="dot", width=1))
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("## Channel efficiency")
        ch = runfile("campaigns/04_channel_performance.sql")
        fig = px.bar(ch.sort_values("revenue_per_session"), x="revenue_per_session",
                     y="channel_name", orientation="h", height=380)
        fig.update_traces(marker_color=T.SERIES[4])
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("## Budget reallocation shortlist")
    low = runfile("campaigns/02_high_traffic_low_conversion.sql")
    flagged = low[low.flag.str.startswith("REVIEW")]
    st.markdown(f'<div class="panel"><b>{len(flagged)} campaigns</b> convert traffic '
                f'at under 0.6x their fair share, consuming '
                f'<b>{T.fmt_inr(flagged.spend.sum())}</b> of spend. Reallocating that '
                f'budget at the blended ROAS of {tot_rev/tot_spend:.1f}x is the '
                f'scenario modelled in case study 1.</div>', unsafe_allow_html=True)
    st.dataframe(flagged, use_container_width=True, hide_index=True)
    dl(flagged, "budget_reallocation_shortlist")

    st.markdown("## Acquisition cost trend")
    cac = runfile("campaigns/03_cac_trend.sql")
    fig = go.Figure()
    fig.add_scatter(x=cac.month_key.astype(str), y=cac.cac, name="CAC",
                    mode="lines+markers", line=dict(color=T.BAD, width=2))
    fig.add_scatter(x=cac.month_key.astype(str), y=cac.cac_3m_rolling,
                    name="3-month rolling", mode="lines",
                    line=dict(color=T.MUTED, dash="dash", width=1.5))
    fig.update_layout(height=300)
    fig.update_xaxes(type="category")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(r.head(40), use_container_width=True, hide_index=True)
    dl(r, "campaign_roi_ranking")

# ============================================================== PAGE 3
elif page == "Traffic & funnel":
    st.markdown("# Traffic and conversion funnel")
    st.markdown('<div class="ciq-sub">Where sessions come from and where buyers '
                'drop out.</div>', unsafe_allow_html=True)
    disclaimer()

    fn = runfile("traffic/01_conversion_funnel.sql")
    st.markdown(T.kpi_row([
        T.kpi_card("Sessions", f"{fn.sessions_at_stage.iloc[0]:,.0f}"),
        T.kpi_card("Product views", f"{fn.sessions_at_stage.iloc[1]:,.0f}"),
        T.kpi_card("Add to cart", f"{fn.sessions_at_stage.iloc[2]:,.0f}"),
        T.kpi_card("Reached checkout", f"{fn.sessions_at_stage.iloc[3]:,.0f}"),
        T.kpi_card("Purchases", f"{fn.sessions_at_stage.iloc[4]:,.0f}"),
        T.kpi_card("Session conversion", f"{fn.cumulative_pct.iloc[4]:.2f}%"),
    ]), unsafe_allow_html=True)

    c1, c2 = st.columns([2, 3])
    with c1:
        st.markdown("## Funnel")
        fig = go.Figure(go.Funnel(y=fn.stage, x=fn.sessions_at_stage,
                                  marker=dict(color=T.SERIES[:5]),
                                  textinfo="value+percent previous"))
        fig.update_layout(height=360)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("## Funnel by device")
        dev = runfile("traffic/02_funnel_by_device.sql")
        fig = go.Figure()
        for col, nm in [("product_view_pct","Product view"), ("cart_pct","Add to cart"),
                        ("checkout_pct","Checkout"), ("checkout_completion_pct","Completion")]:
            fig.add_bar(x=dev.device_type, y=dev[col], name=nm)
        fig.update_layout(barmode="group", height=360, yaxis_title="% of prior step")
        st.plotly_chart(fig, use_container_width=True)

    worst = dev.sort_values("checkout_completion_pct").iloc[0]
    best = dev.sort_values("checkout_completion_pct").iloc[-1]
    gap = best.checkout_completion_pct - worst.checkout_completion_pct
    st.markdown(f'<div class="panel"><b>Bottleneck.</b> Every device reaches checkout '
                f'at a near identical rate, then {worst.device_type} completes at '
                f'<b>{worst.checkout_completion_pct:.1f}%</b> against '
                f'{best.device_type} at <b>{best.checkout_completion_pct:.1f}%</b>, a gap of '
                f'<b>{gap:.1f} points</b> isolated to the checkout step. '
                f'{int(worst.abandoned_checkouts):,} {worst.device_type.lower()} checkouts '
                f'were abandoned.</div>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("## New versus returning")
        nr = runfile("traffic/03_new_vs_returning.sql")
        fig = px.line(nr, x=nr.month_key.astype(str), y="conv_pct", color="visitor_type",
                      markers=True, height=300)
        fig.update_xaxes(type="category", title="month")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("## Traffic mix by month")
        mix = runfile("traffic/04_traffic_source_mix.sql")
        fig = px.area(mix, x=mix.month_key.astype(str), y="share_of_month_pct",
                      color="channel_name", height=300)
        fig.update_xaxes(type="category", title="month")
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(dev, use_container_width=True, hide_index=True)
    dl(dev, "funnel_by_device")

# ============================================================== PAGE 4
elif page == "Customer intelligence":
    st.markdown("# Customer intelligence")
    st.markdown('<div class="ciq-sub">Who buys, who comes back, and who is worth '
                'retaining.</div>', unsafe_allow_html=True)
    disclaimer()

    seg = runfile("customers/03_segment_profitability.sql")
    rep = runfile("customers/04_repeat_purchase_rate.sql")
    st.markdown(T.kpi_row([
        T.kpi_card("Buying customers", f"{seg.buyers.sum():,.0f}"),
        T.kpi_card("Registered", f"{seg.registered.sum():,.0f}"),
        T.kpi_card("Activation", f"{100*seg.buyers.sum()/seg.registered.sum():.1f}%"),
        T.kpi_card("Avg 90-day repeat", f"{rep.repeat_90d_pct.mean():.1f}%"),
        T.kpi_card("Revenue per customer",
                   T.fmt_inr(seg.net_revenue.sum()/max(seg.buyers.sum(),1))),
        T.kpi_card("Orders per buyer",
                   f"{seg.orders.sum()/max(seg.buyers.sum(),1):.2f}"),
    ]), unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("## Segment value")
        fig = px.scatter(seg, x="avg_order_value", y="revenue_per_customer",
                         size="buyers", color="segment", text="segment", height=360)
        fig.update_traces(textposition="top center", textfont=dict(size=10))
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("## Cohort retention")
        co = runfile("customers/01_cohort_retention.sql")
        pv = co.pivot_table(index="cohort_month", columns="months_since",
                            values="retention_pct", aggfunc="max")
        fig = px.imshow(pv, aspect="auto", color_continuous_scale="Blues",
                        labels=dict(color="retention %"), height=360)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("## RFM segments")
    rfm = runfile("customers/02_rfm_segmentation.sql")
    agg = (rfm.groupby("rfm_segment")
              .agg(customers=("customer_id","count"),
                   revenue=("monetary","sum"),
                   avg_recency_days=("recency_days","mean"),
                   avg_frequency=("frequency","mean"))
              .reset_index().sort_values("revenue", ascending=False))
    c1, c2 = st.columns([2, 3])
    with c1:
        fig = px.bar(agg, x="revenue", y="rfm_segment", orientation="h", height=300)
        fig.update_traces(marker_color=T.SERIES[3])
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.dataframe(agg, use_container_width=True, hide_index=True)
    atrisk = rfm[rfm.rfm_segment == "At risk high value"]
    st.markdown(f'<div class="panel"><b>{len(atrisk):,} customers</b> are high value '
                f'but have not ordered recently, carrying '
                f'<b>{T.fmt_inr(atrisk.monetary.sum())}</b> of historic revenue. '
                f'This is the retention priority list.</div>', unsafe_allow_html=True)
    dl(rfm, "rfm_segmentation")

# ============================================================== PAGE 5
elif page == "Product & commercial":
    st.markdown("# Product and commercial performance")
    st.markdown('<div class="ciq-sub">What sells, what earns, and what discounting '
                'costs.</div>', unsafe_allow_html=True)
    disclaimer()

    cat = runfile("executive/03_category_contribution.sql")
    st.markdown(T.kpi_row([
        T.kpi_card("Categories", f"{len(cat)}"),
        T.kpi_card("Net revenue", T.fmt_inr(cat.net_revenue.sum())),
        T.kpi_card("Gross profit", T.fmt_inr(cat.gross_profit.sum())),
        T.kpi_card("Blended margin",
                   f"{100*cat.gross_profit.sum()/cat.net_revenue.sum():.1f}%"),
        T.kpi_card("Units sold", f"{cat.units.sum():,.0f}"),
    ]), unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("## Revenue share against profit share")
        fig = go.Figure()
        fig.add_bar(x=cat.category, y=cat.revenue_share_pct, name="Revenue share",
                    marker_color=T.ACCENT)
        fig.add_bar(x=cat.category, y=cat.profit_share_pct, name="Profit share",
                    marker_color=T.GOOD)
        fig.update_layout(barmode="group", height=330)
        st.plotly_chart(fig, use_container_width=True)
        dilute = cat[cat.share_gap_pts < -3]
        if len(dilute):
            st.markdown('<div class="note">Margin dilutive: ' +
                        ", ".join(f"{r.category} ({r.share_gap_pts:+.1f} pts)"
                                  for r in dilute.itertuples()) + "</div>",
                        unsafe_allow_html=True)
    with c2:
        st.markdown("## Bulk versus standard orders")
        bulk = run("""SELECT CASE WHEN is_bulk_order THEN 'Bulk' ELSE 'Standard' END AS order_type,
                             COUNT(*) orders, AVG(net_revenue) aov,
                             SUM(net_revenue) revenue,
                             100.0*SUM(gross_profit)/NULLIF(SUM(net_revenue),0) margin_pct
                        FROM mart.fact_orders WHERE order_status='completed'
                       GROUP BY 1""")
        fig = px.bar(bulk, x="order_type", y="aov", height=330, text_auto=".2s")
        fig.update_traces(marker_color=T.SERIES[2])
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(bulk, use_container_width=True, hide_index=True)

    st.markdown("## Top and bottom products by gross profit")
    prod = run("""SELECT p.product_id, p.product_name, p.category,
                         SUM(i.quantity) units, SUM(i.line_net_revenue) revenue,
                         SUM(i.line_gross_profit) gross_profit,
                         100.0*SUM(i.line_gross_profit)/NULLIF(SUM(i.line_net_revenue),0) margin_pct
                    FROM mart.fact_order_items i
                    JOIN mart.fact_orders o ON o.order_id=i.order_id AND o.order_status='completed'
                    JOIN mart.dim_product p ON p.product_key=i.product_key
                   GROUP BY 1,2,3""")
    t1, t2 = st.tabs(["Top 20", "Bottom 20"])
    with t1: st.dataframe(prod.nlargest(20,"gross_profit"), use_container_width=True, hide_index=True)
    with t2: st.dataframe(prod.nsmallest(20,"gross_profit"), use_container_width=True, hide_index=True)
    dl(prod, "product_performance")

# ============================================================== PAGE 6
elif page == "Experience & operations":
    st.markdown("# Customer experience and operations")
    st.markdown('<div class="ciq-sub">Delivery reliability, returns and what they '
                'are associated with.</div>', unsafe_allow_html=True)
    disclaimer()

    dp = runfile("operations/01_delivery_performance.sql")
    link = runfile("operations/02_delivery_csat_repeat_link.sql")
    ret = runfile("operations/03_returns_and_cancellations.sql")
    overall_ot = 100*dp.on_time.sum()/dp.deliveries.sum()
    st.markdown(T.kpi_row([
        T.kpi_card("Deliveries", f"{dp.deliveries.sum():,.0f}"),
        T.kpi_card("On-time rate", f"{overall_ot:.1f}%"),
        T.kpi_card("Avg CSAT", f"{(link.avg_csat*link.feedback_count).sum()/link.feedback_count.sum():.2f}"),
        T.kpi_card("Units returned", f"{ret.units_returned.sum():,.0f}"),
        T.kpi_card("Refunds", T.fmt_inr(ret.refunds.sum())),
    ]), unsafe_allow_html=True)

    st.markdown("## On-time delivery by region")
    fig = px.line(dp, x=dp.month_key.astype(str), y="on_time_pct", color="region",
                  markers=True, height=340)
    fig.update_xaxes(type="category", title="month")
    fig.add_hline(y=85, line_dash="dot", line_color=T.WARN,
                  annotation_text="85% service level", annotation_font_color=T.MUTED)
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("## Delivery outcome and customer response")
        st.dataframe(link, use_container_width=True, hide_index=True)
        st.markdown('<div class="note"><b>Observational, not causal.</b> Late '
                    'deliveries are not randomly assigned; they cluster in regions '
                    'and periods that differ in other ways. The CSAT gap is large '
                    'and consistent, the repeat-purchase gap is small. Size the '
                    'opportunity, then run a controlled test before attributing '
                    'churn to delivery.</div>', unsafe_allow_html=True)
    with c2:
        st.markdown("## Return rate by category")
        fig = px.bar(ret.sort_values("value_return_rate_pct"),
                     x="value_return_rate_pct", y="category", orientation="h", height=320)
        fig.update_traces(marker_color=T.BAD)
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(ret, use_container_width=True, hide_index=True)
    dl(dp, "delivery_performance")

# ============================================================== PAGE 7
elif page == "Initiative tracker":
    st.markdown("# Business initiative tracker")
    st.markdown('<div class="ciq-sub">Target against actual, budget utilisation and '
                'what needs intervention.</div>', unsafe_allow_html=True)
    disclaimer()

    init = run("""
      SELECT i.initiative_id, i.initiative_name, i.business_objective, i.owner_role,
             i.start_date, i.end_date, i.target_kpi_name,
             SUM(f.target_value)   AS target_value,
             SUM(f.actual_value)   AS actual_value,
             SUM(f.budget_allocated) AS budget_allocated,
             SUM(f.budget_spent)     AS budget_spent,
             COUNT(*) FILTER (WHERE f.milestone_completed) AS milestones_done,
             COUNT(*) AS months_tracked
        FROM mart.dim_business_initiative i
        JOIN mart.fact_initiative_performance f ON f.initiative_key=i.initiative_key
       GROUP BY 1,2,3,4,5,6,7 ORDER BY 1""")
    init["attainment_pct"] = 100*init.actual_value/init.target_value
    init["variance_pct"] = init.attainment_pct - 100
    init["budget_util_pct"] = 100*init.budget_spent/init.budget_allocated
    # documented RAG rule: Green >= 95% of target, Amber 80-95%, Red < 80%
    init["status"] = pd.cut(init.attainment_pct, [-1, 80, 95, 1e9],
                            labels=["Red", "Amber", "Green"]).astype(str)
    init["next_action"] = init.status.map({
        "Red": "Escalate to owner, re-plan or stop",
        "Amber": "Weekly review until back on plan",
        "Green": "Continue, no intervention"})

    counts = init.status.value_counts()
    st.markdown(T.kpi_row([
        T.kpi_card("Initiatives", f"{len(init)}"),
        T.kpi_card("On track (Green)", f"{counts.get('Green',0)}"),
        T.kpi_card("At risk (Amber)", f"{counts.get('Amber',0)}", good_is_up=False),
        T.kpi_card("Off track (Red)", f"{counts.get('Red',0)}", good_is_up=False),
        T.kpi_card("Budget allocated", T.fmt_inr(init.budget_allocated.sum())),
        T.kpi_card("Budget spent", T.fmt_inr(init.budget_spent.sum())),
    ]), unsafe_allow_html=True)
    st.markdown('<div class="note">RAG rule: Green at or above 95% of target, '
                'Amber 80 to 95%, Red below 80%.</div>', unsafe_allow_html=True)

    for r in init.itertuples():
        st.markdown(
            f'<div class="panel">{T.rag(r.status)} &nbsp;<b>{r.initiative_id} · '
            f'{r.initiative_name}</b><br>'
            f'<span class="note">{r.business_objective} · owner {r.owner_role} · '
            f'{r.start_date} to {r.end_date} · KPI {r.target_kpi_name}<br>'
            f'Attainment <b>{r.attainment_pct:.1f}%</b> '
            f'(variance {r.variance_pct:+.1f} pts) · '
            f'budget used {r.budget_util_pct:.1f}% of {T.fmt_inr(r.budget_allocated)} · '
            f'milestones {r.milestones_done}/{r.months_tracked}<br>'
            f'Next action: {r.next_action}</span></div>', unsafe_allow_html=True)
    dl(init, "initiative_tracker")

# ============================================================== PAGE 8
elif page == "Data quality":
    st.markdown("# Data quality and pipeline monitoring")
    st.markdown('<div class="ciq-sub">Whether the numbers on the other seven pages '
                'can be trusted.</div>', unsafe_allow_html=True)
    disclaimer()

    dq = runfile("validation/01_data_quality_tests.sql")
    audit = run("""SELECT run_id, pipeline_step, started_at, duration_seconds,
                          source_records, loaded_records, rejected_records, status
                     FROM ops.pipeline_audit ORDER BY run_id DESC LIMIT 40""")
    last_ok = run("""SELECT MAX(finished_at) AS last_success FROM ops.pipeline_audit
                      WHERE status='success'""").last_success.iloc[0]
    counts = run("""SELECT 'fact_orders' t, COUNT(*) n FROM mart.fact_orders
                    UNION ALL SELECT 'fact_order_items', COUNT(*) FROM mart.fact_order_items
                    UNION ALL SELECT 'fact_sessions', COUNT(*) FROM mart.fact_sessions
                    UNION ALL SELECT 'fact_customer_events', COUNT(*) FROM mart.fact_customer_events
                    UNION ALL SELECT 'fact_campaign_performance', COUNT(*) FROM mart.fact_campaign_performance
                    UNION ALL SELECT 'fact_deliveries', COUNT(*) FROM mart.fact_deliveries
                    UNION ALL SELECT 'fact_returns', COUNT(*) FROM mart.fact_returns
                    UNION ALL SELECT 'dim_customer', COUNT(*) FROM mart.dim_customer
                    UNION ALL SELECT 'dim_product', COUNT(*) FROM mart.dim_product
                    ORDER BY 2 DESC""")
    passed = int(dq.passed.sum())
    st.markdown(T.kpi_row([
        T.kpi_card("Tests passed", f"{passed}/{len(dq)}"),
        T.kpi_card("Last successful load", str(last_ok)[:19] if last_ok else "never"),
        T.kpi_card("Rows in mart", f"{counts.n.sum():,.0f}"),
        T.kpi_card("Rejected rows",
                   f"{int(audit.rejected_records.fillna(0).sum()):,}", good_is_up=False),
        T.kpi_card("Quarantined",
                   f"{run('SELECT COUNT(*) n FROM ops.quarantine').n.iloc[0]:,}",
                   good_is_up=False),
    ]), unsafe_allow_html=True)

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("## Test results")
        st.dataframe(dq, use_container_width=True, hide_index=True)
    with c2:
        st.markdown("## Row counts")
        st.dataframe(counts, use_container_width=True, hide_index=True)
    st.markdown("## Pipeline execution history")
    st.dataframe(audit, use_container_width=True, hide_index=True)
    dl(audit, "pipeline_audit")
