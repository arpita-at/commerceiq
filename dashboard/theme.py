"""CommerceIQ console theme.  One type scale, one palette, no gradients."""
import plotly.graph_objects as go
import plotly.io as pio

INK      = "#0B0F14"
SURFACE  = "#131A22"
SURFACE2 = "#1A232E"
LINE     = "#26303C"
TEXT     = "#E8EDF3"
MUTED    = "#8A98A8"
ACCENT   = "#3B82F6"
GOOD     = "#2FAE6B"
WARN     = "#D99A26"
BAD      = "#D9534F"
SERIES = ["#3B82F6", "#2FAE6B", "#D99A26", "#8B5CF6", "#06B6D4", "#D9534F", "#94A3B8"]

pio.templates["ciq"] = go.layout.Template(
    layout=go.Layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, -apple-system, Segoe UI, sans-serif", size=12, color=TEXT),
        colorway=SERIES,
        margin=dict(l=8, r=8, t=36, b=8),
        xaxis=dict(gridcolor=LINE, zerolinecolor=LINE, linecolor=LINE,
                   tickfont=dict(color=MUTED, size=11)),
        yaxis=dict(gridcolor=LINE, zerolinecolor=LINE, linecolor=LINE,
                   tickfont=dict(color=MUTED, size=11)),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=MUTED, size=11),
                    orientation="h", y=-0.18, x=0),
        hoverlabel=dict(bgcolor=SURFACE2, bordercolor=LINE,
                        font=dict(color=TEXT, size=12)),
        title=dict(font=dict(size=13, color=TEXT), x=0, xanchor="left"),
    )
)
pio.templates.default = "ciq"

CSS = f"""
<style>
  .stApp {{ background:{INK}; }}
  section[data-testid="stSidebar"] {{ background:{SURFACE}; border-right:1px solid {LINE}; }}
  section[data-testid="stSidebar"] * {{ color:{TEXT}; }}
  .block-container {{ padding-top:1.1rem; padding-bottom:3rem; max-width:1500px; }}
  h1,h2,h3,h4 {{ color:{TEXT}; font-family:Inter,-apple-system,Segoe UI,sans-serif;
                 letter-spacing:-0.01em; }}
  h1 {{ font-size:1.45rem; font-weight:650; margin:0 0 .15rem 0; }}
  h2 {{ font-size:1.02rem; font-weight:600; margin:1.5rem 0 .55rem 0;
        padding-bottom:.4rem; border-bottom:1px solid {LINE}; }}
  h3 {{ font-size:.86rem; font-weight:600; color:{MUTED}; text-transform:uppercase;
        letter-spacing:.06em; margin:1.1rem 0 .5rem 0; }}
  p, .stMarkdown, label {{ color:{TEXT}; }}
  .ciq-sub {{ color:{MUTED}; font-size:.82rem; margin:0 0 1.1rem 0; }}
  .kpi-row {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(178px,1fr)); gap:10px; }}
  .kpi {{ background:{SURFACE}; border:1px solid {LINE}; border-radius:8px;
          padding:13px 15px 12px 15px; }}
  .kpi .lab {{ color:{MUTED}; font-size:.68rem; text-transform:uppercase;
               letter-spacing:.07em; font-weight:600; }}
  .kpi .val {{ color:{TEXT}; font-size:1.42rem; font-weight:620; margin-top:5px;
               font-variant-numeric:tabular-nums; letter-spacing:-0.02em; }}
  .kpi .dl  {{ font-size:.73rem; margin-top:4px; font-variant-numeric:tabular-nums; }}
  .up {{ color:{GOOD}; }} .down {{ color:{BAD}; }} .flat {{ color:{MUTED}; }}
  .panel {{ background:{SURFACE}; border:1px solid {LINE}; border-radius:8px;
            padding:14px 16px; margin-bottom:10px; }}
  .pill {{ display:inline-block; padding:2px 9px; border-radius:11px; font-size:.7rem;
           font-weight:650; letter-spacing:.03em; }}
  .pill-r {{ background:rgba(217,83,79,.15);  color:{BAD};  border:1px solid rgba(217,83,79,.35); }}
  .pill-a {{ background:rgba(217,154,38,.15); color:{WARN}; border:1px solid rgba(217,154,38,.35); }}
  .pill-g {{ background:rgba(47,174,107,.15); color:{GOOD}; border:1px solid rgba(47,174,107,.35); }}
  .note {{ color:{MUTED}; font-size:.76rem; line-height:1.5; }}
  .stDataFrame {{ border:1px solid {LINE}; border-radius:8px; }}
  div[data-testid="stMetricValue"] {{ color:{TEXT}; }}
  .stTabs [data-baseweb="tab-list"] {{ gap:2px; border-bottom:1px solid {LINE}; }}
  .stTabs [data-baseweb="tab"] {{ color:{MUTED}; font-size:.82rem; }}
  .stTabs [aria-selected="true"] {{ color:{TEXT}; }}
  .disclaimer {{ background:{SURFACE2}; border:1px solid {LINE}; border-left:3px solid {WARN};
                 border-radius:6px; padding:9px 13px; color:{MUTED}; font-size:.75rem;
                 margin-bottom:14px; }}
</style>
"""


def fmt_inr(v, dp=0):
    """Indian crore / lakh formatting, which is what the audience reads in."""
    try: v = float(v)
    except (TypeError, ValueError): return "n/a"
    sign = "-" if v < 0 else ""
    a = abs(v)
    if a >= 1e7:  return f"{sign}₹{a/1e7:,.2f} Cr"
    if a >= 1e5:  return f"{sign}₹{a/1e5:,.2f} L"
    if a >= 1e3:  return f"{sign}₹{a/1e3:,.1f} K"
    return f"{sign}₹{a:,.{dp}f}"


def kpi_card(label, value, delta=None, delta_suffix="% MoM", good_is_up=True):
    if delta is None:
        d = '<div class="dl flat">&nbsp;</div>'
    else:
        up = delta >= 0
        cls = "up" if up == good_is_up else "down"
        if abs(delta) < 0.05: cls = "flat"
        arrow = "▲" if up else "▼"
        d = f'<div class="dl {cls}">{arrow} {abs(delta):,.1f}{delta_suffix}</div>'
    return f'<div class="kpi"><div class="lab">{label}</div><div class="val">{value}</div>{d}</div>'


def kpi_row(cards): return f'<div class="kpi-row">{"".join(cards)}</div>'


def rag(status):
    m = {"Red":"pill-r","Amber":"pill-a","Green":"pill-g"}
    return f'<span class="pill {m.get(status,"pill-a")}">{status}</span>'
