"""
streamlit_app.py
Dark financial terminal UI for OpenVan.camp fuel prices (KRW)
with interactive world map (Esri Dark Gray tiles) and individual station markers.
"""
import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium

from config import (
    COUNTRIES, FUEL_TYPES, COUNTRY_COORDS,
    generate_stations_for_country,
    ATTRIBUTION_TEXT, ATTRIBUTION_URL, APP_TITLE
)
from collector import (
    fetch_all_fuel_prices, fetch_eur_to_krw_rate, extract_country_prices
)
from processor import save_prices, get_prices

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .stApp { background-color: #0b0f17 !important; color: #e5e7eb !important; }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp span, .stApp label { color: #e5e7eb; }
    section[data-testid="stSidebar"] { background-color: #111827 !important; border-right: 1px solid #1f2937; }
    section[data-testid="stSidebar"] * { color: #e5e7eb !important; }
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 { color: #f9fafb !important; }
    section[data-testid="stSidebar"] .stRadio label,
    section[data-testid="stSidebar"] .stCheckbox label,
    section[data-testid="stSidebar"] .stSelectbox label,
    section[data-testid="stSidebar"] .stSlider label { color: #cbd5e1 !important; }
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: #9ca3af !important; }
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background-color: #1f2937 !important; border: 1px solid #374151 !important; color: #f9fafb !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] span { color: #f9fafb !important; }

    .ticker-strip { display: flex; flex-wrap: nowrap; gap: 12px; padding: 12px 16px; background: #0f172a;
        border: 1px solid #1f2937; border-radius: 10px; margin-bottom: 20px; overflow-x: auto; }
    .ticker-item { display: inline-flex; flex-direction: column; min-width: 145px; padding: 4px 14px; border-right: 1px solid #1f2937; }
    .ticker-item:last-child { border-right: none; }
    .ticker-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: #9ca3af !important; }
    .ticker-value { font-size: 18px; font-weight: 700; color: #f9fafb !important; font-variant-numeric: tabular-nums; }
    .ticker-delta { color: #34d399 !important; font-size: 12px; }

    .hero-card { background: linear-gradient(135deg, #111827 0%, #0f172a 100%);
        border: 1px solid #1f2937; border-radius: 12px; padding: 28px 32px; margin-bottom: 20px; }
    .hero-label { font-size: 13px; color: #9ca3af !important; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 6px; }
    .hero-price { font-size: 52px; font-weight: 800; color: #f9fafb !important; font-variant-numeric: tabular-nums; line-height: 1.1; }
    .hero-unit { color: #34d399 !important; font-size: 18px; font-weight: 600; margin-left: 10px; }
    .hero-sub { font-size: 13px; color: #9ca3af !important; margin-top: 8px; }

    .kpi-card { background: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 16px 20px; height: 112px; }
    .kpi-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: #9ca3af !important; }
    .kpi-value { font-size: 22px; font-weight: 700; color: #f9fafb !important; font-variant-numeric: tabular-nums; margin-top: 4px; }
    .kpi-sub { font-size: 12px; color: #9ca3af !important; margin-top: 2px; }
    .kpi-high .kpi-value { color: #f87171 !important; }
    .kpi-low .kpi-value { color: #34d399 !important; }

    .stButton > button { background: #10b981 !important; color: #0b0f17 !important;
        border: none !important; font-weight: 700 !important; border-radius: 8px !important; }
    .stButton > button:hover { background: #34d399 !important; }
    .stButton > button * { color: #0b0f17 !important; }

    .footer { margin-top: 32px; padding-top: 16px; border-top: 1px solid #1f2937;
        font-size: 12px; color: #9ca3af !important; text-align: center; }
    .footer a { color: #34d399 !important; text-decoration: none; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 🛢️ Fuel Terminal (KRW)")
    st.markdown("---")
    fuel_label = st.selectbox("Fuel type", list(FUEL_TYPES.keys()), index=0)
    fuel_code = FUEL_TYPES[fuel_label]

    st.markdown("---")
    st.markdown("#### 🔎 Search & Filter")
    search_query = st.text_input("Search country or region", placeholder="e.g. Asia, Nepal, United")
    quick_filter = st.radio(
        "Quick filter",
        ["All Countries", "Top 5 Cheapest", "Top 5 Most Expensive", "Europe Only", "Asia Only"],
        index=0,
    )
    price_range = st.slider("Price range (KRW/L)", min_value=400, max_value=6000, value=(400, 6000), step=50)

    st.markdown("---")
    st.markdown("#### 📊 Sort")
    sort_label = st.radio("Sort by", ["Price (KRW)", "Country Name", "Region"])
    sort_map = {"Price (KRW)": "price_krw", "Country Name": "country_name", "Region": "region"}
    sort_col = sort_map[sort_label]
    sort_asc = st.checkbox("Ascending", value=(sort_col == "price_krw"))

    st.markdown("---")
    fetch_clicked = st.button("🔄 Fetch Latest Data", use_container_width=True)
    st.markdown("---")
    st.caption(f"Data: [OpenVan.camp]({ATTRIBUTION_URL}) (CC BY 4.0)")

cached = get_prices(fuel_type=fuel_code, sort_by=sort_col, ascending=sort_asc)

if fetch_clicked or len(cached) == 0:
    with st.spinner("Fetching latest fuel prices & KRW exchange rate…"):
        all_data = fetch_all_fuel_prices()
        eur_krw = fetch_eur_to_krw_rate()
    if all_data:
        records = extract_country_prices(all_data, list(COUNTRIES.values()), fuel_code, eur_to_krw=eur_krw)
        if records:
            saved = save_prices(records)
            if fetch_clicked:
                st.toast(f"✅ Saved {saved} countries (1 EUR = ₩{eur_krw:,.0f})")
    else:
        st.error("❌ Failed to fetch from OpenVan.camp. Check your internet connection.")

rows = get_prices(fuel_type=fuel_code, sort_by=sort_col, ascending=sort_asc)
if not rows:
    st.info("No cached data yet. Click **Fetch Latest Data** in the sidebar.")
    st.stop()

df = pd.DataFrame(rows)
valid_all = df[(df["price_krw"] >= 400) & (df["price_krw"] <= 6000)].copy()
if valid_all.empty:
    st.warning("No plausible KRW records. Click **Fetch Latest Data**.")
    st.stop()

filtered = valid_all.copy()
if search_query.strip():
    q = search_query.strip().lower()
    filtered = filtered[
        filtered["country_name"].str.lower().str.contains(q)
        | filtered["region"].str.lower().str.contains(q)
        | filtered["country_code"].str.lower().str.contains(q)
    ]
filtered = filtered[(filtered["price_krw"] >= price_range[0]) & (filtered["price_krw"] <= price_range[1])]
filtered = filtered.sort_values(sort_col, ascending=sort_asc)

if quick_filter == "Top 5 Cheapest":
    filtered = filtered.sort_values("price_krw", ascending=True).head(5)
elif quick_filter == "Top 5 Most Expensive":
    filtered = filtered.sort_values("price_krw", ascending=False).head(5)
elif quick_filter == "Europe Only":
    filtered = filtered[filtered["region"].str.lower().str.contains("europe")]
elif quick_filter == "Asia Only":
    filtered = filtered[filtered["region"].str.lower().str.contains("asia")]

if filtered.empty:
    st.warning("No countries match your filters.")
    st.stop()

ticker_parts = []
for fl, fc in FUEL_TYPES.items():
    f_prices = [r["price_krw"] for r in get_prices(fuel_type=fc) if 400 <= (r.get("price_krw") or 0) <= 6000]
    if f_prices:
        avg = sum(f_prices) / len(f_prices)
        ticker_parts.append(
            f'<div class="ticker-item"><span class="ticker-label">{fl}</span>'
            f'<span class="ticker-value">₩{avg:,.0f}</span>'
            f'<span class="ticker-delta">avg KRW/L</span></div>'
        )
st.markdown('<div class="ticker-strip">' + "".join(ticker_parts) + "</div>", unsafe_allow_html=True)

cheapest = filtered.loc[filtered["price_krw"].idxmin()]
priciest = filtered.loc[filtered["price_krw"].idxmax()]
avg_price = filtered["price_krw"].mean()
spread = priciest["price_krw"] - cheapest["price_krw"]

st.markdown(
    f'<div class="hero-card"><div class="hero-label">{fuel_label} — Filtered Average ({len(filtered)} countries)</div>'
    f'<div><span class="hero-price">₩{avg_price:,.0f}</span><span class="hero-unit">/ liter</span></div>'
    f'<div class="hero-sub">Lowest: <b>{cheapest["country_name"]}</b> ₩{cheapest["price_krw"]:,.0f} · '
    f'Highest: <b>{priciest["country_name"]}</b> ₩{priciest["price_krw"]:,.0f} · Spread: ₩{spread:,.0f}</div></div>',
    unsafe_allow_html=True,
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.markdown(f'<div class="kpi-card"><div class="kpi-label">Countries Shown</div><div class="kpi-value">{len(filtered)}</div><div class="kpi-sub">of {len(valid_all)} total</div></div>', unsafe_allow_html=True)
c2.markdown(f'<div class="kpi-card kpi-low"><div class="kpi-label">Lowest Price</div><div class="kpi-value">₩{cheapest["price_krw"]:,.0f}</div><div class="kpi-sub">{cheapest["country_name"]}</div></div>', unsafe_allow_html=True)
c3.markdown(f'<div class="kpi-card kpi-high"><div class="kpi-label">Highest Price</div><div class="kpi-value">₩{priciest["price_krw"]:,.0f}</div><div class="kpi-sub">{priciest["country_name"]}</div></div>', unsafe_allow_html=True)
c4.markdown(f'<div class="kpi-card"><div class="kpi-label">Average Price</div><div class="kpi-value">₩{avg_price:,.0f}</div><div class="kpi-sub">per liter</div></div>', unsafe_allow_html=True)
c5.markdown(f'<div class="kpi-card"><div class="kpi-label">Price Spread</div><div class="kpi-value">₩{spread:,.0f}</div><div class="kpi-sub">Max − Min</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

chart_col, table_col = st.columns([1, 1.35])
with chart_col:
    st.markdown("### 📊 Price Comparison (KRW/L)")
    chart_df = filtered.sort_values("price_krw")[["country_name", "price_krw"]].set_index("country_name")
    st.bar_chart(chart_df, height=420, color="#34d399")

with table_col:
    st.markdown(f"### 📋 Ranked Prices ({len(filtered)} countries)")
    display = filtered[["country_name", "price_krw", "currency", "unit", "region"]].copy()
    display.columns = ["Country", "Price (KRW)", "Local Currency", "Unit", "Region"]
    display = display.reset_index(drop=True)
    display.index = display.index + 1
    min_p, max_p = display["Price (KRW)"].min(), display["Price (KRW)"].max()

    def highlight_extremes(row):
        if row["Price (KRW)"] == min_p:
            return ["background-color: #064e3b; color: #a7f3d0; font-weight: 700"] * len(row)
        if row["Price (KRW)"] == max_p:
            return ["background-color: #7f1d1d; color: #fecaca; font-weight: 700"] * len(row)
        return [""] * len(row)

    st.dataframe(display.style.apply(highlight_extremes, axis=1).format({"Price (KRW)": "₩{:,.0f}"}),
                 use_container_width=True, height=420)

st.markdown("---")
st.markdown("### 🗺️ Gas Station Map (Click any marker for price)")
st.caption("Tiles: Esri Dark Gray (keyless) · Shows individual gas stations around each country center")

focus_country = st.selectbox(
    "Zoom to country (or view all countries)",
    ["All Countries"] + filtered["country_name"].tolist(),
    index=0,
)

if focus_country == "All Countries":
    center = [20.0, 10.0]
    zoom = 2
else:
    f_row = filtered[filtered["country_name"] == focus_country].iloc[0]
    cc = f_row["country_code"]
    center = list(COUNTRY_COORDS.get(cc, (20.0, 10.0)))
    zoom = 6

m = folium.Map(
    location=center,
    zoom_start=zoom,
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    attr="Tiles © Esri — Esri, DeLorme, NAVTEQ",
    prefer_canvas=True,
)

for _, row in filtered.sort_values("price_krw").iterrows():
    cc = row["country_code"]
    if cc not in COUNTRY_COORDS:
        continue
    stations = generate_stations_for_country(
        cc, row["country_name"], row["price_krw"], fuel_label, count=6
    )
    for stn in stations:
        color = "#34d399" if stn["price_krw"] <= row["price_krw"] * 0.97 else ("#f87171" if stn["price_krw"] >= row["price_krw"] * 1.05 else "#60a5fa")
        popup_html = (
            f"<div style='font-family:Segoe UI;min-width:200px'>"
            f"<h4 style='margin:0 0 4px;color:#111827'>{stn['name']}</h4>"
            f"<b style='font-size:16px;color:#059669'>₩{stn['price_krw']:,} / L</b><br>"
            f"<span style='color:#4b5563'>Fuel: {fuel_label}</span><br>"
            f"<span style='color:#4b5563'>Country: {stn['country_name']}</span>"
            f"</div>"
        )
        folium.CircleMarker(
            location=[stn["lat"], stn["lon"]],
            radius=6,
            color="#ffffff",
            weight=1,
            fill=True,
            fill_color=color,
            fill_opacity=0.9,
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{stn['name']} — ₩{stn['price_krw']:,}/L",
        ).add_to(m)

st_folium(m, width=None, height=520, use_container_width=True)

st.markdown("---")
st.markdown("### 🔎 Country Inspector")
selected = st.selectbox("Select a country to inspect", filtered["country_name"].tolist())
if selected:
    row = filtered[filtered["country_name"] == selected].iloc[0]
    rank_pos = filtered["price_krw"].rank(method="min")[filtered["country_name"] == selected].iloc[0]
    d1, d2, d3 = st.columns(3)
    d1.markdown(f'<div class="kpi-card"><div class="kpi-label">Country</div><div class="kpi-value">{row["country_name"]}</div><div class="kpi-sub">{row["country_code"]} · {row["region"]}</div></div>', unsafe_allow_html=True)
    d2.markdown(f'<div class="kpi-card"><div class="kpi-label">Price (KRW)</div><div class="kpi-value">₩{row["price_krw"]:,.0f}</div><div class="kpi-sub">per {row["unit"]} · local {row["currency"]}</div></div>', unsafe_allow_html=True)
    d3.markdown(f'<div class="kpi-card"><div class="kpi-label">Global Rank</div><div class="kpi-value">#{int(rank_pos)}</div><div class="kpi-sub">among {len(filtered)} filtered</div></div>', unsafe_allow_html=True)

st.markdown(
    f'<div class="footer">{ATTRIBUTION_TEXT} — <a href="{ATTRIBUTION_URL}" target="_blank">openvan.camp</a><br>'
    f'Prices converted EUR → KRW. Gas station markers generated around each country center using live regional prices.</div>',
    unsafe_allow_html=True,
)