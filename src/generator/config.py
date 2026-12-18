"""Central configuration for the CommerceIQ synthetic generator.

Every number here is a simulation assumption, not an observed business fact.
See docs/SIMULATION_ASSUMPTIONS.md for the rationale behind each one.
"""
from __future__ import annotations

import datetime as dt
import os

SEED = int(os.getenv("CIQ_RANDOM_SEED", "20261218"))
MONTHS = int(os.getenv("CIQ_MONTHS", "12"))
END_DATE = dt.date(2026, 11, 30)
START_DATE = dt.date(2025, 12, 1)

N_CUSTOMERS = 20_000
N_PRODUCTS = 1_000
N_CAMPAIGNS = 100
N_SESSIONS = 150_000
N_EVENTS_TARGET = 500_000
TARGET_ORDERS = 10_000

SEGMENTS = {
    "SMB":                      0.34,
    "Retailer":                 0.20,
    "Independent Professional": 0.16,
    "Education":                0.11,
    "Healthcare":               0.08,
    "Hospitality":              0.07,
    "Enterprise":               0.04,
}
SEGMENT_AOV_MULT = {
    "SMB": 1.00, "Retailer": 1.25, "Independent Professional": 0.62,
    "Education": 1.10, "Healthcare": 1.35, "Hospitality": 0.95, "Enterprise": 3.10,
}
SEGMENT_CONV_MULT = {
    "SMB": 1.00, "Retailer": 1.12, "Independent Professional": 0.82,
    "Education": 0.90, "Healthcare": 1.05, "Hospitality": 0.88, "Enterprise": 1.45,
}

CATEGORIES = {
    "Office Supplies":     {"w": 0.26, "price": (120, 2_500),   "margin": (0.18, 0.32)},
    "IT Accessories":      {"w": 0.19, "price": (350, 12_000),  "margin": (0.12, 0.26)},
    "Electronics":         {"w": 0.14, "price": (2_500, 85_000),"margin": (0.07, 0.17)},
    "Industrial Supplies": {"w": 0.13, "price": (450, 30_000),  "margin": (0.20, 0.38)},
    "Cleaning Supplies":   {"w": 0.12, "price": (90, 3_200),    "margin": (0.24, 0.41)},
    "Furniture":           {"w": 0.09, "price": (1_800, 45_000),"margin": (0.22, 0.40)},
    "Packaging Materials": {"w": 0.07, "price": (60, 4_500),    "margin": (0.26, 0.44)},
}

CHANNELS = {
    "Organic Search":          {"group": "Organic",  "paid": False, "w": 0.27, "conv": 1.18},
    "Paid Search":             {"group": "Paid",     "paid": True,  "w": 0.21, "conv": 1.05},
    "Direct":                  {"group": "Owned",    "paid": False, "w": 0.16, "conv": 1.42},
    "Email":                   {"group": "Owned",    "paid": False, "w": 0.12, "conv": 1.55},
    "Social Media":            {"group": "Paid",     "paid": True,  "w": 0.11, "conv": 0.54},
    "Marketplace Promotions":  {"group": "Paid",     "paid": True,  "w": 0.08, "conv": 0.78},
    "Referral":                {"group": "Referral", "paid": False, "w": 0.05, "conv": 1.26},
}

DEVICES = {"Desktop": 0.52, "Mobile": 0.40, "Tablet": 0.08}

GEOGRAPHIES = [
    ("Bengaluru","Karnataka","South",1), ("Mumbai","Maharashtra","West",1),
    ("Delhi","Delhi","North",1), ("Hyderabad","Telangana","South",1),
    ("Chennai","Tamil Nadu","South",1), ("Pune","Maharashtra","West",1),
    ("Kolkata","West Bengal","East",1), ("Ahmedabad","Gujarat","West",2),
    ("Jaipur","Rajasthan","North",2), ("Lucknow","Uttar Pradesh","North",2),
    ("Bhubaneswar","Odisha","East",2), ("Guwahati","Assam","East",3),
    ("Coimbatore","Tamil Nadu","South",2), ("Indore","Madhya Pradesh","West",2),
    ("Patna","Bihar","East",3), ("Chandigarh","Chandigarh","North",2),
    ("Kochi","Kerala","South",2), ("Nagpur","Maharashtra","West",3),
    ("Ranchi","Jharkhand","East",3), ("Dehradun","Uttarakhand","North",3),
]

CAMPAIGN_OBJECTIVES = [
    "Business Customer Acquisition", "Bulk Purchase Discount", "First Order Incentive",
    "Repeat Purchase", "Seasonal Promotion", "Free Delivery", "Category Push",
    "Enterprise Onboarding",
]

INITIATIVES = [
    ("INIT-01","SMB Acquisition Push","Grow new SMB customer accounts","Head of Growth","new_customers"),
    ("INIT-02","Bulk Order Programme","Raise bulk order share of GMV","Category Lead","bulk_gmv"),
    ("INIT-03","Mobile Checkout Fix","Lift mobile checkout conversion","Product Manager","mobile_cvr"),
    ("INIT-04","East Region Delivery","Improve East on-time delivery","Operations Lead","on_time_rate"),
    ("INIT-05","Enterprise Onboarding","Onboard enterprise accounts","Enterprise Sales Lead","enterprise_gmv"),
    ("INIT-06","Repeat Purchase Programme","Raise 90-day repeat rate","CRM Manager","repeat_rate"),
    ("INIT-07","Margin Recovery","Improve contribution margin","Finance Business Partner","contribution_margin"),
    ("INIT-08","Category Expansion: Industrial","Grow industrial supplies GMV","Category Lead","industrial_gmv"),
]

# ---- planted, discoverable business scenarios -------------------------------
SCENARIO = {
    # campaigns that buy a lot of traffic that does not convert
    "low_conv_campaign_share": 0.12,
    "low_conv_penalty": 0.28,          # multiplier on conversion
    # campaigns that drive revenue but little profit, via deep discounting
    "deep_discount_campaign_share": 0.10,
    "deep_discount_rate": (0.22, 0.34),
    # mobile checkout abandonment, worse than desktop
    "mobile_checkout_completion": 0.41,
    "desktop_checkout_completion": 0.77,
    "tablet_checkout_completion": 0.63,
    # customer acquisition cost rising across the year
    "cac_inflation_annual": 0.46,
    # East region delivery degradation from month 7 onward
    "east_delay_from_month": 7,
    "east_ontime_before": 0.86,
    "east_ontime_after": 0.61,
    "other_ontime": 0.93,
    # bulk buyers spend more per order
    "bulk_aov_multiplier": 2.35,
    # festive season lift, concentrated in Electronics and IT Accessories
    "festive_lift": 1.55,
    "festive_categories": ("Electronics", "IT Accessories"),
    # returning visitors convert better than new ones
    "returning_conv_multiplier": 1.9,
    "returning_share": 0.38,
    # baseline session conversion before all multipliers
    "base_session_cvr": 0.052,
}

# ---- annual operating plan -------------------------------------------------
# Documented planning assumption, not an observed figure.  The plan was set
# before the year started, so actuals are measured against it rather than
# against a number derived from the actuals themselves.
PLAN = {
    "net_revenue_inr": 1_680_000_000,
    "orders": 11_000,
    "active_customers": 7_200,
    "gross_margin_pct": 9.0,
    "marketing_spend_inr": 78_000_000,
    "session_conversion_pct": 7.2,
    "on_time_delivery_pct": 92.0,
}
