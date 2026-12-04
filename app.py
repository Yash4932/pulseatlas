"""Pulse Atlas: an interactive atlas of India's digital payments built on PhonePe Pulse data."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="Pulse Atlas", page_icon="🟣", layout="wide", initial_sidebar_state="expanded")

# ───────────────────────── design tokens ─────────────────────────
BG, SURF, SURF2 = "#120A2A", "#1B1140", "#25185A"
TEXT, MUTED = "#F3EEFF", "#A79BC9"
VIOLET, MARIGOLD, TEAL, CORAL, PINK, SKY = "#9B6CFF", "#FFB020", "#2DD4BF", "#FF6B6B", "#E85DA0", "#60A5FA"
COLORWAY = [VIOLET, MARIGOLD, TEAL, CORAL, PINK, SKY]

PALETTES = {
    "Dusk to marigold": [[0, "#241659"], [0.35, "#5B34C9"], [0.7, "#C46BFF"], [1, "#FFB020"]],
    "Lagoon": [[0, "#0E2A47"], [0.5, "#1B8A9C"], [1, "#B8F5E4"]],
    "Ember": [[0, "#2A0F2E"], [0.5, "#C2307A"], [1, "#FFD166"]],
    "Plasma": "Plasma",
    "Viridis": "Viridis",
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Figtree:wght@400;500;600&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Figtree', 'Segoe UI', system-ui, sans-serif; }}
h1, h2, h3, .display {{ font-family: 'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif !important; letter-spacing: -0.02em; }}
header[data-testid="stHeader"], footer, #MainMenu {{ visibility: hidden; height: 0; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1500px; }}
.stApp {{ background: radial-gradient(1200px 600px at 85% -10%, #2a1a6e55 0%, transparent 60%), {BG}; }}
section[data-testid="stSidebar"] {{ background: {SURF}; border-right: 1px solid rgba(255,255,255,.06); }}
section[data-testid="stSidebar"] .block-container {{ padding-top: 1rem; }}
.side-h {{ color: {MUTED}; font-size: .8rem; font-weight: 600; margin: 1.1rem 0 .2rem; }}
.brand {{ display:flex; align-items:center; gap:.6rem; margin-bottom:.2rem; }}
.brand-mark {{ width:34px; height:34px; border-radius:10px; background: conic-gradient(from 200deg, {VIOLET}, {PINK}, {MARIGOLD}, {VIOLET}); }}
.brand-name {{ font-family:'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif; font-weight:700; font-size:1.35rem; }}
.hero-h {{ font-family:'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif; font-weight:700; font-size:clamp(1.7rem, 3.2vw, 2.9rem); line-height:1.08; margin:.2rem 0 .4rem; max-width: 34ch; }}
.hero-sub {{ color:{MUTED}; font-size:1rem; margin-bottom:1.1rem; }}
.kpis {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap:.8rem; margin: .4rem 0 1.2rem; }}
.kpi {{ background:{SURF}; border:1px solid rgba(255,255,255,.07); border-radius:16px; padding:.95rem 1.1rem .8rem; position:relative; overflow:hidden; }}
.kpi-l {{ color:{MUTED}; font-size:.82rem; font-weight:500; }}
.kpi-v {{ font-family:'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif; font-size:1.75rem; font-weight:700; margin:.1rem 0 .25rem; }}
.kpi-d {{ font-size:.82rem; font-weight:600; }}
.up {{ color:{TEAL}; }} .down {{ color:{CORAL}; }} .flat {{ color:{MUTED}; }}
.kpi svg {{ position:absolute; right:.8rem; bottom:.7rem; opacity:.9; }}
.card {{ background:{SURF}; border:1px solid rgba(255,255,255,.07); border-radius:16px; padding:1rem 1.2rem; }}
.read h4 {{ font-family:'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif; margin:.1rem 0 .6rem; font-size:1.1rem; }}
.read p {{ margin:.0rem 0 .85rem; line-height:1.45; font-size:.93rem; color:{TEXT}; }}
.read b {{ color:{MARIGOLD}; font-weight:600; }}
.sec {{ font-family:'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif; font-size:1.25rem; font-weight:700; margin:1.1rem 0 .1rem; }}
.sec-s {{ color:{MUTED}; font-size:.9rem; margin-bottom:.4rem; }}
div[data-baseweb="tab-list"] {{ gap:.4rem; border-bottom:1px solid rgba(255,255,255,.08); }}
button[data-baseweb="tab"] {{ font-weight:600; font-size:1rem; padding:.6rem 1rem; }}
.stDownloadButton button {{ border-radius:10px; }}
@media (prefers-reduced-motion: no-preference) {{ .kpi {{ transition: border-color .2s; }} .kpi:hover {{ border-color: {VIOLET}; }} }}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ───────────────────────── data ─────────────────────────
FLOW = ["txn_count", "txn_amount"]
MCOLS = ["txn_count", "txn_amount", "users", "merchants", "ticket", "tpu", "spu"]

# label -> (column, kind, format)
METRICS = {
    "Transactions": ("txn_count", "flow", "count"),
    "Payment value": ("txn_amount", "flow", "inr"),
    "Registered users": ("users", "stock", "count"),
    "Registered merchants": ("merchants", "stock", "count"),
    "Average ticket size": ("ticket", "ratio", "inr_small"),
    "Transactions per user": ("tpu", "ratio", "dec"),
    "Spend per user": ("spu", "ratio", "inr_small"),
}


@st.cache_data(show_spinner=False)
def load_data():
    s = pd.read_csv(ROOT / "data/state_quarterly.csv")
    d = pd.read_csv(ROOT / "data/district_quarterly.csv")
    c = pd.read_csv(ROOT / "data/category_quarterly.csv")
    gj = json.loads((ROOT / "assets/india_states.geojson").read_text())
    cen = json.loads((ROOT / "assets/centroids.json").read_text())
    d["district"] = d["district"].str.replace(r" district$", "", regex=True)
    mx = pd.read_csv(ROOT / "data/drive_mix.csv") if (ROOT / "data/drive_mix.csv").exists() else pd.DataFrame()
    br = pd.read_csv(ROOT / "data/drive_brands.csv") if (ROOT / "data/drive_brands.csv").exists() else pd.DataFrame()
    return s, d, c, gj, cen, mx, br


ST, DI, CAT, GJ, CEN, MIX, BR = load_data()


def disp(name: str) -> str:
    return name.title() if name != "India" else "All India"


# ───────────────────────── formatting ─────────────────────────
def fmt_count(x):
    if pd.isna(x):
        return "—"
    if x >= 1e7:
        return f"{x / 1e7:,.2f} Cr"
    if x >= 1e5:
        return f"{x / 1e5:,.2f} L"
    if x >= 1e3:
        return f"{x / 1e3:,.1f} K"
    return f"{x:,.0f}"


def fmt_inr(x):
    if pd.isna(x):
        return "—"
    if x >= 1e12:
        return f"₹{x / 1e12:,.2f} L Cr"
    if x >= 1e7:
        return f"₹{x / 1e7:,.1f} Cr"
    if x >= 1e5:
        return f"₹{x / 1e5:,.1f} L"
    return f"₹{x:,.0f}"


def fmt_val(x, kind):
    if pd.isna(x):
        return "—"
    return {"count": fmt_count, "inr": fmt_inr, "inr_small": lambda v: f"₹{v:,.0f}", "dec": lambda v: f"{v:,.1f}"}[kind](x)


def fmt_pct(g):
    return "—" if pd.isna(g) or np.isinf(g) else f"{g * 100:+.1f}%"


def unit_for(maxval, kind):
    """Pick an Indian-style display unit for chart axes."""
    m = 0 if pd.isna(maxval) else maxval
    if kind == "count":
        return (1e7, "Cr") if m >= 1e7 else (1e5, "L") if m >= 1e5 else (1, "")
    if kind == "inr":
        return (1e12, "₹ lakh Cr") if m >= 1e12 else (1e7, "₹ Cr") if m >= 1e7 else (1e5, "₹ L") if m >= 1e5 else (1, "₹")
    if kind == "inr_small":
        return 1, "₹"
    return 1, ""


# ───────────────────────── panels ─────────────────────────
def _derive(d):
    d["ticket"] = d["txn_amount"] / d["txn_count"].replace(0, np.nan)
    d["tpu"] = d["txn_count"] / d["users"].replace(0, np.nan)
    d["spu"] = d["txn_amount"] / d["users"].replace(0, np.nan)
    return d


def _panel(df, keys, ttm, lag):
    d = df.copy()
    d["p"] = d["year"] * 4 + d["quarter"]
    d = d.sort_values(keys + ["p"]).reset_index(drop=True)
    if ttm:
        for c in FLOW:
            d[c] = d.groupby(keys)[c].transform(lambda s: s.rolling(4).sum()) if keys else d[c].rolling(4).sum()
    d = _derive(d)
    for c in MCOLS:
        d[f"g_{c}"] = d.groupby(keys)[c].pct_change(lag, fill_method=None) if keys else d[c].pct_change(lag, fill_method=None)
    d["label"] = "Q" + d["quarter"].astype(str) + " " + d["year"].astype(str)
    return d


@st.cache_data(show_spinner=False)
def entity_series(entity: str, ttm: bool, lag: int):
    if entity == "All India":
        base = ST.groupby(["year", "quarter"], as_index=False)[["txn_count", "txn_amount", "users", "merchants"]].sum(min_count=1)
    else:
        base = ST[ST.state == entity][["year", "quarter", "txn_count", "txn_amount", "users", "merchants"]]
    return _panel(base, [], ttm, lag)


@st.cache_data(show_spinner=False)
def state_panel(ttm: bool, lag: int):
    return _panel(ST, ["state"], ttm, lag)


@st.cache_data(show_spinner=False)
def district_panel(state: str, ttm: bool, lag: int):
    d = DI[DI.state == state].dropna(subset=["txn_count"])
    return _panel(d, ["state", "district"], ttm, lag)


@st.cache_data(show_spinner=False)
def category_series(entity: str):
    ent = "India" if entity == "All India" else entity
    d = CAT[CAT.state == ent].copy()
    d["p"] = d.year * 4 + d.quarter
    d["label"] = "Q" + d.quarter.astype(str) + " " + d.year.astype(str)
    return d.sort_values("p")


def pick(panel, year, quarter):
    return panel[(panel.year == year) & (panel.quarter == quarter)]


# ───────────────────────── plotly styling ─────────────────────────
def style(fig, height=380, legend=False):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Figtree, sans-serif", color=TEXT, size=13),
        margin=dict(l=8, r=8, t=40 if legend else 20, b=8),
        colorway=COLORWAY,
        showlegend=legend,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=SURF2, font_color=TEXT, bordercolor=VIOLET),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,.05)", zeroline=False, linecolor="rgba(255,255,255,.1)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.07)", zeroline=False)
    return fig


def show(fig, key):
    is_map = any(getattr(t, "type", "") in ("choroplethmap", "scattermap") for t in fig.data)
    # on maps the wheel scrolls the page; zoom with the buttons that appear on hover
    cfg = {"displayModeBar": "hover", "scrollZoom": False, "displaylogo": False, "modeBarButtonsToRemove": ["toImage"]} if is_map else {"displayModeBar": False}
    st.plotly_chart(fig, width="stretch", key=key, config=cfg)


def section(title, sub=""):
    st.markdown(f"<div class='sec'>{title}</div><div class='sec-s'>{sub}</div>", unsafe_allow_html=True)


# ───────────────────────── sidebar (12 dropdowns) ─────────────────────────
periods = sorted(set(zip(ST.year, ST.quarter)))
years = sorted({y for y, _ in periods})
states = sorted(ST.state.unique())

with st.sidebar:
    st.markdown("<div class='brand'><div class='brand-mark'></div><div class='brand-name'>Pulse Atlas</div></div>", unsafe_allow_html=True)
    st.caption("India's digital payments, quarter by quarter. Source: PhonePe Pulse.")

    st.markdown("<div class='side-h'>What to measure</div>", unsafe_allow_html=True)
    metric_label = st.selectbox("Metric", list(METRICS), help="Drives the map, rankings and trend charts.")
    category = st.selectbox("Payment category", ["All", "P2P", "Retail", "Utility"], help="Filters the category charts in the Trends tab.")

    st.markdown("<div class='side-h'>When</div>", unsafe_allow_html=True)
    year = st.selectbox("Year", years[::-1], index=0)
    qopts = sorted(q for y, q in periods if y == year)
    quarter = st.selectbox("Quarter", qopts, index=len(qopts) - 1, format_func=lambda q: f"Q{q}")
    basis = st.selectbox("Time basis", ["Quarterly", "Trailing 4 quarters"], help="Trailing 4 quarters adds up the last four quarters of payments, which smooths out seasonality. Users and merchants are always point-in-time counts.")
    gbasis = st.selectbox("Growth measured as", ["Year over year", "Quarter over quarter"])

    st.markdown("<div class='side-h'>Where</div>", unsafe_allow_html=True)
    focus = st.selectbox("Focus on", ["All India"] + states, format_func=disp)
    cmp_opts = ["None"] + (["All India"] if focus != "All India" else []) + [s for s in states if s != focus]
    compare = st.selectbox("Compare with", cmp_opts, format_func=lambda s: s if s == "None" else disp(s))

    st.markdown("<div class='side-h'>How to draw it</div>", unsafe_allow_html=True)
    map_style = st.selectbox("Map style", ["Filled regions", "Bubbles", "Regions and bubbles"])
    palette = st.selectbox("Colour palette", list(PALETTES))
    topn = st.selectbox("Rows in rankings", [5, 10, 15, 20], index=1)
    order = st.selectbox("Ranking order", ["Highest first", "Lowest first"])

col, kind_, vfmt = METRICS[metric_label]
ttm = basis == "Trailing 4 quarters"
lag = 4 if gbasis == "Year over year" else 1
gname = "YoY" if lag == 4 else "QoQ"
plabel = f"Q{quarter} {year}"
span = f"the 12 months to {plabel}" if ttm and kind_ == "flow" else plabel
cscale = PALETTES[palette]

# ───────────────────────── derived views ─────────────────────────
ser = entity_series(focus, ttm, lag)
nat = entity_series("All India", ttm, lag)
spanel = state_panel(ttm, lag)
snap = pick(spanel, year, quarter).copy()
snap["value"] = snap[col]
snap["growth"] = snap[f"g_{col}"]
snap["name"] = snap["state"].map(disp)
now = pick(ser, year, quarter)
now = now.iloc[0] if len(now) else None

# ───────────────────────── hero ─────────────────────────
who = disp(focus)
if now is not None and not pd.isna(now.txn_amount):
    headline = f"{who} moved {fmt_inr(now.txn_amount)} across {fmt_count(now.txn_count)} payments in {span}."
else:
    headline = f"{who}: not enough history for {span} on this time basis. Pick a later quarter."
st.markdown(f"<div class='hero-h'>{headline}</div>", unsafe_allow_html=True)
st.markdown(
    f"<div class='hero-sub'>Showing {metric_label.lower()} with growth as {gbasis.lower()}. Change anything in the sidebar and every chart follows.</div>",
    unsafe_allow_html=True,
)


# ───────────────────────── KPI cards ─────────────────────────
def spark(values, up):
    v = [x for x in values if not pd.isna(x)]
    if len(v) < 3:
        return ""
    lo, hi = min(v), max(v)
    rng = (hi - lo) or 1
    w, h = 96, 34
    pts = " ".join(f"{i * w / (len(v) - 1):.1f},{h - 3 - (x - lo) / rng * (h - 6):.1f}" for i, x in enumerate(v))
    c = TEAL if up else CORAL
    return f"<svg width='{w}' height='{h}' viewBox='0 0 {w} {h}'><polyline fill='none' stroke='{c}' stroke-width='2' stroke-linecap='round' stroke-linejoin='round' points='{pts}'/></svg>"


def kpi_html():
    cards = []
    items = [
        ("Transactions", "txn_count", "count"),
        ("Payment value", "txn_amount", "inr"),
        ("Registered users", "users", "count"),
        ("Registered merchants", "merchants", "count"),
        ("Average ticket size", "ticket", "inr_small"),
        ("Transactions per user", "tpu", "dec"),
    ]
    hist = ser[ser.p <= year * 4 + quarter].tail(16)
    for label, c, f in items:
        val = now[c] if now is not None else np.nan
        g = now[f"g_{c}"] if now is not None else np.nan
        cls = "flat" if pd.isna(g) else "up" if g >= 0 else "down"
        arrow = "" if pd.isna(g) else "▲ " if g >= 0 else "▼ "
        cards.append(
            f"<div class='kpi'><div class='kpi-l'>{label}</div><div class='kpi-v'>{fmt_val(val, f)}</div>"
            f"<div class='kpi-d {cls}'>{arrow}{fmt_pct(g)} {gname}</div>{spark(hist[c].tolist(), pd.isna(g) or g >= 0)}</div>"
        )
    return "<div class='kpis'>" + "".join(cards) + "</div>"


st.markdown(kpi_html(), unsafe_allow_html=True)

tab_atlas, tab_trends, tab_state, tab_dev, tab_data = st.tabs(["Atlas", "Trends", "State deep-dive", "Devices and payments", "Explorer"])


# ───────────────────────── Atlas ─────────────────────────
DARK_STYLE = {"version": 8, "sources": {}, "layers": [{"id": "bg", "type": "background", "paint": {"background-color": "#120A2A", "background-opacity": 0}}]}


def map_view():
    """Center and zoom: all of India, or the focus state."""
    if focus != "All India" and focus in CEN:
        return {"lat": CEN[focus][1], "lon": CEN[focus][0]}, 5.0
    return {"lat": 22.4, "lon": 80.8}, 3.95


def build_map(df, height=640):
    div, unit = unit_for(df["value"].max(), vfmt)
    z = df["value"] / div
    custom = np.stack([df["name"], df["value"].map(lambda v: fmt_val(v, vfmt)), df["growth"].map(fmt_pct)], axis=-1)
    hover = f"<b>%{{customdata[0]}}</b><br>{metric_label}: %{{customdata[1]}}<br>{gname} growth: %{{customdata[2]}}<extra></extra>"
    fig = go.Figure()
    # faint base so every state outline is visible, even for states without data
    fig.add_trace(go.Choroplethmap(geojson=GJ, locations=df["state"], z=[0] * len(df), colorscale=[[0, "#1A1040"], [1, "#1A1040"]],
                                   showscale=False, marker_line_color="rgba(255,255,255,.22)", marker_line_width=0.8, hoverinfo="skip"))
    if map_style in ("Filled regions", "Regions and bubbles"):
        fig.add_trace(go.Choroplethmap(
            geojson=GJ, locations=df["state"], z=z, colorscale=cscale, customdata=custom, hovertemplate=hover,
            marker_line_color="rgba(255,255,255,.4)", marker_line_width=0.8, marker_opacity=0.95,
            colorbar=dict(title=dict(text=unit, font=dict(size=12)), thickness=10, len=0.55, x=0.99, tickfont=dict(size=11), outlinewidth=0),
        ))
    if map_style in ("Bubbles", "Regions and bubbles"):
        lon = [CEN[s][0] for s in df["state"]]
        lat = [CEN[s][1] for s in df["state"]]
        size = np.sqrt(df["value"].clip(lower=0).fillna(0) / max(df["value"].max(), 1e-9)) * 46 + 5
        fig.add_trace(go.Scattermap(
            lon=lon, lat=lat, customdata=custom, hovertemplate=hover, showlegend=False,
            marker=dict(size=size, color=MARIGOLD if map_style == "Regions and bubbles" else z, colorscale=cscale, opacity=0.85,
                        showscale=map_style == "Bubbles", colorbar=dict(title=dict(text=unit, font=dict(size=12)), thickness=10, len=0.55, outlinewidth=0)),
        ))
    if focus != "All India":
        fig.add_trace(go.Choroplethmap(geojson=GJ, locations=[focus], z=[1], colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                                       showscale=False, marker_line_color=MARIGOLD, marker_line_width=3, hoverinfo="skip"))
    center, zoom = map_view()
    fig.update_layout(map=dict(style=DARK_STYLE, center=center, zoom=zoom), height=height, margin=dict(l=0, r=0, t=0, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT), hoverlabel=dict(bgcolor=SURF2, font_color=TEXT))
    return fig


def readout(df):
    d = df.dropna(subset=["value"]).sort_values("value", ascending=False)
    if d.empty:
        return "<p>No data for this period.</p>"
    out = []
    lead, tail = d.iloc[0], d.iloc[-1]
    if kind_ in ("flow", "stock"):
        tot = d["value"].sum()
        out.append(f"<p><b>{lead['name']}</b> leads on {metric_label.lower()} with {fmt_val(lead['value'], vfmt)}, {lead['value'] / tot * 100:.1f}% of the national total.</p>")
        top5 = d.head(5)["value"].sum() / tot * 100
        out.append(f"<p>The top five states account for <b>{top5:.0f}%</b> of it. The bottom ten share {d.tail(10)['value'].sum() / tot * 100:.1f}%.</p>")
    else:
        out.append(f"<p><b>{lead['name']}</b> is highest at {fmt_val(lead['value'], vfmt)}. <b>{tail['name']}</b> is lowest at {fmt_val(tail['value'], vfmt)}.</p>")
    g = d[d["value"] >= d["value"].median()].dropna(subset=["growth"])
    g = g[np.isfinite(g["growth"])]
    if len(g):
        r = g.sort_values("growth", ascending=False).iloc[0]
        out.append(f"<p>Fastest riser among larger states: <b>{r['name']}</b> at {fmt_pct(r['growth'])} {gname}.</p>")
        f = g.sort_values("growth").iloc[0]
        out.append(f"<p>Slowest: <b>{f['name']}</b> at {fmt_pct(f['growth'])} {gname}.</p>")
    ng = now[f"g_{col}"] if now is not None else np.nan
    if not pd.isna(ng):
        out.append(f"<p>{disp(focus)} overall is at <b>{fmt_pct(ng)}</b> {gname}.</p>")
    return "".join(out)


with tab_atlas:
    left, right = st.columns([2.3, 1], gap="large")
    with left:
        section(f"{metric_label} by state, {span}", "Hover for values and growth. The marigold outline marks your focus state.")
        show(build_map(snap), "map_main")
    with right:
        section("What stands out")
        st.markdown(f"<div class='card read'>{readout(snap)}</div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2, gap="large")
    with c1:
        section(f"{'Top' if order == 'Highest first' else 'Bottom'} {topn} states", f"Ranked by {metric_label.lower()}, {span}.")
        r = snap.dropna(subset=["value"]).sort_values("value", ascending=(order == "Lowest first")).head(topn).iloc[::-1]
        div, unit = unit_for(r["value"].max(), vfmt)
        fig = go.Figure(go.Bar(
            x=r["value"] / div, y=r["name"], orientation="h",
            marker=dict(color=r["value"], colorscale=cscale, line=dict(width=0)),
            text=[f"{fmt_val(v, vfmt)}  ({fmt_pct(g)})" for v, g in zip(r["value"], r["growth"])],
            textposition="outside", cliponaxis=False, hovertemplate="%{y}<br>%{text}<extra></extra>",
        ))
        style(fig, max(320, 34 * len(r) + 60))
        fig.update_xaxes(title=unit, range=[0, (r["value"] / div).max() * 1.6])
        fig.update_layout(margin=dict(r=30))
        show(fig, "rank_bar")
    with c2:
        section("Who uses it most?", "Each bubble is a state. Further up means more payments per registered user.")
        e = snap.dropna(subset=["users", "tpu", "txn_amount"]).copy()
        e = e[e.users > 0]
        fig = px.scatter(e, x="users", y="tpu", size="txn_amount", color="g_txn_amount", color_continuous_scale=cscale,
                         hover_name="name", log_x=True, size_max=44,
                         labels={"users": "Registered users (log)", "tpu": "Transactions per user", "g_txn_amount": f"Value {gname}"})
        top_names = e.nlargest(8, "txn_amount")
        for _, rr in top_names.iterrows():
            fig.add_annotation(x=np.log10(rr.users), y=rr.tpu, text=rr["name"], showarrow=False, yshift=-22, font=dict(size=10, color=MUTED))
        style(fig, 420)
        fig.update_layout(coloraxis_colorbar=dict(thickness=8, len=0.5, title="", tickformat=".0%"))
        show(fig, "engage")

# ───────────────────────── Trends ─────────────────────────
with tab_trends:
    cmp_ser = entity_series(compare, ttm, lag) if compare != "None" else None
    f_ser = ser[ser[col].notna()]
    div, unit = unit_for(max(f_ser[col].max() if len(f_ser) else 0, cmp_ser[col].max() if cmp_ser is not None else 0), vfmt)

    # compound growth chips
    def cagr(s, c, years_back):
        s = s[s.p <= year * 4 + quarter]
        if len(s) <= years_back * 4:
            return np.nan
        a, b = s[c].iloc[-1 - years_back * 4], s[c].iloc[-1]
        return (b / a) ** (1 / years_back) - 1 if a and a > 0 and b and b > 0 else np.nan

    k1, k2, k3 = st.columns(3)
    for k, yb in zip((k1, k2, k3), (1, 3, 5)):
        k.markdown(
            f"<div class='kpi'><div class='kpi-l'>{yb}-year compound growth, {metric_label.lower()}</div>"
            f"<div class='kpi-v'>{fmt_pct(cagr(ser, col, yb))}</div><div class='kpi-d flat'>per year to {plabel}</div></div>",
            unsafe_allow_html=True,
        )

    section(f"{metric_label} over time", f"{disp(focus)}{' vs ' + disp(compare) if cmp_ser is not None else ''}. {basis}.")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=f_ser["label"], y=f_ser[col] / div, name=disp(focus), mode="lines", line=dict(color=VIOLET, width=3),
                             fill="tozeroy", fillcolor="rgba(155,108,255,.15)", hovertemplate="%{x}<br>%{y:,.2f} " + unit + "<extra>" + disp(focus) + "</extra>"))
    if cmp_ser is not None:
        cs = cmp_ser[cmp_ser[col].notna()]
        fig.add_trace(go.Scatter(x=cs["label"], y=cs[col] / div, name=disp(compare), mode="lines", line=dict(color=MARIGOLD, width=3),
                                 hovertemplate="%{x}<br>%{y:,.2f} " + unit + "<extra>" + disp(compare) + "</extra>"))
    style(fig, 400, legend=cmp_ser is not None)
    fig.update_yaxes(title=unit)
    fig.update_xaxes(nticks=12)
    show(fig, "trend_line")

    t1, t2 = st.columns(2, gap="large")
    with t1:
        section(f"{gname} growth", "Teal is growth, coral is contraction. Early quarters start from a tiny base, so they swing wildly.")
        g = ser.dropna(subset=[f"g_{col}"])
        g = g[g.year >= 2019] if lag == 4 else g[g.p >= 2019 * 4 + 1]
        fig = go.Figure(go.Bar(x=g["label"], y=g[f"g_{col}"], marker_color=np.where(g[f"g_{col}"] >= 0, TEAL, CORAL),
                               hovertemplate="%{x}<br>%{y:.1%}<extra></extra>"))
        if cmp_ser is not None:
            cg = cmp_ser.dropna(subset=[f"g_{col}"])
            cg = cg[cg.p.isin(g.p)]
            fig.add_trace(go.Scatter(x=cg["label"], y=cg[f"g_{col}"], mode="lines", line=dict(color=MARIGOLD, width=2.5), name=disp(compare),
                                     hovertemplate="%{x}<br>%{y:.1%}<extra>" + disp(compare) + "</extra>"))
        style(fig, 360)
        fig.update_yaxes(tickformat=".0%")
        fig.update_xaxes(nticks=10)
        show(fig, "growth_bar")
    with t2:
        section(f"{gname} growth heatmap", "Each cell is one quarter. Watch the colours cool as the network matures.")
        h = ser.dropna(subset=[f"g_{col}"])
        h = h[h.year >= 2020]
        if len(h):
            pv = h.pivot(index="quarter", columns="year", values=f"g_{col}").sort_index()
            lim = float(np.nanpercentile(np.abs(pv.values), 85)) or 0.5
            fig = go.Figure(go.Heatmap(
                z=pv.values, x=[str(c) for c in pv.columns], y=[f"Q{q}" for q in pv.index], zmid=0, zmin=-lim, zmax=lim,
                colorscale=[[0, CORAL], [0.5, "#2A1B63"], [1, TEAL]], text=np.where(np.isnan(pv.values), "", np.round(pv.values * 100).astype(str)), texttemplate="%{text}%",
                hovertemplate="%{y} %{x}: %{z:.1%}<extra></extra>", showscale=False, xgap=3, ygap=3,
            ))
            style(fig, 360)
            fig.update_yaxes(autorange="reversed")
            show(fig, "heat")
        else:
            st.info("Not enough history for this metric and time basis.")

    section("Payment categories", f"What people pay for in {disp(focus)}. Counts only; the Pulse data has no value split by category.")
    cs = category_series(focus)
    pivot = cs.pivot_table(index=["p", "label"], columns="category", values="count", aggfunc="sum").reset_index().sort_values("p")
    cats = ["P2P", "Retail", "Utility"]
    pivot["total"] = pivot[cats].sum(axis=1)
    cc1, cc2 = st.columns([1.6, 1], gap="large")
    with cc1:
        fig = go.Figure()
        if category == "All":
            for cname, colr in zip(cats, [VIOLET, MARIGOLD, TEAL]):
                fig.add_trace(go.Scatter(x=pivot["label"], y=pivot[cname] / pivot["total"], name=cname, stackgroup="one", mode="lines",
                                         line=dict(width=0.5, color=colr), hovertemplate="%{x}<br>%{y:.1%}<extra>" + cname + "</extra>"))
            fig.update_yaxes(tickformat=".0%", title="Share of transactions")
            style(fig, 360, legend=True)
        else:
            dv, un = unit_for(pivot[category].max(), "count")
            fig.add_trace(go.Bar(x=pivot["label"], y=pivot[category] / dv, marker_color=VIOLET, name=category,
                                 hovertemplate="%{x}<br>%{y:,.2f} " + un + "<extra></extra>"))
            fig.add_trace(go.Scatter(x=pivot["label"], y=pivot[category] / pivot["total"], yaxis="y2", name="Share of all", mode="lines",
                                     line=dict(color=MARIGOLD, width=3), hovertemplate="%{x}<br>%{y:.1%}<extra>Share</extra>"))
            fig.update_layout(yaxis2=dict(overlaying="y", side="right", tickformat=".0%", showgrid=False, rangemode="tozero"))
            fig.update_yaxes(title=f"{category} transactions ({un})", selector=dict(overlaying=None))
            style(fig, 360, legend=True)
        fig.update_xaxes(nticks=10)
        show(fig, "cat_main")
    with cc2:
        last = pivot[pivot.p == year * 4 + quarter]
        if len(last):
            vals = [float(last[c].iloc[0]) for c in cats]
            fig = go.Figure(go.Pie(labels=cats, values=vals, hole=0.62, marker=dict(colors=[VIOLET, MARIGOLD, TEAL], line=dict(color=BG, width=3)),
                                   textinfo="label+percent", sort=False, hovertemplate="%{label}: %{value:,.0f}<extra></extra>"))
            fig.add_annotation(text=f"<b>{fmt_count(sum(vals))}</b><br><span style='font-size:11px;color:{MUTED}'>{plabel}</span>", showarrow=False, font=dict(size=18))
            style(fig, 360)
            show(fig, "cat_donut")

    section("Time-lapse", "Press play to watch the map fill in, quarter by quarter. Colours are fixed across frames so growth is visible.")
    sp = spanel.dropna(subset=[col]).copy()
    sp = sp[sp.p <= year * 4 + quarter].sort_values("p")
    if len(sp):
        dv, un = unit_for(sp[col].max(), vfmt)
        sp["val"] = sp[col] / dv
        cap = float(np.nanpercentile(sp[sp.p == sp.p.max()]["val"], 97)) or 1
        center, zoom = {"lat": 22.8, "lon": 80.5}, 3.3
        fig = px.choropleth_map(sp, geojson=GJ, locations="state", color="val", animation_frame="label", range_color=(0, cap),
                                color_continuous_scale=cscale, labels={"val": un or metric_label}, center=center, zoom=zoom, opacity=0.95)
        fig.update_traces(marker_line_color="rgba(255,255,255,.35)", marker_line_width=0.6)
        fig.update_layout(map=dict(style=DARK_STYLE, center=center, zoom=zoom), height=560, margin=dict(l=0, r=0, t=0, b=0),
                          paper_bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT), coloraxis_colorbar=dict(thickness=10, len=0.5, outlinewidth=0))
        fig.update_layout(
            updatemenus=[dict(showactive=False, bgcolor=SURF2, bordercolor=VIOLET, font=dict(color=TEXT))],
            sliders=[dict(currentvalue=dict(prefix="", font=dict(color=MARIGOLD)), font=dict(color=MUTED), bgcolor=SURF2, activebgcolor=VIOLET,
                          bordercolor="rgba(0,0,0,0)", tickcolor="rgba(0,0,0,0)")])
        show(fig, "timelapse")

    section("State race", "The ten leading states each quarter. Press play and watch the ranking reshuffle.")
    rp = spanel.dropna(subset=[col])
    rp = rp[rp.p <= year * 4 + quarter]
    if rp.p.nunique() > 2:
        rdiv, runit = unit_for(rp[col].max(), vfmt)
        pal = ["#9B6CFF", "#FFB020", "#2DD4BF", "#FF6B6B", "#E85DA0", "#60A5FA", "#A3E635", "#FB923C", "#22D3EE", "#F472B6", "#818CF8", "#FACC15", "#4ADE80", "#F87171", "#C084FC", "#94A3B8"]
        ever = sorted({st_ for pp in rp.p.unique() for st_ in rp[rp.p == pp].nlargest(10, col)["state"]})
        cmap = {n: pal[i % len(pal)] for i, n in enumerate(ever)}
        xmax = rp[rp.p == rp.p.max()][col].max() / rdiv * 1.3
        frames, labels = [], []
        for pp in sorted(rp.p.unique()):
            t = rp[rp.p == pp].nlargest(10, col)
            labels.append(t["label"].iloc[0])
            frames.append(go.Frame(name=labels[-1], data=[go.Bar(
                x=t[col] / rdiv, y=list(range(1, len(t) + 1)), orientation="h", marker=dict(color=[cmap[x] for x in t["state"]]),
                text=[f"{disp(n)}  {fmt_val(v, vfmt)}" for n, v in zip(t["state"], t[col])], textposition="outside", cliponaxis=False,
                hoverinfo="skip")]))
        fig = go.Figure(data=frames[-1].data, frames=frames)
        fig.update_layout(
            height=520, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Figtree, sans-serif", color=TEXT, size=13),
            margin=dict(l=10, r=10, t=10, b=120), showlegend=False,
            xaxis=dict(range=[0, xmax], title=runit, gridcolor="rgba(255,255,255,.06)", zeroline=False),
            yaxis=dict(range=[10.6, 0.4], visible=False),
            updatemenus=[dict(type="buttons", direction="left", x=0.0, y=-0.12, xanchor="left", yanchor="top", pad=dict(t=6), showactive=False, bgcolor=SURF2, bordercolor=VIOLET, font=dict(color=TEXT),
                              buttons=[dict(label="Play", method="animate", args=[None, dict(frame=dict(duration=550, redraw=True), fromcurrent=False, transition=dict(duration=350, easing="linear"))]),
                                       dict(label="Pause", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate", transition=dict(duration=0))])])],
            sliders=[dict(active=len(frames) - 1, x=0.16, len=0.84, y=-0.12, yanchor="top", pad=dict(t=10), currentvalue=dict(prefix="", font=dict(color=MARIGOLD)),
                          font=dict(color=MUTED), bgcolor=SURF2, activebgcolor=VIOLET, bordercolor="rgba(0,0,0,0)", tickcolor="rgba(0,0,0,0)",
                          steps=[dict(label=l, method="animate", args=[[l], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))]) for l in labels])],
        )
        show(fig, "race")

# ───────────────────────── State deep-dive ─────────────────────────
with tab_state:
    if focus == "All India":
        ranked = snap.dropna(subset=["value"]).sort_values("value", ascending=False)
        deep = ranked.iloc[0]["state"] if len(ranked) else states[0]
        st.info(f"You're focused on All India, so this tab opens on the leading state, {disp(deep)}. Choose a state under “Focus on” to switch.")
    else:
        deep = focus
    dp = district_panel(deep, ttm, lag)
    dsnap = pick(dp, year, quarter).copy()
    dsnap["value"] = dsnap[col]
    dsnap["growth"] = dsnap[f"g_{col}"]
    me = snap[snap.state == deep]

    h1, h2, h3 = st.columns(3)
    if len(me) and not me.value.isna().all():
        v = me.iloc[0]["value"]
        rank = int(snap["value"].rank(ascending=False)[me.index[0]])
        share = v / snap["value"].sum() * 100 if kind_ in ("flow", "stock") else np.nan
        cards = [
            (f"{disp(deep)}, {metric_label.lower()}", fmt_val(v, vfmt), f"{fmt_pct(me.iloc[0]['growth'])} {gname}"),
            ("National rank", f"#{rank} of {int(snap['value'].notna().sum())}", "among states and union territories"),
            ("Share of India" if kind_ in ("flow", "stock") else "Vs national figure",
             f"{share:.1f}%" if not pd.isna(share) else fmt_val(nat[(nat.year == year) & (nat.quarter == quarter)][col].iloc[0], vfmt), "in " + span if not pd.isna(share) else "all-India value"),
        ]
        for k, (a, b, c) in zip((h1, h2, h3), cards):
            k.markdown(f"<div class='kpi'><div class='kpi-l'>{a}</div><div class='kpi-v'>{b}</div><div class='kpi-d flat'>{c}</div></div>", unsafe_allow_html=True)

    d1, d2 = st.columns(2, gap="large")
    with d1:
        section(f"{'Top' if order == 'Highest first' else 'Bottom'} districts in {disp(deep)}", f"{metric_label}, {span}.")
        r = dsnap.dropna(subset=["value"]).sort_values("value", ascending=(order == "Lowest first")).head(topn).iloc[::-1]
        if len(r):
            dv, un = unit_for(r["value"].max(), vfmt)
            fig = go.Figure(go.Bar(
                x=r["value"] / dv, y=r["district"].str.title(), orientation="h", marker=dict(color=r["value"], colorscale=cscale),
                text=[f"{fmt_val(v, vfmt)}  ({fmt_pct(g)})" for v, g in zip(r["value"], r["growth"])], textposition="outside", cliponaxis=False,
                hovertemplate="%{y}<br>%{text}<extra></extra>"))
            style(fig, max(320, 34 * len(r) + 60))
            fig.update_xaxes(title=un, range=[0, (r["value"] / dv).max() * 1.7])
            fig.update_layout(margin=dict(r=30))
            show(fig, "dist_bar")
        else:
            st.info("No district data for this period and metric.")
    with d2:
        section("District footprint", "Tile size is payment value. Colour shows growth.")
        t = dsnap.dropna(subset=["txn_amount"])
        t = t[t.txn_amount > 0]
        if len(t):
            t = t.assign(name=t["district"].str.title(), shown=t[col].map(lambda x: fmt_val(x, vfmt)), g=t["growth"].map(fmt_pct))
            gcol = t["growth"].replace([np.inf, -np.inf], np.nan)
            lo, hi = (float(np.nanpercentile(gcol, 5)), float(np.nanpercentile(gcol, 95))) if gcol.notna().sum() > 3 else (None, None)
            fig = go.Figure(go.Treemap(
                labels=t["name"], parents=[""] * len(t), values=t["txn_amount"], customdata=np.stack([t["shown"], t["g"]], axis=-1),
                marker=dict(colors=gcol.fillna(gcol.median() if gcol.notna().any() else 0), colorscale=cscale, cmin=lo, cmax=hi,
                            line=dict(width=2, color=BG), pad=dict(t=0, l=0, r=0, b=0), showscale=False),
                pathbar=dict(visible=False), tiling=dict(pad=0), textfont=dict(color="white"), root=dict(color="rgba(0,0,0,0)"),
                hovertemplate="<b>%{label}</b><br>" + metric_label + ": %{customdata[0]}<br>" + gname + ": %{customdata[1]}<extra></extra>",
            ))
            style(fig, 420)
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0))
            show(fig, "dist_tree")

    section(f"District trends in {disp(deep)}", f"The five districts with the highest {metric_label.lower()} in {plabel}.")
    top5 = dsnap.dropna(subset=["value"]).nlargest(5, "value")["district"].tolist()
    tp = dp[dp.district.isin(top5) & dp[col].notna()]
    if len(tp):
        dv, un = unit_for(tp[col].max(), vfmt)
        fig = px.line(tp, x="label", y=tp[col] / dv, color=tp["district"].str.title(), color_discrete_sequence=COLORWAY, labels={"y": un, "label": "", "color": ""})
        fig.update_traces(line=dict(width=2.8))
        style(fig, 380, legend=True)
        fig.update_xaxes(nticks=12)
        show(fig, "dist_lines")

    if compare != "None":
        section(f"{disp(deep)} against {disp(compare)}", f"Both indexed to 100 at their first common quarter, so scale doesn't hide the shape. Metric: {metric_label.lower()}.")
        a = entity_series(deep, ttm, lag)[["p", "label", col]].dropna()
        b = entity_series(compare, ttm, lag)[["p", "label", col]].dropna()
        m = a.merge(b, on=["p", "label"], suffixes=("_a", "_b"))
        m = m[(m[f"{col}_a"] > 0) & (m[f"{col}_b"] > 0)]
        if len(m) > 1:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=m["label"], y=m[f"{col}_a"] / m[f"{col}_a"].iloc[0] * 100, name=disp(deep), line=dict(color=VIOLET, width=3)))
            fig.add_trace(go.Scatter(x=m["label"], y=m[f"{col}_b"] / m[f"{col}_b"].iloc[0] * 100, name=disp(compare), line=dict(color=MARIGOLD, width=3)))
            style(fig, 360, legend=True)
            fig.update_yaxes(title="Index (first quarter = 100)", type="log")
            fig.update_xaxes(nticks=12)
            show(fig, "cmp_index")
        else:
            st.info("The two selections don't have enough overlapping history for this metric.")


# ───────────────────────── Devices and payments (Drive dataset) ─────────────────────────
BRAND_COLORS = {"Xiaomi": MARIGOLD, "Samsung": SKY, "Vivo": VIOLET, "Oppo": TEAL, "OnePlus": CORAL, "Realme": PINK, "Apple": "#E5E7EB",
                "Motorola": "#A3E635", "Huawei": "#F59E0B", "Lenovo": "#34D399", "Tecno": "#C084FC", "Others": "#6B5CA5", "Other brands": "#6B5CA5"}
PTYPE_COLORS = {"Peer-to-peer payments": VIOLET, "Merchant payments": MARIGOLD, "Recharge & bill payments": TEAL, "Financial Services": CORAL, "Others": "#6B5CA5"}


def clamp_period(df, y, q):
    ps = sorted(set(zip(df.year, df.quarter)))
    le = [x for x in ps if x <= (y, q)]
    return le[-1] if le else ps[0]


def bcolor(b):
    return BRAND_COLORS.get(b, "#8C7BC7")


with tab_dev:
    if BR.empty or MIX.empty:
        st.info("Add drive_brands.csv and drive_mix.csv to the data folder (see build_drive.py) to unlock this tab.")
    else:
        by, bq = clamp_period(BR, year, quarter)
        my, mq = clamp_period(MIX, year, quarter)
        first_b = sorted(set(zip(BR.year, BR.quarter)))[0]
        note = []
        if (by, bq) != (year, quarter):
            note.append(f"handset data ends at Q{bq} {by}")
        if (my, mq) != (year, quarter):
            note.append(f"payment-type data ends at Q{mq} {my}")
        st.markdown(
            f"<div class='sec-s'>This tab uses the earlier Pulse export, which has handset brands and payment value by type. "
            f"{('For your selection, ' + ' and '.join(note) + ', so the latest available quarter is shown.') if note else ''}</div>",
            unsafe_allow_html=True,
        )

        cur = BR[(BR.year == by) & (BR.quarter == bq)]
        ent = cur if focus == "All India" else cur[cur.state == focus]
        sh = ent.groupby("brand").users.sum()
        sh = (sh / sh.sum()).sort_values(ascending=False)
        named = sh.drop("Others", errors="ignore")

        section(f"Which handsets run PhonePe, {disp(focus)}, Q{bq} {by}", "Share of registered users by phone brand. The map shows the leading brand in each state.")
        m1, m2 = st.columns([2.1, 1], gap="large")
        with m1:
            nm = cur[cur.brand != "Others"]
            dom = nm.loc[nm.groupby("state").share.idxmax()]
            fig = go.Figure()
            fig.add_trace(go.Choroplethmap(geojson=GJ, locations=dom["state"], z=[0] * len(dom), colorscale=[[0, "#1A1040"], [1, "#1A1040"]],
                                           showscale=False, marker_line_color="rgba(255,255,255,.22)", marker_line_width=0.8, hoverinfo="skip"))
            for b, grp in dom.groupby("brand"):
                fig.add_trace(go.Choroplethmap(
                    geojson=GJ, locations=grp["state"], z=[1] * len(grp), colorscale=[[0, bcolor(b)], [1, bcolor(b)]], showscale=False,
                    name=f"{b} ({len(grp)})", showlegend=True, marker_line_color="rgba(255,255,255,.4)", marker_line_width=0.8, marker_opacity=0.92,
                    customdata=np.stack([grp["state"].map(disp), grp["share"].map(lambda v: f"{v * 100:.1f}%")], axis=-1),
                    hovertemplate="<b>%{customdata[0]}</b><br>" + b + ": %{customdata[1]} of users<extra></extra>"))
            center, zoom = map_view()
            fig.update_layout(map=dict(style=DARK_STYLE, center=center, zoom=zoom), height=560, margin=dict(l=0, r=0, t=0, b=0),
                              paper_bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT, family="Figtree, sans-serif"),
                              legend=dict(bgcolor="rgba(27,17,64,.75)", font=dict(color=TEXT), x=0.01, y=0.99, title=dict(text="Leading brand (states)")))
            show(fig, "brand_map")
        with m2:
            r = named.head(topn)
            r = r.iloc[::-1] if order == "Highest first" else named.tail(topn)
            fig = go.Figure(go.Bar(x=r.values * 100, y=r.index, orientation="h", marker=dict(color=[bcolor(b) for b in r.index]),
                                   text=[f"{v * 100:.1f}%" for v in r.values], textposition="outside", cliponaxis=False,
                                   hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
            style(fig, max(380, 34 * len(r) + 80))
            fig.update_xaxes(title="Share of users (%)", range=[0, max(r.values * 100) * 1.25])
            show(fig, "brand_bar")

        section("How the handset mix shifted", f"Brand share of users from Q{first_b[1]} {first_b[0]} to Q{bq} {by}.")
        b1, b2 = st.columns([1.5, 1], gap="large")
        allb = BR if focus == "All India" else BR[BR.state == focus]
        g = allb.groupby(["year", "quarter", "brand"], as_index=False).users.sum()
        g["tot"] = g.groupby(["year", "quarter"]).users.transform("sum")
        g["share"] = g.users / g.tot
        g = g[(g.year < by) | ((g.year == by) & (g.quarter <= bq))]
        g["p"] = g.year * 4 + g.quarter
        g["label"] = "Q" + g.quarter.astype(str) + " " + g.year.astype(str)
        topb = [b for b in named.index[:8]]
        g["grp"] = np.where(g.brand.isin(topb), g.brand, "Other brands")
        gg = g.groupby(["p", "label", "grp"], as_index=False).share.sum().sort_values("p")
        with b1:
            fig = go.Figure()
            for b in topb + ["Other brands"]:
                d = gg[gg.grp == b]
                fig.add_trace(go.Scatter(x=d["label"], y=d["share"], name=b, stackgroup="one", mode="lines", line=dict(width=0.6, color=bcolor(b)), fillcolor=bcolor(b),
                                         hovertemplate="%{x}<br>%{y:.1%}<extra>" + b + "</extra>"))
            style(fig, 420, legend=True)
            fig.update_yaxes(tickformat=".0%", range=[0, 1])
            fig.update_xaxes(nticks=10)
            show(fig, "brand_area")
        with b2:
            first = g[(g.year == first_b[0]) & (g.quarter == first_b[1])].set_index("brand").share
            lastp = g[(g.year == by) & (g.quarter == bq)].set_index("brand").share
            names = [b for b in named.index[:10]]
            fig = go.Figure()
            moves = []
            for b in names:
                a, z = float(first.get(b, 0)), float(lastp.get(b, 0))
                moves.append((b, a, z))
                colr = TEAL if z >= a else CORAL
                fig.add_trace(go.Scatter(x=[a * 100, z * 100], y=[b, b], mode="lines+markers", line=dict(color=colr, width=3),
                                         marker=dict(size=[8, 12], color=[MUTED, colr]), showlegend=False,
                                         hovertemplate=b + ": %{x:.1f}%<extra></extra>"))
            style(fig, 420)
            fig.update_xaxes(title="Share of users (%)")
            fig.update_yaxes(autorange="reversed")
            show(fig, "brand_dumbbell")
            if moves:
                gain = max(moves, key=lambda t: t[2] - t[1])
                loss = min(moves, key=lambda t: t[2] - t[1])
                st.markdown(
                    f"<div class='card read'><p><b>{gain[0]}</b> gained the most, from {gain[1] * 100:.1f}% to {gain[2] * 100:.1f}%. "
                    f"<b>{loss[0]}</b> lost the most, from {loss[1] * 100:.1f}% to {loss[2] * 100:.1f}%.</p></div>", unsafe_allow_html=True)

        section(f"What people pay for, by value, {disp(focus)}", f"Five payment types. Value split is available up to Q{mq} {my}.")
        mm = MIX if focus == "All India" else MIX[MIX.state == focus]
        mg = mm.groupby(["year", "quarter", "ptype"], as_index=False)[["count", "amount"]].sum()
        mg["p"] = mg.year * 4 + mg.quarter
        mg["label"] = "Q" + mg.quarter.astype(str) + " " + mg.year.astype(str)
        mg = mg[mg.p <= my * 4 + mq].sort_values("p")
        mg["tot"] = mg.groupby("p").amount.transform("sum")
        p1, p2 = st.columns([1.5, 1], gap="large")
        with p1:
            fig = go.Figure()
            for pt in PTYPE_COLORS:
                d = mg[mg.ptype == pt]
                fig.add_trace(go.Scatter(x=d["label"], y=d["amount"] / d["tot"], name=pt, stackgroup="one", mode="lines",
                                         line=dict(width=0.6, color=PTYPE_COLORS[pt]), fillcolor=PTYPE_COLORS[pt], hovertemplate="%{x}<br>%{y:.1%} of value<extra>" + pt + "</extra>"))
            style(fig, 400, legend=True)
            fig.update_yaxes(tickformat=".0%", range=[0, 1], title="Share of payment value")
            fig.update_xaxes(nticks=10)
            show(fig, "ptype_area")
        with p2:
            now_p = mg[(mg.year == my) & (mg.quarter == mq)].copy()
            now_p["ticket"] = now_p.amount / now_p["count"].replace(0, np.nan)
            now_p = now_p.sort_values("ticket")
            fig = go.Figure(go.Bar(x=now_p["ticket"], y=now_p["ptype"], orientation="h", marker=dict(color=[PTYPE_COLORS.get(t, VIOLET) for t in now_p["ptype"]]),
                                   text=[f"₹{v:,.0f}" for v in now_p["ticket"]], textposition="outside", cliponaxis=False,
                                   hovertemplate="%{y}: ₹%{x:,.0f} per payment<extra></extra>"))
            style(fig, 400)
            fig.update_xaxes(title=f"Average ticket, Q{mq} {my} (₹)", range=[0, now_p["ticket"].max() * 1.25 if len(now_p) else 1])
            show(fig, "ptype_ticket")

# ───────────────────────── Explorer ─────────────────────────
with tab_data:
    section("Every state, one period", f"{plabel}, {basis.lower()}. Sort any column, then download the full dataset below.")
    tbl = snap[["name", "txn_count", "txn_amount", "users", "merchants", "ticket", "tpu", f"g_{col}"]].rename(columns={
        "name": "State", "txn_count": "Transactions", "txn_amount": "Payment value (₹)", "users": "Registered users", "merchants": "Merchants",
        "ticket": "Avg ticket (₹)", "tpu": "Txns per user", f"g_{col}": f"{metric_label} {gname}"})
    tbl = tbl.sort_values("Payment value (₹)", ascending=False)
    st.dataframe(tbl, hide_index=True, width="stretch", height=520, column_config={
        "Transactions": st.column_config.NumberColumn(format="%d"),
        "Payment value (₹)": st.column_config.NumberColumn(format="₹%.3e"),
        "Registered users": st.column_config.NumberColumn(format="%d"),
        "Merchants": st.column_config.NumberColumn(format="%d"),
        "Avg ticket (₹)": st.column_config.NumberColumn(format="₹%.0f"),
        "Txns per user": st.column_config.NumberColumn(format="%.1f"),
        f"{metric_label} {gname}": st.column_config.NumberColumn(format="percent"),
    })
    d1, d2, d3 = st.columns(3)
    d1.download_button("Download state data (CSV)", ST.to_csv(index=False), "pulse_state_quarterly.csv", "text/csv")
    d2.download_button("Download district data (CSV)", DI.to_csv(index=False), "pulse_district_quarterly.csv", "text/csv")
    d3.download_button("Download category data (CSV)", CAT.to_csv(index=False), "pulse_category_quarterly.csv", "text/csv")

    with st.expander("About the data and how numbers are calculated"):
        st.markdown(
            f"""
**Source.** PhonePe Pulse open data, {periods[0][0]} Q{periods[0][1]} to {periods[-1][0]} Q{periods[-1][1]}: 36 states and union territories, {DI[['state','district']].drop_duplicates().shape[0]} districts.

**Transactions and payment value** are totals for the quarter. **Registered users and merchants** are cumulative counts at the end of the quarter, so they never add up across time.

**Trailing 4 quarters** sums the latest four quarters of transactions and payment value. It removes seasonality, so growth reflects the trend rather than the festive quarter.

**Growth** compares with the same quarter a year earlier (YoY) or the previous quarter (QoQ). **Compound growth** is the yearly rate that takes the starting value to the current one.

**Derived metrics:** average ticket = payment value ÷ transactions. Transactions per user = transactions ÷ registered users. Spend per user = payment value ÷ registered users.

**Limits.** Payment value is available by state and district, but the category split (P2P, Retail, Utility) is counts only. Merchant counts are missing for the earliest quarters and some small districts. Boundaries are drawn from 2011-era state outlines and may differ from current administrative maps.
"""
        )

    with st.expander("How the two data sources compare"):
        if MIX.empty:
            st.write("Drive export not loaded.")
        else:
            a = MIX.groupby("year")[["count", "amount"]].sum()
            b = ST.groupby("year")[["txn_count", "txn_amount"]].sum()
            c = a.join(b, how="inner")
            c = pd.DataFrame({"Year": c.index, "Transactions: Drive export": c["count"], "Transactions: GitHub repo": c.txn_count,
                              "Difference": c["count"] / c.txn_count - 1, "Value: Drive export (₹)": c.amount, "Value: GitHub repo (₹)": c.txn_amount,
                              "Value difference": c.amount / c.txn_amount - 1})
            st.markdown("For 2018 to 2022 both sources cover the same quarters, so you can check how closely they agree. The headline figures in this app come from the GitHub repo because it is the more recent, restated cut and runs to 2026. The Drive export supplies handset brands and payment value by type.")
            st.dataframe(c, hide_index=True, width="stretch", column_config={
                "Year": st.column_config.NumberColumn(format="%d"), "Transactions: Drive export": st.column_config.NumberColumn(format="%d"),
                "Transactions: GitHub repo": st.column_config.NumberColumn(format="%d"), "Difference": st.column_config.NumberColumn(format="percent"),
                "Value: Drive export (₹)": st.column_config.NumberColumn(format="₹%.3e"), "Value: GitHub repo (₹)": st.column_config.NumberColumn(format="₹%.3e"),
                "Value difference": st.column_config.NumberColumn(format="percent")})
