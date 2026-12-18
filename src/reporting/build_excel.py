"""Management reporting workbook.

Eight sheets for stakeholders who do not open the console.  Values come from
the same KPI layer as both dashboards, so the three cannot disagree.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from analytics import agent, kpi  # noqa: E402
from generator import config as GC  # noqa: E402

OUT = ROOT / "excel"
OUT.mkdir(exist_ok=True)
PATH = OUT / "CommerceIQ_Management_Report.xlsx"

NAVY, SLATE, GREY = "#13202E", "#2C3E50", "#64748B"
GOOD, WARN, BAD = "#2FB37A", "#E0A32E", "#E0564F"


def main():
    monthly  = kpi.run_file("executive/01_monthly_business_performance.sql")
    decomp   = kpi.run_file("executive/02_revenue_growth_decomposition.sql")
    category = kpi.run_file("executive/03_category_contribution.sql")
    camp     = kpi.run_file("campaigns/01_campaign_roi_ranking.sql")
    channel  = kpi.run_file("campaigns/04_channel_performance.sql")
    funnel   = kpi.run_file("traffic/01_conversion_funnel.sql")
    device   = kpi.run_file("traffic/02_funnel_by_device.sql")
    segment  = kpi.run_file("customers/03_segment_profitability.sql")
    repeat   = kpi.run_file("customers/04_repeat_purchase_rate.sql")
    delivery = kpi.run_file("operations/01_delivery_performance.sql")
    dq       = kpi.run_file("validation/01_data_quality_tests.sql")
    head     = kpi.executive_summary({})
    findings = agent.run()

    init = kpi.q("""
        SELECT i.initiative_id, i.initiative_name, i.owner_role, i.target_kpi_name,
               SUM(f.target_value) target_value, SUM(f.actual_value) actual_value,
               SUM(f.budget_allocated) budget_allocated, SUM(f.budget_spent) budget_spent
          FROM mart.dim_business_initiative i
          JOIN mart.fact_initiative_performance f ON f.initiative_key=i.initiative_key
         GROUP BY 1,2,3,4 ORDER BY 1""")
    init["attainment_pct"] = 100*init.actual_value/init.target_value
    init["budget_util_pct"] = 100*init.budget_spent/init.budget_allocated
    init["status"] = pd.cut(init.attainment_pct, [-1,80,95,1e9],
                            labels=["Red","Amber","Green"]).astype(str)

    with pd.ExcelWriter(PATH, engine="xlsxwriter") as xl:
        wb = xl.book
        f_title = wb.add_format({"bold":True,"font_size":15,"font_color":NAVY})
        f_sub   = wb.add_format({"font_size":9,"font_color":GREY,"italic":True})
        f_hd    = wb.add_format({"bold":True,"bg_color":NAVY,"font_color":"white",
                                 "border":1,"align":"center","valign":"vcenter","text_wrap":True})
        f_lab   = wb.add_format({"bold":True,"font_color":SLATE})
        f_inr   = wb.add_format({"num_format":'₹#,##0'})
        f_inr2  = wb.add_format({"num_format":'₹#,##0.00'})
        f_pct   = wb.add_format({"num_format":'0.0"%"'})
        f_num   = wb.add_format({"num_format":'#,##0'})
        f_big   = wb.add_format({"bold":True,"font_size":13,"font_color":NAVY,"num_format":'₹#,##0'})
        f_bigN  = wb.add_format({"bold":True,"font_size":13,"font_color":NAVY,"num_format":'#,##0'})
        f_bigP  = wb.add_format({"bold":True,"font_size":13,"font_color":NAVY,"num_format":'0.00"%"'})
        f_wrap  = wb.add_format({"text_wrap":True,"valign":"top"})

        def sheet(df, name, widths=None, fmts=None, start=3, title=None, sub=None):
            df.to_excel(xl, sheet_name=name, index=False, startrow=start, header=False)
            ws = xl.sheets[name]
            ws.write(0, 0, title or name, f_title)
            if sub: ws.write(1, 0, sub, f_sub)
            for c, col in enumerate(df.columns):
                ws.write(start-1, c, col.replace("_"," ").title(), f_hd)
                ws.set_column(c, c, (widths or {}).get(col, 15), (fmts or {}).get(col))
            ws.freeze_panes(start, 0)
            ws.autofilter(start-1, 0, start-1+len(df), len(df.columns)-1)
            return ws

        # ---------------- 1. Executive summary
        ws = wb.add_worksheet("Executive Summary")
        xl.sheets["Executive Summary"] = ws
        ws.write(0,0,"CommerceIQ management report", f_title)
        ws.write(1,0,f"Generated {dt.datetime.now():%d %b %Y %H:%M} · synthetic data · "
                     f"independent portfolio project, no company affiliation", f_sub)
        ws.set_column(0,0,34); ws.set_column(1,1,20); ws.set_column(2,2,20); ws.set_column(3,3,14)
        rows = [
            ("Net revenue", head["net_revenue"], GC.PLAN["net_revenue_inr"], f_big),
            ("Gross profit", head["gross_profit"], None, f_big),
            ("Gross margin %", head["gross_margin_pct"], GC.PLAN["gross_margin_pct"], f_bigP),
            ("Orders", head["orders"], GC.PLAN["orders"], f_bigN),
            ("Active customers", head["active_customers"], GC.PLAN["active_customers"], f_bigN),
            ("Average order value", head["avg_order_value"], None, f_big),
            ("Session conversion %", head["conversion_pct"], GC.PLAN["session_conversion_pct"], f_bigP),
            ("Marketing spend", head["marketing_spend"], GC.PLAN["marketing_spend_inr"], f_big),
            ("Contribution after spend", head["contribution_margin"], None, f_big),
            ("Blended ROAS", head["roas"], None, f_bigN),
        ]
        ws.write(3,0,"Measure",f_hd); ws.write(3,1,"Actual",f_hd)
        ws.write(3,2,"Plan",f_hd); ws.write(3,3,"% of plan",f_hd)
        for i,(lab,val,plan,fm) in enumerate(rows):
            r = 4+i
            ws.write(r,0,lab,f_lab); ws.write_number(r,1,float(val),fm)
            if plan is not None:
                ws.write_number(r,2,float(plan),fm)
                ws.write_formula(r,3,f"=IF(C{r+1}=0,\"\",B{r+1}/C{r+1})",
                                 wb.add_format({"num_format":'0.0%'}))
        ws.conditional_format(4,3,4+len(rows),3, {"type":"3_color_scale",
            "min_color":BAD,"mid_color":WARN,"max_color":GOOD})
        ws.write(len(rows)+6,0,"Agent findings requiring attention", f_lab)
        r = len(rows)+7
        ws.write(r,0,"ID",f_hd); ws.write(r,1,"Severity",f_hd); ws.write(r,2,"Finding",f_hd)
        ws.set_column(2,2,110)
        for f in [x for x in findings if x["severity"] in ("high","medium")]:
            r += 1
            ws.write(r,0,f["id"]); ws.write(r,1,f["severity"].title())
            ws.write(r,2,f["headline"], f_wrap)

        # ---------------- 2..8
        sheet(monthly,"Monthly Performance",
              {"month_key":12,"net_revenue":16,"gross_profit":16,"avg_order_value":16},
              {"net_revenue":f_inr,"gross_profit":f_inr,"gmv":f_inr,"avg_order_value":f_inr,
               "sessions":f_num,"orders":f_num},
              title="Monthly business performance",
              sub="Weighted ratios throughout; conversion is orders over sessions, never an average of rates")
        sheet(decomp,"Growth Decomposition",
              {"prior_revenue":16,"current_revenue":16,"revenue_delta":16,
               "volume_effect":16,"aov_effect":16,"effects_total":16,"primary_driver":14},
              {k:f_inr for k in ["prior_revenue","current_revenue","revenue_delta",
                                 "volume_effect","aov_effect","effects_total"]},
              title="Revenue growth decomposition",
              sub="Volume effect plus AOV effect equals the revenue delta exactly; the bridge closes")
        sheet(category,"Category",
              {"category":22,"net_revenue":16,"gross_profit":16},
              {"net_revenue":f_inr,"gross_profit":f_inr,"units":f_num},
              title="Category contribution",
              sub="A negative share gap means the category takes more revenue share than profit share")
        sheet(camp.head(60),"Campaigns",
              {"campaign_name":42,"objective":28,"spend":14,"attributed_revenue":18},
              {"spend":f_inr,"attributed_revenue":f_inr,"attributed_gross_profit":f_inr,
               "cost_per_acquisition":f_inr,"contribution_after_spend":f_inr,
               "impressions":f_num,"clicks":f_num},
              title="Campaign performance, top 60 by ROAS",
              sub="ROAS is total revenue over total spend, a weighted ratio. Attribution is last touch.")
        tw = sheet(channel,"Traffic",{"channel_name":24},{"sessions":f_num,"net_revenue":f_inr,
              "revenue_per_session":f_inr2}, title="Traffic and channel performance")
        device.to_excel(xl, sheet_name="Traffic", index=False, startrow=len(channel)+7)
        tw.write(len(channel)+5,0,"Funnel by device", f_lab)
        funnel.to_excel(xl, sheet_name="Traffic", index=False, startrow=len(channel)+len(device)+11)
        tw.write(len(channel)+len(device)+9,0,"Overall funnel", f_lab)
        sw = sheet(segment,"Customers",{"segment":26},
              {"net_revenue":f_inr,"avg_order_value":f_inr,"revenue_per_customer":f_inr,
               "registered":f_num,"buyers":f_num,"orders":f_num},
              title="Customer segment profitability")
        repeat.to_excel(xl, sheet_name="Customers", index=False, startrow=len(segment)+7)
        sw.write(len(segment)+5,0,"90-day repeat purchase by cohort", f_lab)
        iw = sheet(init,"Initiatives",{"initiative_name":34,"business_objective":40,"owner_role":26},
              {"target_value":f_num,"actual_value":f_num,"budget_allocated":f_inr,
               "budget_spent":f_inr,"attainment_pct":f_pct,"budget_util_pct":f_pct},
              title="Business initiative tracker",
              sub="RAG rule: Green at or above 95% of target, Amber 80 to 95%, Red below 80%")
        col = list(init.columns).index("status")
        iw.conditional_format(3,col,3+len(init),col,
            {"type":"text","criteria":"containing","value":"Red",
             "format":wb.add_format({"bg_color":"#FDE7E6","font_color":"#9B2C2A","bold":True})})
        iw.conditional_format(3,col,3+len(init),col,
            {"type":"text","criteria":"containing","value":"Amber",
             "format":wb.add_format({"bg_color":"#FEF4E2","font_color":"#8A5A00","bold":True})})
        iw.conditional_format(3,col,3+len(init),col,
            {"type":"text","criteria":"containing","value":"Green",
             "format":wb.add_format({"bg_color":"#E6F6EE","font_color":"#1B6B49","bold":True})})
        dw = sheet(dq,"Data Quality",{"test_name":38,"category":16,"detail":40},
              title="Data quality test results",
              sub="Each row is one assertion run against the warehouse")
        pcol = list(dq.columns).index("passed")
        dw.conditional_format(3,pcol,3+len(dq),pcol,
            {"type":"cell","criteria":"==","value":"FALSE",
             "format":wb.add_format({"bg_color":"#FDE7E6","font_color":"#9B2C2A","bold":True})})
        delivery.to_excel(xl, sheet_name="Data Quality", index=False, startrow=len(dq)+7)
        dw.write(len(dq)+5,0,"Delivery performance by region and month", f_lab)

        # ---------------- KPI definitions
        defs = pd.DataFrame([
            ("Net revenue","GMV minus discount plus shipping fee","fact_orders","completed orders only"),
            ("Gross profit","Net revenue minus product cost","fact_orders","excludes marketing spend"),
            ("Gross margin %","Gross profit / net revenue","fact_orders","weighted, not an average of rates"),
            ("Average order value","Net revenue / completed orders","fact_orders",""),
            ("Session conversion %","Orders / sessions","fact_orders, fact_sessions","weighted"),
            ("ROAS","Attributed revenue / spend","fact_orders, fact_campaign_performance","last-touch attribution"),
            ("CAC","Paid spend / first orders attributed to a paid campaign","fact_campaign_performance","organic excluded from denominator"),
            ("Checkout completion %","Purchases / sessions reaching checkout","fact_sessions","isolates the checkout step"),
            ("90-day repeat rate","Customers ordering again within 90 days / new customers","fact_orders","cohort by first order month"),
            ("On-time delivery %","Deliveries meeting promised date / all deliveries","fact_deliveries","85% service level"),
            ("Return-adjusted margin","(Gross profit minus refunds) / net revenue","fact_order_items, fact_returns","the number that matters for category profitability"),
            ("Contribution after spend","Gross profit minus marketing spend","derived",""),
            ("Initiative attainment","Cumulative actual / cumulative target","fact_initiative_performance","RAG 95 / 80"),
        ], columns=["KPI","Formula","Source tables","Notes"])
        sheet(defs,"KPI Definitions",{"KPI":26,"Formula":56,"Source tables":34,"Notes":46},
              title="KPI definitions",
              sub="Every ratio is computed as sum of numerator over sum of denominator")

    print(f"wrote {PATH}  ({PATH.stat().st_size/1024:.0f} KB)")
    return PATH


if __name__ == "__main__":
    main()
