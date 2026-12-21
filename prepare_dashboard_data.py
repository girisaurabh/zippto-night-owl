import os
import json
import pandas as pd

DATA_DIR = "data"
OUTPUT_DIR = "output"
DASH_DIR = "dashboard_data"
os.makedirs(DASH_DIR, exist_ok=True)

df = pd.read_csv(os.path.join(OUTPUT_DIR, "cleaned_delivered_orders.csv"))
stores = pd.read_csv(os.path.join(DATA_DIR, "stores.csv"))
with open(os.path.join(DATA_DIR, "cost_sheet.json")) as f:
    cost = json.load(f)

GM_RATE = cost["gross_margin_on_goods"]
PKG_COST = cost["packaging_cost_per_order"]
NIGHT_STORE_COST = cost["night_store_cost_per_store_per_night_inr"]

since = df[df["since_launch"] == True].copy()
since["net_revenue"] = GM_RATE * (since["gmv"] - since["discount"]) + since["delivery_fee"]
since["cm_before_store"] = since["net_revenue"] - since["rider_cost_per_order"] - PKG_COST
since["is_refunded"] = (since["refund_gmv"] < 0).astype(int)

# 1. Main aggregated summary for filters
agg = (
    since.groupby(["city", "time_band", "week_num", "experiment_group"], as_index=False)
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        refund_gmv=("refund_gmv", "sum"),
        cm_before_store=("cm_before_store", "sum"),
        on_time_orders=("on_time", "sum"),
        unique_customers=("customer_id", "nunique"),
        refunded_orders=("is_refunded", "sum"),
    )
)
agg.to_csv(os.path.join(DASH_DIR, "dashboard_agg.csv"), index=False)

# 2. Repeat rate summary by city & experiment group (night orders)
night = since[since["is_night"] == True]
cust_counts = night.groupby(["city", "experiment_group", "customer_id"]).size().reset_index(name="n_orders")
cust_counts["is_repeat"] = (cust_counts["n_orders"] >= 2).astype(int)
rep = (
    cust_counts.groupby(["city", "experiment_group"], as_index=False)
    .agg(night_customers=("customer_id", "count"), repeat_customers=("is_repeat", "sum"))
)
rep.to_csv(os.path.join(DASH_DIR, "repeat_summary.csv"), index=False)

# 3. Copy pre-computed M2 & M4 tables so GitHub has them
for fname in ["unit_economics_by_city.csv", "experiment_weekly.csv"]:
    src = os.path.join(OUTPUT_DIR, fname)
    if os.path.exists(src):
        pd.read_csv(src).to_csv(os.path.join(DASH_DIR, fname), index=False)

# 4. Metadata for fixed store costs
night_stores_by_city = stores[stores["night_enabled"] == True].groupby("city").size().to_dict()
meta = {
    "night_store_cost_per_store_per_night_inr": NIGHT_STORE_COST,
    "n_nights": int(since["date"].nunique()),
    "night_stores_by_city": night_stores_by_city,
}
with open(os.path.join(DASH_DIR, "meta.json"), "w") as f:
    json.dump(meta, f, indent=2)

print("Dashboard data ready in dashboard_data/")