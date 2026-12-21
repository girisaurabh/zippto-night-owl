import os
import json
import pandas as pd

# Paths
DATA_DIR = "data"
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("Loading raw files...")
orders = pd.read_csv(os.path.join(DATA_DIR, "orders.csv"))
stores = pd.read_csv(os.path.join(DATA_DIR, "stores.csv"))
exp = pd.read_csv(os.path.join(DATA_DIR, "experiment_assignment.csv"))
rider_cost = pd.read_csv(os.path.join(DATA_DIR, "cost_rider_by_hour.csv"))

with open(os.path.join(DATA_DIR, "cost_sheet.json")) as f:
    cost_sheet = json.load(f)

raw_rows = len(orders)

# 1. Count raw UTC rows (ending with 'Z') & convert to IST
is_utc = orders["created_at"].astype(str).str.endswith("Z")
utc_raw_count = int(is_utc.sum())

ist_times = pd.Series(index=orders.index, dtype="datetime64[ns]")
ist_times[is_utc] = (
    pd.to_datetime(orders.loc[is_utc, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)
ist_times[~is_utc] = pd.to_datetime(orders.loc[~is_utc, "created_at"])
orders["created_at_ist"] = ist_times

# 2. Standardize city names
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
orders["city_raw"] = orders["city"]
orders["city"] = orders["city"].astype(str).str.strip().str.lower().map(city_map)
city_fixed_count = int((orders["city_raw"] != orders["city"]).sum())

# 3. Remove duplicate (order_id, status) rows
# Sorting by source_system keeps 'app' rows consistently where both exist
before_dedup = len(orders)
orders_dedup = (
    orders.sort_values(["order_id", "status", "source_system"])
    .drop_duplicates(subset=["order_id", "status"], keep="first")
    .copy()
)
dups_removed = before_dedup - len(orders_dedup)

# 4. Remove test orders
before_test = len(orders_dedup)
orders_clean = orders_dedup[orders_dedup["is_test"] == False].copy()
test_removed = before_test - len(orders_clean)

# 5. Separate DELIVERED and REFUNDED, link refunds by stripping '-R'
delivered = orders_clean[orders_clean["status"] == "DELIVERED"].copy()
refunded = orders_clean[orders_clean["status"] == "REFUNDED"].copy()
cancelled_count = int((orders_clean["status"] == "CANCELLED").sum())

refunded["base_order_id"] = refunded["order_id"].str.replace(r"-R$", "", regex=True)
refund_agg = (
    refunded.groupby("base_order_id")
    .agg(refund_gmv=("gmv", "sum"), refund_count=("order_id", "count"))
    .reset_index()
    .rename(columns={"base_order_id": "order_id"})
)

delivered = delivered.merge(refund_agg, on="order_id", how="left")
delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0.0)
delivered["refund_count"] = delivered["refund_count"].fillna(0).astype(int)
delivered["net_gmv"] = delivered["gmv"] + delivered["refund_gmv"]

# 6. Feature engineering for analysis & dashboard
delivered["hour"] = delivered["created_at_ist"].dt.hour
delivered["date"] = delivered["created_at_ist"].dt.date
delivered["is_night"] = delivered["hour"].between(0, 3)  # 00:00 - 03:59:59 IST
delivered["time_band"] = delivered["is_night"].map({True: "Night (00-04)", False: "Day (04-24)"})
delivered["on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]
delivered["week_num"] = ((delivered["created_at_ist"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
delivered["since_launch"] = delivered["created_at_ist"] >= pd.Timestamp("2026-09-28 00:00:00")

# Merge rider cost & experiment group
delivered = delivered.merge(rider_cost, on="hour", how="left")
delivered = delivered.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")

# Drop helper raw column before saving
delivered = delivered.drop(columns=["city_raw"])

# Save cleaned dataset
out_csv = os.path.join(OUTPUT_DIR, "cleaned_delivered_orders.csv")
delivered.to_csv(out_csv, index=False)

# Save M1 cleaning log
summary_lines = [
    "=== M1: DATA QUALITY & CLEANING LOG ===",
    f"Raw rows loaded: {raw_rows:,}",
    f"UTC timestamps converted to IST: {utc_raw_count:,}",
    f"City spellings standardized: {city_fixed_count:,}",
    f"Duplicate (order_id, status) rows removed: {dups_removed:,}",
    f"Test orders (is_test=True) removed: {test_removed:,}",
    f"Cancelled orders excluded from delivered base: {cancelled_count:,}",
    f"Refund rows linked (stripped '-R' suffix): {len(refunded):,}",
    f"Final cleaned DELIVERED orders (16 weeks): {len(delivered):,}",
    f"Delivered orders since launch (>= 2026-09-28 IST): {int(delivered['since_launch'].sum()):,}",
]
summary_text = "\n".join(summary_lines)
print("\n" + summary_text)

with open(os.path.join(OUTPUT_DIR, "cleaning_log.txt"), "w") as f:
    f.write(summary_text + "\n")