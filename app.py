import json
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl Dashboard", layout="wide")

@st.cache_data
def load_data():
    agg = pd.read_csv("dashboard_data/dashboard_agg.csv")
    rep = pd.read_csv("dashboard_data/repeat_summary.csv")
    ue = pd.read_csv("dashboard_data/unit_economics_by_city.csv")
    exp_w = pd.read_csv("dashboard_data/experiment_weekly.csv")
    with open("dashboard_data/meta.json") as f:
        meta = json.load(f)
    return agg, rep, ue, exp_w, meta

agg, rep, ue, exp_w, meta = load_data()

st.title("Zippto Night Owl: Profitability & Experiment Dashboard")
st.caption("Post-launch analysis (28 Sep – 22 Nov 2026 IST, 56 nights, 16 night-enabled stores)")

# Sidebar filters
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(agg["city"].unique()), default=sorted(agg["city"].unique()))
bands = st.sidebar.multiselect("Time Band", sorted(agg["time_band"].unique()), default=sorted(agg["time_band"].unique()))
weeks = st.sidebar.multiselect("Week #", sorted(agg["week_num"].unique()), default=sorted(agg["week_num"].unique()))
groups = st.sidebar.multiselect("Experiment Group", sorted(agg["experiment_group"].unique()), default=sorted(agg["experiment_group"].unique()))

f_df = agg[
    agg["city"].isin(cities)
    & agg["time_band"].isin(bands)
    & agg["week_num"].isin(weeks)
    & agg["experiment_group"].isin(groups)
]

if f_df.empty:
    st.warning("No data matches the selected filters.")
    st.stop()

total_orders = int(f_df["orders"].sum())
total_gmv = float(f_df["gmv"].sum())
net_gmv = float(f_df["net_gmv"].sum())
aov = total_gmv / total_orders if total_orders else 0
on_time_pct = (f_df["on_time_orders"].sum() / total_orders * 100) if total_orders else 0
refund_pct = (abs(f_df["refund_gmv"].sum()) / total_gmv * 100) if total_gmv else 0

# Calculate CM/order including fixed night store cost proportional to selected nights & cities
cm_total = float(f_df["cm_before_store"].sum())
if "Night (00-04)" in bands:
    n_weeks_sel = len(weeks)
    store_cost_share = sum(meta["night_stores_by_city"].get(c, 0) for c in cities) * (n_weeks_sel * 7) * meta["night_store_cost_per_store_per_night_inr"]
    if len(groups) == 1:
        store_cost_share = store_cost_share / 2  # approximate split by group
    cm_total -= store_cost_share
cm_per_order = cm_total / total_orders if total_orders else 0

f_rep = rep[rep["city"].isin(cities) & rep["experiment_group"].isin(groups)]
night_repeat_pct = (f_rep["repeat_customers"].sum() / f_rep["night_customers"].sum() * 100) if f_rep["night_customers"].sum() else 0

# KPI Row
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Orders", f"{total_orders:,}")
c2.metric("Net GMV", f"₹{net_gmv/1e6:.2f}M")
c3.metric("AOV", f"₹{aov:,.0f}")
c4.metric("CM / Order", f"₹{cm_per_order:,.2f}")
c5.metric("On-Time %", f"{on_time_pct:.1f}%")
c6.metric("Night Repeat %", f"{night_repeat_pct:.1f}%")

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Weekly Orders Trend")
    weekly_orders = f_df.groupby(["week_num", "time_band"])["orders"].sum().unstack(fill_value=0)
    st.line_chart(weekly_orders)

with col_right:
    st.subheader("Net GMV by City")
    city_gmv = f_df.groupby("city")["net_gmv"].sum().sort_values(ascending=False)
    st.bar_chart(city_gmv)

st.divider()

col_ue, col_exp = st.columns(2)

with col_ue:
    st.subheader("M2: Night Unit Economics by City")
    st.dataframe(ue, use_container_width=True, hide_index=True)

with col_exp:
    st.subheader("M4: Free-Delivery Experiment Weekly Lift (%)")
    st.line_chart(exp_w.set_index("week_num")["lift_pct"])
    st.dataframe(exp_w.round(4), use_container_width=True, hide_index=True)