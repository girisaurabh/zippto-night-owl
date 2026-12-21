import os
import json
import pandas as pd
import numpy as np
from scipy import stats

DATA_DIR = "data"
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load cleaned delivered orders and dimensions
delivered = pd.read_csv(os.path.join(OUTPUT_DIR, "cleaned_delivered_orders.csv"))
delivered["created_at_ist"] = pd.to_datetime(delivered["created_at_ist"])
stores = pd.read_csv(os.path.join(DATA_DIR, "stores.csv"))
exp = pd.read_csv(os.path.join(DATA_DIR, "experiment_assignment.csv"))
raw_orders = pd.read_csv(os.path.join(DATA_DIR, "orders.csv"))

with open(os.path.join(DATA_DIR, "cost_sheet.json")) as f:
    cost_sheet = json.load(f)

GM_RATE = cost_sheet["gross_margin_on_goods"]          # 0.22
PKG_COST = cost_sheet["packaging_cost_per_order"]      # 7.0
NIGHT_STORE_COST = cost_sheet["night_store_cost_per_store_per_night_inr"]  # 2300.0

# --- Q10 & Q11 directly from raw data ---
q11_utc_rows = int(raw_orders["created_at"].astype(str).str.endswith("Z").sum())
q10_dups_removed = int(len(raw_orders) - len(raw_orders.drop_duplicates(subset=["order_id", "status"])))

# --- Q1: Delivered orders (all 16 weeks) ---
q1_delivered = len(delivered)

# Filter since launch (>= 28 Sep 2026, 00:00 IST)
since = delivered[delivered["since_launch"] == True].copy()
since["net_revenue"] = GM_RATE * (since["gmv"] - since["discount"]) + since["delivery_fee"]
since["cm_before_store"] = since["net_revenue"] - since["rider_cost_per_order"] - PKG_COST

# --- Q2: Net GMV by city since launch (ranked) ---
q2_city = since.groupby("city")["net_gmv"].sum().sort_values(ascending=False)

# --- Q3: Night order share (%) ---
n_total = len(since)
n_night = int(since["is_night"].sum())
q3_night_share = (n_night / n_total) * 100

# --- Q4: AOV (GMV) Night vs Day ---
q4_night_aov = since.loc[since["is_night"], "gmv"].mean()
q4_day_aov = since.loc[~since["is_night"], "gmv"].mean()

# --- Q5: On-time % Night vs Day ---
q5_night_ontime = since.loc[since["is_night"], "on_time"].mean() * 100
q5_day_ontime = since.loc[~since["is_night"], "on_time"].mean() * 100

# --- Q6 & M2: Contribution Margin per order ---
n_nights = since["date"].nunique()  # 56 nights
night_stores = stores[stores["night_enabled"] == True]
total_night_store_cost = len(night_stores) * n_nights * NIGHT_STORE_COST

night_df = since[since["is_night"]].copy()
q6_night_cm = (night_df["cm_before_store"].sum() - total_night_store_cost) / n_night
q6_day_cm = since.loc[~since["is_night"], "cm_before_store"].mean()

# --- Q7: Unit economics by city (night orders) ---
city_night_stores = night_stores.groupby("city").size().to_dict()
city_rows = []
for city, grp in night_df.groupby("city"):
    n_ord = len(grp)
    store_cost_city = city_night_stores[city] * n_nights * NIGHT_STORE_COST
    cm_before = grp["cm_before_store"].sum()
    cm_after = cm_before - store_cost_city
    city_rows.append({
        "city": city,
        "night_stores": city_night_stores[city],
        "night_orders": n_ord,
        "orders_per_store_night": round(n_ord / (city_night_stores[city] * n_nights), 2),
        "cm_before_store_per_order": round(cm_before / n_ord, 2),
        "store_cost_per_order": round(store_cost_city / n_ord, 2),
        "cm_per_order": round(cm_after / n_ord, 2),
        "total_cm_inr": round(cm_after, 2),
    })
city_ue = pd.DataFrame(city_rows).sort_values("cm_per_order")
city_ue.to_csv(os.path.join(OUTPUT_DIR, "unit_economics_by_city.csv"), index=False)

# --- Q8: Night repeat rate ---
night_cust_counts = night_df.groupby("customer_id").size()
q8_repeat_rate = (night_cust_counts >= 2).mean() * 100

# --- Q9: Refund rate (refunded GMV / GMV) ---
q9_night_refund = (abs(night_df["refund_gmv"].sum()) / night_df["gmv"].sum()) * 100
q9_day_refund = (abs(since.loc[~since["is_night"], "refund_gmv"].sum()) / since.loc[~since["is_night"], "gmv"].sum()) * 100

# --- Q12 & M4: Experiment analysis ---
assigned = exp["experiment_group"].value_counts().to_dict()
user_night = exp[["customer_id", "experiment_group"]].merge(
    night_df.groupby("customer_id").size().rename("night_orders").reset_index(),
    on="customer_id", how="left"
)
user_night["night_orders"] = user_night["night_orders"].fillna(0)
user_night["converted"] = (user_night["night_orders"] >= 1).astype(int)

free_u = user_night[user_night["experiment_group"] == "free_delivery"]
ctrl_u = user_night[user_night["experiment_group"] == "control"]

free_rate = free_u["night_orders"].mean()
ctrl_rate = ctrl_u["night_orders"].mean()
pct_lift = ((free_rate - ctrl_rate) / ctrl_rate) * 100

t_stat, p_val = stats.ttest_ind(free_u["night_orders"], ctrl_u["night_orders"], equal_var=False)
diff = free_rate - ctrl_rate
se = np.sqrt(free_u["night_orders"].var(ddof=1) / len(free_u) + ctrl_u["night_orders"].var(ddof=1) / len(ctrl_u))
ci_low, ci_high = diff - 1.96 * se, diff + 1.96 * se

# Novelty check: weekly night orders per assigned user
weekly_exp = (
    night_df.groupby(["week_num", "experiment_group"])
    .size()
    .unstack(fill_value=0)
    .reset_index()
)
weekly_exp["free_per_user"] = weekly_exp["free_delivery"] / assigned["free_delivery"]
weekly_exp["ctrl_per_user"] = weekly_exp["control"] / assigned["control"]
weekly_exp["lift_pct"] = ((weekly_exp["free_per_user"] - weekly_exp["ctrl_per_user"]) / weekly_exp["ctrl_per_user"]) * 100
weekly_exp.to_csv(os.path.join(OUTPUT_DIR, "experiment_weekly.csv"), index=False)

# --- Save answers.md ---
q2_str = ", ".join([f"{c}: ₹{v:,.2f}" for c, v in q2_city.items()])
city_table = city_ue.to_string(index=False)
weekly_table = weekly_exp.round(4).to_string(index=False)
BT = "`" * 3

md = (
    "# Zippto Night Owl — Answers to the 12 Business Questions\n\n"
    "All metrics computed on cleaned, delivered orders (`output/cleaned_delivered_orders.csv`) using IST timestamps.\n"
    f"**Since launch:** `created_at_ist >= 2026-09-28 00:00:00` ({n_nights} nights, 16 night-enabled stores).\n\n"
    "| # | Question | Answer |\n"
    "|---|---|---|\n"
    f"| 1 | Delivered orders after cleaning (all 16 weeks) | **{q1_delivered:,}** |\n"
    f"| 2 | Net GMV by city since launch (ranked) | {q2_str} |\n"
    f"| 3 | Night order share since launch (%) | **{q3_night_share:.2f}%** ({n_night:,} / {n_total:,}) |\n"
    f"| 4 | AOV (GMV) — Night vs Day | Night: **₹{q4_night_aov:,.2f}** \\| Day: **₹{q4_day_aov:,.2f}** |\n"
    f"| 5 | On-time % — Night vs Day | Night: **{q5_night_ontime:.2f}%** \\| Day: **{q5_day_ontime:.2f}%** |\n"
    f"| 6 | Contribution margin/order — Night vs Day | Night: **₹{q6_night_cm:,.2f}** \\| Day: **₹{q6_day_cm:,.2f}** |\n"
    f"| 7 | City with most negative CM per night order | **{city_ue.iloc[0]['city']} (₹{city_ue.iloc[0]['cm_per_order']:,.2f}/order)** |\n"
    f"| 8 | Night repeat rate (≥2 night orders) | **{q8_repeat_rate:.2f}%** ({int((night_cust_counts >= 2).sum()):,} / {len(night_cust_counts):,}) |\n"
    f"| 9 | Refund rate (refunded GMV / GMV) | Night: **{q9_night_refund:.2f}%** \\| Day: **{q9_day_refund:.2f}%** |\n"
    f"| 10 | Duplicate order rows removed | **{q10_dups_removed:,}** |\n"
    f"| 11 | Raw rows stamped in UTC | **{q11_utc_rows:,}** |\n"
    f"| 12 | Experiment: night orders/assigned user & lift | Free: **{free_rate:.4f}** \\| Control: **{ctrl_rate:.4f}** \\| Lift: **+{pct_lift:.2f}%** (95% CI: [{ci_low:.4f}, {ci_high:.4f}], p={p_val:.2e}) |\n\n"
    "## M2: Night Unit Economics by City\n"
    f"{BT}text\n{city_table}\n{BT}\n\n"
    "## M4: Weekly Experiment Trend (Novelty Check)\n"
    f"{BT}text\n{weekly_table}\n{BT}\n"
)

with open("answers.md", "w", encoding="utf-8") as f:
    f.write(md)

print("Saved: answers.md, output/unit_economics_by_city.csv, output/experiment_weekly.csv")
print("\n--- Quick Preview ---")
print(city_table)
print(f"\nExperiment Lift: +{pct_lift:.2f}% (t={t_stat:.2f}, p={p_val:.2e})")