"""
streamlit_app.py
Business Insider Markets-style dark UI for OpenVan.camp fuel prices.
Fixed: readable sidebar text colors, improved dark theme, outlier normalization.
"""
import streamlit as st
import pandas as pd
from datetime import datetime

from config import COUNTRIES, FUEL_TYPES, ATTRIBUTION_TEXT, ATTRIBUTION_URL, APP_TITLE
from collector import fetch_all_fuel_prices, extract_country_prices
from processor import save_prices, get_prices

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# DARK FINANCIAL THEME CSS (Sidebar text fixed)
# ============================================================
st.markdown("""
<style>
    /* ---- Global background & default text ---- */
    .stApp {
        background-color: #0b0f17 !important;
        color: #e5e7eb !important;
    }

    /* ---- Main content headings & paragraphs ---- */
    .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
    .stApp p, .stApp span, .stApp label, .stApp div {
        color: #e5e7eb;
    }
    .stApp h1, .stApp h2, .stApp h3 {
        color: #f9fafb !important;
    }

    /* ---- Sidebar container ---- */
    section[data-testid="stSidebar"] {
        background-color: #111827 !important;
        border-right: 1px solid #1f2937;
    }
    section[data-testid="stSidebar"] * {
        color: #e5e7eb !important;
    }
    /* Sidebar section headers */
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] h4,
    section[data-testid="stSidebar"] h5,
    section[data-testid="stSidebar"] h6 {
        color: #f9fafb !important;
    }
    /* Sidebar muted captions / small labels */
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stRadio label,
    section[data-testid="stSidebar"] .stCheckbox label,
    section[data-testid="stSidebar"] .stSelectbox label {
        color: #cbd5e1 !important;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #9ca3af !important;
    }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
        color: #9ca3af !important;
    }

    /* ---- Selectbox & inputs inside sidebar ---- */
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background-color: #1f2937 !important;
        border: 1px solid #374151 !important;
        color: #f9fafb !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] span {
        color: #f9fafb !important;
    }

    /* ---- Ticker strip ---- */
    .ticker-strip {
        display: flex;
        flex-wrap: nowrap;
        gap: 12px;
        padding: 12px 16px;
        background: #0f172a;
        border: 1px solid #1f2937;
        border-radius: 10px;
        margin-bottom: 20px;
        overflow-x: auto;
    }
    .ticker-item {
        display: inline-flex;
        flex-direction: column;
        min-width: 140px;
        padding: 4px 14px;
        border-right: 1px solid #1f2937;
    }
    .ticker-item:last-child { border-right: none; }
    .ticker-label {
        font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em;
        color: #9ca3af !important;
    }
    .ticker-value {
        font-size: 18px; font-weight: 700; color: #f9fafb !important;
        font-variant-numeric: tabular-nums;
    }
    .ticker-delta { color: #34d399 !important; font-size: 12px; }

    /* ---- Hero quote ---- */
    .hero-card {
        background: linear-gradient(135deg, #111827 0%, #0f172a 100%);
        border: 1px solid #1f2937;
        border-radius: 12px;
        padding: 28px 32px;
        margin-bottom: 20px;
    }
    .hero-label {
        font-size: 13px; color: #9ca3af !important; text-transform: uppercase;
        letter-spacing: 0.1em; margin-bottom: 6px;
    }
    .hero-price {
        font-size: 52px; font-weight: 800; color: #f9fafb !important;
        font-variant-numeric: tabular-nums; line-height: 1.1;
    }
    .hero-unit { color: #34d399 !important; font-size: 18px; font-weight: 600; margin-left: 10px; }
    .hero-sub { font-size: 13px; color: #9ca3af !important; margin-top: 8px; }

    /* ---- KPI cards ---- */
    .kpi-card {
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 10px;
        padding: 16px 20px;
    }
    .kpi-label {
        font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em;
        color: #9ca3af !important;
    }
    .kpi-value {
        font-size: 26px; font-weight: 700; color: #f9fafb !important;
        font-variant-numeric: tabular-nums; margin-top: 4px;
    }
    .kpi-sub { font-size: 12px; color: #9ca3af !important; margin-top: 4px; }

    /* ---- Buttons ---- */
    .stButton > button {
        background: #10b981 !important;
        color: #0b0f17 !important;
        border: none !important;
        font-weight: 700 !important;
        border-radius: 8px !important;
    }
    .stButton > button:hover { background: #34d399 !important; }
    .stButton > button * { color: #0b0f17 !important; }

    /* ---- Footer ---- */
    .footer {
        margin-top: 32px; padding-top: 16px;
        border-top: 1px solid #1f2937;
        font-size: 12px; color: #9ca3af !important; text-align: center;
    }
    .footer a { color: #34d399 !important; text-decoration: none; }

    /* ---- Dataframe in dark theme ---- */
    div[data-testid="stDataFrame"] {
        border: 1px solid #1f2937;
        border-radius: 8px;
        background-color: #111827 !important;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# SIDEBAR
# ============================================================
with st.sidebar:
    st.markdown("### 🛢️ Fuel Terminal")
    st.markdown("---")

    fuel_label = st.selectbox("Fuel type", list(FUEL_TYPES.keys()), index=0)
    fuel_code = FUEL_TYPES[fuel_label]

    st.markdown("---")
    st.markdown("#### Sort")
    sort_label = st.radio("Sort by", ["Price (EUR)", "Country Name", "Region"])
    sort_map = {"Price (EUR)": "price_eur", "Country Name": "country_name", "Region": "region"}
    sort_col = sort_map[sort_label]
    sort_asc = st.checkbox("Ascending", value=(sort_col == "price_eur"))

    st.markdown("---")
    fetch_clicked = st.button("🔄 Fetch Latest Data", use_container_width=True)

    st.markdown("---")
    st.caption(f"Data: [OpenVan.camp]({ATTRIBUTION_URL}) (CC BY 4.0)")

# ============================================================
# DATA FETCH / CACHE
# ============================================================
cached = get_prices(fuel_type=fuel_code, sort_by=sort_col, ascending=sort_asc)

if fetch_clicked or len(cached) == 0:
    with st.spinner("Fetching latest fuel prices…"):
        all_data = fetch_all_fuel_prices()

    if all_data:
        codes = list(COUNTRIES.values())
        records = extract_country_prices(all_data, codes, fuel_code)
        if records:
            saved = save_prices(records)
            if fetch_clicked:
                st.toast(f"✅ Saved {saved} country records")
    else:
        st.error("❌ Failed to fetch from OpenVan.camp. Check your internet connection.")

rows = get_prices(fuel_type=fuel_code, sort_by=sort_col, ascending=sort_asc)
if not rows:
    st.info("No cached data yet. Click **Fetch Latest Data** in the sidebar.")
    st.stop()

df = pd.DataFrame(rows)
valid = df[(df["price_eur"] > 0.1) & (df["price_eur"] < 10.0)]

if valid.empty:
    st.warning("No plausible price records in cache. Click **Fetch Latest Data** to re-sync.")
    st.stop()

# ============================================================
# TICKER STRIP
# ============================================================
ticker_parts = []
for f_label, f_code in FUEL_TYPES.items():
    f_rows = get_prices(fuel_type=f_code)
    f_prices = [r["price_eur"] for r in f_rows if 0.1 < (r["price_eur"] or 0) < 10.0]
    if f_prices:
        avg = sum(f_prices) / len(f_prices)
        ticker_parts.append(
            f'<div class="ticker-item">'
            f'<span class="ticker-label">{f_label}</span>'
            f'<span class="ticker-value">€{avg:.3f}</span>'
            f'<span class="ticker-delta">avg EUR/L</span>'
            f'</div>'
        )

ticker_html = '<div class="ticker-strip">' + "".join(ticker_parts) + "</div>"
st.markdown(ticker_html, unsafe_allow_html=True)

# ============================================================
# HERO QUOTE
# ============================================================
cheapest = valid.loc[valid["price_eur"].idxmin()]
avg_price = valid["price_eur"].mean()
spread = valid["price_eur"].max() - valid["price_eur"].min()

st.markdown(
    f'<div class="hero-card">'
    f'<div class="hero-label">{fuel_label} — Global Average</div>'
    f'<div><span class="hero-price">€{avg_price:.3f}</span>'
    f'<span class="hero-unit">/ liter</span></div>'
    f'<div class="hero-sub">'
    f'Cheapest: <b>{cheapest["country_name"]}</b> at €{cheapest["price_eur"]:.3f} &nbsp;·&nbsp; '
    f'Spread: €{spread:.3f} &nbsp;·&nbsp; '
    f'Updated: {datetime.now().strftime("%Y-%m-%d %H:%M")}'
    f'</div></div>',
    unsafe_allow_html=True,
)

# ============================================================
# KPI CARDS
# ============================================================
c1, c2, c3, c4 = st.columns(4)
c1.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Countries Tracked</div>'
    f'<div class="kpi-value">{len(valid)}</div>'
    f'<div class="kpi-sub">Across {valid["region"].nunique()} regions</div></div>',
    unsafe_allow_html=True,
)
c2.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Cheapest Country</div>'
    f'<div class="kpi-value">€{cheapest["price_eur"]:.3f}</div>'
    f'<div class="kpi-sub">{cheapest["country_name"]}</div></div>',
    unsafe_allow_html=True,
)
c3.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Average Price</div>'
    f'<div class="kpi-value">€{avg_price:.3f}</div>'
    f'<div class="kpi-sub">per liter</div></div>',
    unsafe_allow_html=True,
)
c4.markdown(
    f'<div class="kpi-card"><div class="kpi-label">Price Spread</div>'
    f'<div class="kpi-value">€{spread:.3f}</div>'
    f'<div class="kpi-sub">Max − Min</div></div>',
    unsafe_allow_html=True,
)

st.markdown("<br>", unsafe_allow_html=True)

# ============================================================
# CHART + TABLE
# ============================================================
chart_col, table_col = st.columns([1, 1.3])

with chart_col:
    st.markdown("### 📊 Price Comparison (EUR/L)")
    chart_df = valid.sort_values("price_eur")[["country_name", "price_eur"]].set_index("country_name")
    st.bar_chart(chart_df, height=420, color="#34d399")

with table_col:
    st.markdown("### 📋 Ranked Prices")
    display = valid[["country_name", "price_eur", "currency", "unit", "region"]].copy()
    display.columns = ["Country", "Price (EUR)", "Currency", "Unit", "Region"]
    display = display.reset_index(drop=True)
    display.index = display.index + 1
    min_price = display["Price (EUR)"].min()

    def highlight_cheapest(row):
        if row["Price (EUR)"] == min_price:
            return ["background-color: #064e3b; color: #a7f3d0; font-weight: 600"] * len(row)
        return [""] * len(row)

    st.dataframe(
        display.style.apply(highlight_cheapest, axis=1).format({"Price (EUR)": "€{:.3f}"}),
        use_container_width=True,
        height=420,
    )

# ============================================================
# COUNTRY INSPECTOR
# ============================================================
st.markdown("---")
st.markdown("### 🔎 Country Inspector")
selected = st.selectbox("Select a country", valid["country_name"].tolist())
if selected:
    row = valid[valid["country_name"] == selected].iloc[0]
    d1, d2 = st.columns(2)
    d1.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Country</div>'
        f'<div class="kpi-value">{row["country_name"]}</div>'
        f'<div class="kpi-sub">{row["country_code"]} · {row["region"]}</div></div>',
        unsafe_allow_html=True,
    )
    d2.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Price</div>'
        f'<div class="kpi-value">€{row["price_eur"]:.3f}</div>'
        f'<div class="kpi-sub">per {row["unit"]} · {row["currency"]}</div></div>',
        unsafe_allow_html=True,
    )

# ============================================================
# FOOTER
# ============================================================
st.markdown(
    f'<div class="footer">{ATTRIBUTION_TEXT} — '
    f'<a href="{ATTRIBUTION_URL}" target="_blank">openvan.camp</a><br>'
    f'Fuel prices are country-level weekly retail averages from official government sources.</div>',
    unsafe_allow_html=True,
)