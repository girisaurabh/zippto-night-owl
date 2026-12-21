# Zippto Night Owl — Answers to the 12 Business Questions

All metrics computed on cleaned, delivered orders (`output/cleaned_delivered_orders.csv`) using IST timestamps.
**Since launch:** `created_at_ist >= 2026-09-28 00:00:00` (56 nights, 16 night-enabled stores).

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | Bengaluru: ₹32,123,771.74, Mumbai: ₹29,164,027.49, Gurugram: ₹17,017,372.66, Hyderabad: ₹16,815,852.52 |
| 3 | Night order share since launch (%) | **16.89%** (29,343 / 173,726) |
| 4 | AOV (GMV) — Night vs Day | Night: **₹475.08** \| Day: **₹575.30** |
| 5 | On-time % — Night vs Day | Night: **80.31%** \| Day: **66.58%** |
| 6 | Contribution margin/order — Night vs Day | Night: **₹-21.52** \| Day: **₹97.17** |
| 7 | City with most negative CM per night order | **Hyderabad (₹-52.14/order)** |
| 8 | Night repeat rate (≥2 night orders) | **85.72%** (7,687 / 8,968) |
| 9 | Refund rate (refunded GMV / GMV) | Night: **2.72%** \| Day: **1.81%** |
| 10 | Duplicate order rows removed | **3,702** |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Experiment: night orders/assigned user & lift | Free: **0.7467** \| Control: **0.6501** \| Lift: **+14.85%** (95% CI: [0.0670, 0.1262], p=1.66e-10) |

## M2: Night Unit Economics by City
```text
     city  night_stores  night_orders  orders_per_store_night  cm_before_store_per_order  store_cost_per_order  cm_per_order  total_cm_inr
Hyderabad             4          5061                   22.59                      49.65                101.80        -52.14    -263896.17
 Gurugram             4          5239                   23.39                      47.68                 98.34        -50.65    -265379.95
   Mumbai             4          8973                   40.06                      48.01                 57.42         -9.41     -84421.58
Bengaluru             4         10070                   44.96                      49.39                 51.16         -1.77     -17815.72
```

## M4: Weekly Experiment Trend (Novelty Check)
```text
 week_num  control  free_delivery  free_per_user  ctrl_per_user  lift_pct
        9     1659           2287         0.1084         0.0794   36.5735
       10     1649           2117         0.1003         0.0789   27.1882
       11     1779           2012         0.0954         0.0851   12.0466
       12     1652           1908         0.0904         0.0790   14.4234
       13     1675           1863         0.0883         0.0801   10.1906
       14     1703           1934         0.0917         0.0815   12.5093
       15     1711           1856         0.0880         0.0819    7.4668
       16     1761           1777         0.0842         0.0843   -0.0289
```
