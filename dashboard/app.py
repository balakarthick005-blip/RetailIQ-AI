"""RetailIQ Premium dashboard. Run from the existing project root."""
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from html import escape
import json
from urllib.request import urlopen

import altair as alt
import pandas as pd
import streamlit as st
from analytics import load_data, metrics, filter_sales

ROOT = Path(__file__).resolve().parents[1]
TEAL, NAVY, BLUE, AMBER, RED = "#087F73", "#152A43", "#5279C4", "#BD791C", "#C3444E"
PALETTE = [TEAL, BLUE, "#8B77C9", "#D6A35B", "#6BA7A7", "#A4B7D0", "#8A9AB0"]
STATUS = ["Available", "Low stock", "Out of stock"]
STATUS_COLORS = [TEAL, "#E5A93C", RED]

st.set_page_config(page_title="RetailIQ | Store intelligence", page_icon="◈", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
:root {--ink:#18243A;--muted:#61728A;--line:#E2E8F0;--teal:#087F73;}
.stApp {background:#F4F6FA;}
[data-testid="stHeader"] {background:rgba(244,246,250,.94);}
.block-container {max-width:1600px;padding:4.5rem 2.4rem 3rem;}
[data-testid="stSidebar"] {background:#EDF1F6;border-right:1px solid #DCE4EE;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:1rem;}
.ri-brand {display:flex;align-items:center;gap:12px;margin:0 0 22px;}
.ri-logo {display:grid;place-items:center;width:43px;height:43px;border-radius:13px;background:#142B45;color:#73E0C0;font-size:25px;font-weight:900;box-shadow:0 5px 12px #112c4720;}
.ri-brand strong {display:block;font-size:22px;letter-spacing:-1px;line-height:1.1;color:#152A43;}
.ri-brand small {font-size:12px;color:#64748B;}
.ri-hero {background:linear-gradient(115deg,#12263E 0%,#1A3650 63%,#145B5B 100%);color:white;border-radius:23px;padding:28px 30px;display:flex;justify-content:space-between;align-items:center;gap:24px;box-shadow:0 8px 25px #12263e15;}
.ri-hero h1 {color:white!important;font-size:clamp(26px,3vw,40px);font-weight:730;letter-spacing:-1.5px;line-height:1.12;margin:0;padding:0;}
.ri-hero p {color:#C4D5E3;font-size:14px;margin:9px 0 0;line-height:1.5;}
.ri-hero-right {min-width:200px;text-align:right;}
.ri-pill {display:inline-flex;align-items:center;gap:8px;padding:6px 11px;border:1px solid #FFFFFF38;background:#FFFFFF12;border-radius:99px;color:#E9F8F5;font-size:12px;font-weight:600;white-space:normal;}
.ri-dot {width:8px;height:8px;border-radius:50%;background:#75E2B8;flex-shrink:0;}.ri-dot.stale {background:#F1B65C;}
.ri-section {display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin:7px 0 2px;}
.ri-section h2 {font-size:19px;font-weight:720;margin:0;color:#18243A;letter-spacing:-.4px;}
.ri-section > span {font-size:12px;color:#64748B;text-align:right;}
.ri-kpis {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;}
.ri-kpi {background:#FFF;padding:17px 18px 15px;border:1px solid #DFE6EF;border-radius:16px;box-shadow:0 3px 10px #18243a06;min-width:0;}
.ri-kpi-line {display:flex;justify-content:space-between;align-items:center;gap:6px;min-height:30px;}
.ri-kpi-label {font-size:13px;font-weight:650;color:#5C6C82;line-height:1.35;}
.ri-kpi-icon {display:grid;place-items:center;min-width:32px;height:32px;background:#EAF7F4;color:#087F73;border-radius:10px;font-size:17px;font-weight:700;}
.ri-kpi-icon.blue {background:#EDF2FC;color:#5279C4;}.ri-kpi-icon.amber {background:#FFF2DA;color:#A15B00;}.ri-kpi-icon.red {background:#FCEAEC;color:#B73848;}
.ri-kpi-value {font-size:clamp(18px,2vw,32px);font-weight:740;letter-spacing:-1.1px;color:#18243A;line-height:1.25;margin:12px 0 8px;overflow-wrap:anywhere;font-variant-numeric:tabular-nums;}
.ri-kpi-value.long {font-size:clamp(17px,1.65vw,25px);letter-spacing:-.65px;}
.ri-kpi-value.amber {color:#A15B00;}.ri-kpi-value.red {color:#B73848;}
.ri-kpi-foot {font-size:11.5px;color:#67788E;min-height:17px;line-height:1.45;}
.ri-up {color:#087F73;font-weight:700;}.ri-down {color:#B73848;font-weight:700;}.ri-flat {color:#64748B;font-weight:650;}
.ri-alert {display:flex;align-items:center;gap:14px;margin-top:12px;background:#FFF7E8;border:1px solid #F1D7A0;border-radius:13px;padding:13px 16px;color:#79500A;}
.ri-alert.good {background:#EAF7F2;border-color:#CBEBDA;color:#17674E;}.ri-alert.neutral {background:#EDF2FA;border-color:#DCE6F4;color:#435C80;}
.ri-alert strong {font-size:13px;}.ri-alert span {font-size:12px;}.ri-alert-icon {font-weight:800;font-size:18px;flex-shrink:0;}
[data-testid="stVerticalBlockBorderWrapper"], div[class*="st-key-ri_panel_"] {background:#FFF;border:1px solid #DFE6EF!important;border-radius:17px!important;box-shadow:0 3px 12px #18243a06;}
[data-testid="stVerticalBlockBorderWrapper"] > div {padding:.25rem;}
h2,h3 {letter-spacing:-.45px!important;}
[data-testid="stHeading"] h3 {font-size:18px!important;color:#18243A;}
[data-testid="stCaptionContainer"] p {color:#64748B!important;font-size:12px;}
[data-testid="stMetric"] {background:#FFF;padding:12px 15px;border:1px solid #E2E8F0;border-radius:12px;}
[data-testid="stMetricValue"] {font-weight:720;letter-spacing:-.6px;}
.st-key-retailiq_navigation [role="radiogroup"] {padding:7px;background:#FFF;border-radius:14px;border:1px solid #DFE6EF;gap:9px;flex-wrap:wrap;}
.st-key-retailiq_navigation [role="radiogroup"] label {padding:9px 13px;border-radius:9px;margin:0!important;}
.st-key-retailiq_navigation [role="radiogroup"] label:has(input:checked) {background:#E6F4F0;color:#087F73;}
.stButton button,.stDownloadButton button {border-radius:10px;font-weight:600;}
[data-testid="stDataFrame"] {border:1px solid #E4EAF1;border-radius:11px;overflow:hidden;}
.ri-list {display:flex;flex-direction:column;gap:13px;margin:5px 0;}
.ri-list-row {display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px 12px;align-items:center;}
.ri-list-name {font-size:13px;color:#35465D;font-weight:600;overflow-wrap:anywhere;}.ri-list-val {font-size:12px;color:#18243A;font-weight:700;white-space:nowrap;}
.ri-track {grid-column:1/-1;background:#EEF2F7;height:6px;border-radius:99px;overflow:hidden;}.ri-fill {height:100%;border-radius:99px;}
.ri-ai-priority {font-size:12px;font-weight:700;display:inline-block;padding:5px 9px;border-radius:7px;margin:0 0 6px;background:#EDF2FC;color:#435C80;}.ri-ai-priority.high {color:#B73848;background:#FCEAEC;}.ri-ai-priority.medium {color:#8C5A12;background:#FFF2DA;}
.ri-footer {color:#64748B;font-size:11px;border-top:1px solid #DFE6EF;padding-top:15px;margin-top:20px;}
@media(max-width:1050px){.ri-kpis{grid-template-columns:repeat(2,minmax(0,1fr));}.ri-kpi-value{font-size:26px;}.block-container{padding-left:1.4rem;padding-right:1.4rem;}}
@media(max-width:580px){.block-container{padding:4.5rem .85rem 2rem;}.ri-hero{padding:20px;flex-direction:column;align-items:flex-start;gap:14px;}.ri-hero-right{text-align:left;}.ri-kpis{gap:8px;}.ri-kpi{padding:12px;}.ri-kpi-value{font-size:20px;letter-spacing:-.5px;}.ri-kpi-value.long{font-size:17px;letter-spacing:-.6px;}.ri-kpi-label{font-size:11px;}.ri-kpi-icon{min-width:24px;height:24px;font-size:12px;}.ri-section > span{display:none;}}
</style>
""", unsafe_allow_html=True)


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def money(amount):
    negative = amount < 0
    whole, fraction = f"{abs(amount):.2f}".split(".")
    grouped, rest = whole[-3:], whole[:-3]
    while rest:
        grouped = rest[-2:] + "," + grouped
        rest = rest[:-2]
    return ("−" if negative else "") + "₹" + grouped + "." + fraction


def section(title, note=""):
    html(f'<div class="ri-section"><h2>{escape(title)}</h2><span>{escape(note)}</span></div>')


def comparison(current, previous, points=False):
    if previous is None:
        return "Selected sales period"
    if points:
        diff = current - previous
        value = f"{diff:+.1f} pp"
    elif previous > 0:
        diff = (current - previous) / previous * 100
        value = f"{diff:+.1f}%"
    else:
        return "Prior period not comparable"
    state = "up" if diff > 0 else "down" if diff < 0 else "flat"
    return f'<span class="ri-{state}">{value}</span> vs prior period'


def kpi(label, value, icon, foot, tone="", value_tone=""):
    value_class = "long" if len(str(value)) >= 11 else ""
    return (f'<div class="ri-kpi"><div class="ri-kpi-line"><span class="ri-kpi-label">{escape(label)}</span>'
            f'<span aria-hidden="true" class="ri-kpi-icon {tone}">{escape(icon)}</span></div>'
            f'<div class="ri-kpi-value {value_tone} {value_class}">{escape(str(value))}</div><div class="ri-kpi-foot">{foot}</div></div>')


def kpis(cards):
    html('<div class="ri-kpis">' + ''.join(cards) + '</div>')


def file_signature(source):
    return tuple((p.stat().st_mtime_ns, p.stat().st_size) for p in
                 (ROOT / "data" / source / f"{name}.csv" for name in ("sales", "products", "inventory")))


@st.cache_data(show_spinner=False)
def cached_load(source, signature):
    return load_data(source)


@st.cache_data(ttl=60, show_spinner=False)
def get_ai_report(source):
    with urlopen(f"http://127.0.0.1:8001/report-with-ai?source={source}", timeout=15) as response:
        return json.load(response)


def styled(chart):
    return (chart.configure_view(strokeOpacity=0)
            .configure_axis(labelColor="#61728A", titleColor="#61728A", gridColor="#EBEFF5",
                            domain=False, tickColor="#DCE4EE", labelFontSize=11, titleFontSize=11)
            .configure_legend(labelColor="#61728A", titleColor="#61728A", labelFontSize=11)
            .configure(background="transparent"))


def show_chart(chart):
    st.altair_chart(styled(chart), use_container_width=True, theme=None)


def bar_chart(df, name, number, color=TEAL, height=300, currency=True):
    fmt = ",.2f" if currency else ",.0f"
    return alt.Chart(df).mark_bar(color=color, cornerRadiusEnd=5, height=19).encode(
        y=alt.Y(f"{name}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=180)),
        x=alt.X(f"{number}:Q", title="Revenue (₹)" if currency else "Unique bills", axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip(f"{name}:N", title="Name"), alt.Tooltip(f"{number}:Q", title="Revenue (₹)" if currency else "Bills", format=fmt)]
    ).properties(height=height)


def list_chart(series):
    if series.empty:
        st.info("No categories to display.")
        return
    maximum = max(float(series.abs().max()), 1)
    rows = []
    for idx, (name, amount) in enumerate(series.items()):
        width = min(100, max(0, abs(float(amount)) / maximum * 100))
        rows.append(f'<div class="ri-list-row"><span class="ri-list-name">{escape(str(name))}</span><span class="ri-list-val">{escape(money(amount))}</span><div class="ri-track"><div class="ri-fill" style="width:{width:.2f}%;background:{PALETTE[idx%len(PALETTE)] if amount >= 0 else RED}"></div></div></div>')
    html('<div class="ri-list">' + ''.join(rows) + '</div>')


def donut(df, category, value, domain, colors, title):
    base = alt.Chart(df).encode(theta=alt.Theta(f"{value}:Q", stack=True),
        color=alt.Color(f"{category}:N", scale=alt.Scale(domain=domain, range=colors), legend=alt.Legend(title=None, orient="bottom")),
        tooltip=[alt.Tooltip(f"{category}:N", title=title), alt.Tooltip(f"{value}:Q", title="Count", format=",.0f")])
    return base.mark_arc(innerRadius=69, outerRadius=110, cornerRadius=4, stroke="#FFFFFF", strokeWidth=2).properties(height=275)


with st.sidebar:
    html('<div class="ri-brand"><div class="ri-logo">◈</div><div><strong>RetailIQ</strong><small>Store intelligence</small></div></div>')
    st.caption("DATA CONNECTION")
    source = st.radio("Data source", ["processed", "raw"], index=0,
                      format_func=lambda s: "Oracle snapshot" if s == "processed" else "Original demo CSVs")
    if st.button("↻  Refresh data", use_container_width=True, type="primary"):
        st.cache_data.clear()
        st.rerun()
    st.caption("Synthetic demo data · snapshots, not live transactions.")

try:
    sales, stock = cached_load(source, file_signature(source))
except (OSError, ValueError, KeyError, TypeError) as exc:
    st.title("Store overview")
    st.error(f"Data temporarily unavailable: {exc}")
    st.info("Wait for extraction to finish, then refresh, or select Original demo CSVs.")
    st.stop()
if sales.empty or stock.empty:
    st.warning("Sales or inventory is empty.")
    st.stop()

latest = sales["sale_date"].max().date()
snapshot = stock["snapshot_date"].max().date()
oldest = sales["sale_date"].min().date()
yesterday = datetime.now(ZoneInfo("Asia/Kolkata")).date() - timedelta(days=1)
stale = min(latest, snapshot) < yesterday

with st.sidebar:
    st.divider()
    st.caption("REPORT FILTERS")
    period = st.selectbox("Sales period", ["All available dates", "Latest sales day", "Latest 7 days", "Latest 30 days", "Custom"])
    days = {"Latest sales day": 1, "Latest 7 days": 7, "Latest 30 days": 30}
    if period == "Custom":
        window = st.date_input("Date range", value=(oldest, latest), min_value=oldest, max_value=latest,
                               key=f"custom_{source}_{oldest}_{latest}")
    elif period in days:
        window = (max(oldest, latest-timedelta(days=days[period]-1)), latest)
    else:
        window = (oldest, latest)
    all_categories = sorted(set(sales["category"]) | set(stock["category"]))
    categories = st.multiselect("Product categories", all_categories, default=all_categories, key=f"categories_{source}")
    if len(categories) != len(all_categories):
        st.caption("Revenue and bills reflect selected products only.")
    st.divider()
    st.caption("SNAPSHOT DETAILS")
    st.write(f"Latest sales: **{latest:%d %b %Y}**")
    st.write(f"Inventory: **{snapshot:%d %b %Y}**")
    st.caption("All dates in India time (IST).")

if not isinstance(window, (list, tuple)) or len(window) != 2:
    st.info("Choose both dates.")
    st.stop()
start, end = window
filtered = filter_sales(sales, start, end, categories)
inv = stock[stock["category"].isin(categories)].copy()
m = metrics(filtered)
low = int((inv["status"] == "Low stock").sum())
out = int((inv["status"] == "Out of stock").sum())

span = (end - start).days + 1
prior_start, prior_end = start - timedelta(days=span), start - timedelta(days=1)
previous = None
if prior_start >= oldest and not filtered.empty:
    prior_sales = filter_sales(sales, prior_start, prior_end, categories)
    if not prior_sales.empty:
        previous = metrics(prior_sales)


def delta(key, points=False):
    return comparison(m[key], previous[key] if previous is not None else None, points)


source_name = "Oracle snapshot" if source == "processed" else "Original demo CSVs"
html(f'''<div class="ri-hero"><div><h1>Store overview</h1><p>{start:%d %b %Y} – {end:%d %b %Y} &nbsp;·&nbsp; {source_name} &nbsp;·&nbsp; {len(categories)} of {len(all_categories)} categories</p></div><div class="ri-hero-right"><div class="ri-pill"><span class="ri-dot {'stale' if stale else ''}"></span>{'Historical snapshot' if stale else 'Within freshness window'}</div><p>Inventory snapshot · {snapshot:%d %b %Y}</p></div></div>''')

section("Key performance indicators", "Selected sales period · inventory as of snapshot")
kpis([
    kpi("Net sales", money(m["revenue"]), "₹", delta("revenue")),
    kpi("Estimated gross profit", money(m["profit"]), "↗", delta("profit")),
    kpi("Unique bills", f'{m["bills"]:,}', "▤", delta("bills"), "blue"),
    kpi("Estimated gross margin", f'{m["margin"]:.1f}%', "%", delta("margin", True)),
    kpi("Average bill" if len(categories) == len(all_categories) else "Selected sales per bill", money(m["average_bill"]), "₹", delta("average_bill"), "blue"),
    kpi("Units sold", f'{m["units"]:,}', "▦", delta("units"), "blue"),
    kpi("Low-stock products", f"{low:,}", "!", f"Snapshot · {snapshot:%d %b}", "amber", "amber" if low else ""),
    kpi("Out-of-stock products", f"{out:,}", "×", f"Snapshot · {snapshot:%d %b}", "red", "red" if out else ""),
])
if low or out:
    html(f'<div class="ri-alert"><div class="ri-alert-icon">!</div><div><strong>Inventory needs attention</strong><br><span>{out} out of stock · {low} below reorder level. Open Inventory to review affected products.</span></div></div>')
elif inv.empty:
    html('<div class="ri-alert neutral"><div class="ri-alert-icon">–</div><div><strong>No inventory products selected</strong><br><span>Choose categories in the sidebar to see stock status.</span></div></div>')
else:
    html(f'<div class="ri-alert good"><div class="ri-alert-icon">✓</div><div><strong>Inventory is healthy in this snapshot</strong><br><span>All {len(inv)} selected products are above reorder level.</span></div></div>')
if previous is not None:
    st.caption(f"Comparison: {prior_start:%d %b %Y} – {prior_end:%d %b %Y}, same selected categories; based on available records. Margin change is in percentage points.")
st.caption("Gross profit uses catalog cost. Stock indicators always refer to the latest exported inventory snapshot, independently of the sales date range.")

page = st.radio("Dashboard section", ["Sales performance", "Inventory", "Payment methods", "AI insights"],
                horizontal=True, label_visibility="collapsed", key="retailiq_navigation")

if page == "Sales performance":
    if filtered.empty:
        st.info("No sales for selected filters.")
    else:
        l, r = st.columns([1.75, 1], gap="medium")
        with l:
            with st.container(border=True, key="ri_panel_1"):
                h, control = st.columns([2, 1.2])
                with h:
                    st.subheader("Revenue trend")
                    st.caption("Net sales over selected dates")
                with control:
                    grouping = st.radio("Group by", ["Daily", "Monthly"], horizontal=True, label_visibility="collapsed")
                trend = filtered.groupby("sale_date")["total_amount"].sum().reindex(pd.date_range(start, end))
                if grouping == "Monthly":
                    trend = trend.resample("MS").sum(min_count=1)
                frame = trend.rename("Revenue").rename_axis("Date").reset_index()
                # A segment per continuous observed run prevents bridging missing days.
                frame["segment"] = frame["Revenue"].isna().cumsum()
                observed = frame.dropna(subset=["Revenue"])
                x = alt.X("Date:T", title=None, axis=alt.Axis(format="%d %b" if grouping == "Daily" else "%b %Y", labelOverlap=True, tickCount=6))
                y = alt.Y("Revenue:Q", title="Net sales (₹)", axis=alt.Axis(format="~s"))
                tooltip = [alt.Tooltip("Date:T", title="Period", format="%d %b %Y" if grouping == "Daily" else "%b %Y"), alt.Tooltip("Revenue:Q", title="Net sales (₹)", format=",.2f")]
                base = alt.Chart(observed).encode(x=x, y=y, detail="segment:N", tooltip=tooltip)
                area = base.mark_area(opacity=.12, color=TEAL, line=False)
                line = base.mark_line(color=TEAL, strokeWidth=2.7, point=alt.OverlayMarkDef(size=25, filled=True))
                show_chart((area + line).properties(height=280))
                st.caption("Missing dates are not treated as zero. Monthly totals use available records.")
        with r:
            with st.container(border=True, key="ri_panel_2"):
                st.subheader("Category performance")
                st.caption("Top categories by net sales")
                cats = filtered.groupby("category")["total_amount"].sum().sort_values(ascending=False)
                list_chart(cats.head(7))
                if len(cats) > 7:
                    st.caption(f"Showing 7 of {len(cats)} categories. The product table includes all selected categories.")
        with st.container(border=True, key="ri_panel_3"):
            st.subheader("Top 10 products")
            st.caption("Ranked by net sales · hover for exact values")
            top = filtered.groupby("product_name")["total_amount"].sum().nlargest(10).rename("Revenue").rename_axis("Product").reset_index()
            show_chart(bar_chart(top, "Product", "Revenue", BLUE, height=max(160, len(top)*33)))
        summary = filtered.groupby(["product_id", "product_name", "category"], as_index=False).agg(
            units_sold=("quantity", "sum"), revenue=("total_amount", "sum"), gross_profit=("gross_profit", "sum")).sort_values("revenue", ascending=False)
        with st.container(border=True, key="ri_panel_4"):
            h, d = st.columns([3, 1])
            with h:
                st.subheader("Product performance")
                st.caption(f"{len(summary):,} products in the selected period")
            with d:
                st.download_button("↓ Export CSV", summary.to_csv(index=False).encode(), "product_performance.csv", "text/csv", use_container_width=True)
            query = st.text_input("Search products", placeholder="Search product, category or ID", key="product_search")
            view = summary
            if query.strip():
                mask = pd.Series(False, index=summary.index)
                for col in ("product_id", "product_name", "category"):
                    mask |= summary[col].astype(str).str.contains(query.strip(), case=False, regex=False, na=False)
                view = summary[mask]
            st.dataframe(view.round(2), hide_index=True, use_container_width=True,
                column_config={"product_id":"SKU", "product_name":"Product", "category":"Category", "units_sold":"Units sold", "revenue":st.column_config.NumberColumn("Net sales (₹)", format="%.2f"), "gross_profit":st.column_config.NumberColumn("Estimated profit (₹)", format="%.2f")})
            st.caption("CSV export includes all products matching the sidebar filters, not just the text search.")

elif page == "Inventory":
    section("Stock health", f"Snapshot: {snapshot:%d %b %Y}")
    counts = inv["status"].value_counts().reindex(STATUS, fill_value=0)
    a, b, c = st.columns(3)
    a.metric("Available", int(counts["Available"]))
    b.metric("Low stock", low)
    c.metric("Out of stock", out)
    l, r = st.columns([1, 1.15], gap="medium")
    with l:
        with st.container(border=True, key="ri_panel_5"):
            st.subheader("Stock distribution")
            if counts.sum():
                df = counts.rename("Products").rename_axis("Status").reset_index()
                show_chart(donut(df, "Status", "Products", STATUS, STATUS_COLORS, "Stock status"))
            else:
                st.info("No selected products.")
    with r:
        with st.container(border=True, key="ri_panel_6"):
            st.subheader("Reorder overview")
            st.caption("Products requiring attention in the selected categories")
            st.metric("Total stock exceptions", low + out)
            if len(inv):
                st.progress(float(min(1, max(0, counts["Available"] / len(inv)))), text=f"{counts['Available'] / len(inv):.1%} of selected products available")
            st.write("Prioritize out-of-stock products, then review those marked low stock.")
    with st.container(border=True, key="ri_panel_7"):
        st.subheader("Stock exceptions & detailed inventory")
        status = st.multiselect("Show stock statuses", ["Low stock", "Out of stock", "Available"], default=["Low stock", "Out of stock"])
        view = inv[inv["status"].isin(status)].sort_values(["current_stock", "product_name"])[["product_id", "product_name", "category", "current_stock", "reorder_level", "status"]]
        query = st.text_input("Search inventory", placeholder="Search product, category or SKU", key="stock_search")
        if query.strip():
            mask = pd.Series(False, index=view.index)
            for col in ("product_id", "product_name", "category"):
                mask |= view[col].astype(str).str.contains(query.strip(), case=False, regex=False, na=False)
            view = view[mask]
        if view.empty:
            st.info("No products match the selected stock statuses and search.")
        st.dataframe(view, hide_index=True, use_container_width=True, column_config={"product_id":"SKU", "product_name":"Product", "category":"Category", "current_stock":"Current stock", "reorder_level":"Reorder level", "status":"Stock status"})
        st.download_button("↓ Download stock report", view.to_csv(index=False).encode(), "stock_alerts.csv", "text/csv")

elif page == "Payment methods":
    section("Payment mix", "Selected sales period")
    if filtered.empty:
        st.info("No payments for the selected filters.")
    else:
        pay = filtered.groupby("payment_method").agg(bills=("bill_id", "nunique"), revenue=("total_amount", "sum")).sort_values("bills", ascending=False)
        df = pay.rename_axis("Method").reset_index()
        l, r = st.columns([1, 1.4], gap="medium")
        with l:
            with st.container(border=True, key="ri_panel_8"):
                st.subheader("Payment usage")
                if not pay.empty and pay["bills"].sum() > 0:
                    methods = df["Method"].tolist()
                    show_chart(donut(df, "Method", "bills", methods, [PALETTE[i % len(PALETTE)] for i in range(len(methods))], "Payment method"))
                else:
                    st.info("No payment methods available.")
        with r:
            with st.container(border=True, key="ri_panel_9"):
                st.subheader("Revenue by payment method")
                show_chart(bar_chart(df.rename(columns={"revenue":"Revenue"}), "Method", "Revenue", BLUE, height=max(200, len(df)*38)))
        with st.container(border=True, key="ri_panel_10"):
            st.subheader("Payment breakdown")
            st.dataframe(df.round(2), hide_index=True, use_container_width=True, column_config={"Method":"Payment method", "bills":"Unique bills", "revenue":st.column_config.NumberColumn("Net sales (₹)", format="%.2f")})
            st.caption("Bills are counted once per payment method; a bill using multiple methods may appear more than once. Revenue reflects selected products.")
            st.download_button("↓ Download payment report", pay.to_csv().encode(), "payment_report.csv", "text/csv")

else:
    section("AI recommendations", "Latest full-store report")
    st.caption("Independent of the current date and category filters. This view retrieves the existing report; it does not call Gemini directly.")
    try:
        with st.spinner("Retrieving latest AI report…"):
            combined = get_ai_report(source)
        st.caption(f"Report: {combined['report_date']} · Inventory: {combined['inventory_snapshot_date']}")
        if combined["data_stale"]:
            st.warning("Historical data. Refresh from a current source before operational use.")
        ai = combined["ai_report"]
        if ai is None:
            st.info("No matching AI report. Run the refresh script for Oracle data, or the CrewAI CLI with --source raw for original demo data.")
        else:
            with st.container(border=True, key="ri_panel_11"):
                st.subheader("Business summary")
                st.write(ai["summary"])
            order = {"high": 0, "medium": 1, "low": 2}
            for rec_index, rec in enumerate(sorted(ai["recommendations"], key=lambda rec: order.get(str(rec["priority"]).lower(), 3))):
                with st.container(border=True, key=f"ri_panel_rec_{rec_index}"):
                    priority = str(rec["priority"]).lower()
                    tone = priority if priority in order else ""
                    html(f'<div class="ri-ai-priority {tone}">{escape(priority.title())} priority</div>')
                    st.markdown("**Action**")
                    st.write(rec["action"])
                    st.caption("Why this matters")
                    st.write(rec["rationale"])
                    st.caption("Evidence: " + ", ".join(rec["evidence_ids"]))
            limitations = [x.replace("Manual export", "Snapshot-based export (not live)") for x in ai["limitations"]]
            with st.expander("Report limitations"):
                st.write("; ".join(limitations))
            st.download_button("↓ Download original AI report", json.dumps(ai, indent=2, ensure_ascii=False).encode(), "retailiq_ai_report.json", "application/json")
    except (OSError, ValueError, KeyError, TypeError):
        st.warning("AI service unavailable. Start FastAPI on port 8001; sales and inventory remain available.")

html('<div class="ri-footer">RetailIQ · Synthetic client demonstration · INR · India time · Snapshot-based reporting</div>')
