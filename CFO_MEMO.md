# Zippto Night Owl — 1-Page CFO Memo & AI Judgment Note

**To:** Chief Financial Officer, Zippto  
**From:** Saurabh Giri, Data Analyst  
**Date:** December 21, 2026  
**Subject:** Zippto Night Owl (00:00–04:00 IST) — Keep, Optimize, and End Blanket Free Delivery  

---

## Recommendation
**Do not shut down Night Owl globally.** Instead, **end the blanket free-delivery waiver immediately**, **pause or consolidate low-density night stores in Hyderabad and Gurugram**, and **scale Bengaluru and Mumbai** to break even within 4–6 weeks.

## Three Core Evidence Points (28 Sep – 22 Nov 2026, Cleaned Data)
1. **Variable economics are healthy; fixed store costs cause the loss.**  
   Night orders lose **₹21.52/order** overall (vs. **₹97.17/order** for day orders), totaling **₹-6.32 lakh** across 29,343 night orders. However, *before* the ₹2,300/store/night fixed cost (16 stores × 56 nights = ₹20.61 lakh), every city generates **₹47.68–₹49.65/order** in positive margin. **Bengaluru (₹-1.77/order)** and **Mumbai (₹-9.41/order)** are already near break-even, while **Hyderabad (₹-52.14/order)** and **Gurugram (₹-50.65/order)** drive the majority of losses due to lower orders per store-night.
2. **Free delivery lift was largely a novelty effect.**  
   Overall, the free-delivery group placed **+14.85% more night orders** per assigned user (0.7467 vs. 0.6501; p = 1.66e-10). However, the weekly lift decayed sharply from **+36.57% in launch week (Week 9)** down to **+14.42% (Week 12)**, **+7.47% (Week 15)**, and **-0.02% by Week 16**—meaning we are subsidizing orders that won't sustain.
3. **Strong organic habit exists where delivery quality holds up.**  
   Night delivery accounts for **16.89%** of all post-launch orders with an **85.72% repeat rate** (7,687 / 8,968 customers ordering 2+ times) and **80.31% on-time delivery** (beating day's **66.58%**), despite a slightly higher refund rate (**2.72%** vs. **1.81%** day) and lower AOV (**₹475.08** vs. **₹575.30** day).

## Key Risks & Mitigations
* **Risk 1: Customer churn after removing free delivery.** *Mitigation:* Replace blanket free delivery with a minimum cart threshold (e.g., free delivery above ₹500–₹600) to push night AOV closer to day levels (₹575) and protect margin.
* **Risk 2: Cannibalization vs. incrementality.** *Mitigation:* Track whether reduced night coverage in Hyderabad/Gurugram shifts demand to 04:00–08:00 IST rather than losing customers entirely.
* **Risk 3: Experiment/data caveats.** *Mitigation:* Fixed store costs assume equal ₹2,300/night across all 56 nights; monitor store-level utilization weekly before reopening closed night stores.

---

## M7: AI Usage & Judgment Note
* **Where AI helped:** Built the initial Python cleaning pipeline (`clean_data.py`), vectorized unit economics and statistical t-test scripts (`analyze_questions.py`), aggregated dashboard data generator (`prepare_dashboard_data.py`), and Streamlit layout (`app.py`).
* **How I verified it:** Cross-checked row counts before and after every cleaning step (`340,249` raw → `316,981` delivered across 16 weeks), inspected city spelling mappings and UTC (`Z`) conversion samples manually, verified `orders_per_store_night` and fixed-cost math against `cost_sheet.json` (`16 × 56 × ₹2,300 = ₹2,060,800`), and tested every dashboard filter locally and on Streamlit Cloud.
* **Where AI got something wrong (and how I caught it):**
  1. **Refund joining bug:** The first cleaning pass tried joining `REFUNDED` rows to `DELIVERED` rows on exact `order_id`, returning a **0% match rate**. Checking sample `REFUNDED` rows revealed an appended **`-R`** suffix (e.g., `O0306630-R`). Stripping `-R` fixed matching to **100%**.
  2. **Syntax & environment issues:** AI generated a truncated triple-quoted f-string in `analyze_questions.py` causing a `SyntaxError`, which was fixed by splitting into clean concatenated strings. On Windows, running `streamlit run app.py` directly failed because `Scripts/` wasn't in `PATH`, fixed using `python -m streamlit run app.py`.