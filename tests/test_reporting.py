"""The three outputs must agree, because they share one KPI layer."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from analytics import kpi  # noqa: E402


def test_console_json_matches_the_warehouse():
    p = ROOT / "docs" / "data" / "commerceiq.json"
    assert p.exists(), "console data has not been exported"
    bundle = json.loads(p.read_text())
    live = kpi.executive_summary({})
    for key in ["net_revenue", "orders", "gross_profit", "active_customers"]:
        a, b = float(bundle["headline"][key]), float(live[key])
        assert abs(a - b) < 1.0, f"{key} differs: console {a} vs warehouse {b}"


def test_console_carries_every_view_its_pages_need():
    bundle = json.loads((ROOT / "docs" / "data" / "commerceiq.json").read_text())
    required = {"monthly", "decomposition", "category", "campaign_roi", "cac", "channel",
                "funnel", "funnel_device", "cohort", "segment", "repeat", "delivery",
                "delivery_link", "returns", "dq", "initiatives", "agent", "plan",
                "rowcounts", "pipeline"}
    assert required.issubset(bundle.keys()), required - set(bundle.keys())


def test_excel_workbook_has_every_sheet():
    import openpyxl
    p = ROOT / "excel" / "CommerceIQ_Management_Report.xlsx"
    assert p.exists(), "workbook has not been built"
    wb = openpyxl.load_workbook(p)
    required = {"Executive Summary", "Monthly Performance", "Growth Decomposition",
                "Category", "Campaigns", "Traffic", "Customers", "Initiatives",
                "Data Quality", "KPI Definitions"}
    assert required.issubset(set(wb.sheetnames))


def test_powerbi_extracts_exist():
    d = ROOT / "powerbi" / "data"
    expected = ["DimDate.csv", "DimCustomer.csv", "FactOrders.csv", "FactSessionsDaily.csv"]
    for f in expected:
        assert (d / f).exists(), f"missing Power BI extract {f}"
