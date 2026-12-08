# Cart Abandonment Pattern Analysis - Kartly

**Where the checkout leaks, why, and what to fix first.**

A reproducible end-to-end analysis of 400,000 synthetic sessions (2025) using
Python, SQL (SQLite/MySQL) and Power BI. All numbers are generated from
`scripts/01_generate_data.py` with seed `20251206`.

> **Data caveat:** Kartly is a fictional Indian D2C store. The clickstream is
> synthetic and calibrated to public benchmarks (Baymard-style ~70% cart
> abandonment, mobile form friction, category/payment differences). It is not
> real company data. The method transfers; the effect sizes are calibration.

---

## 1. Executive summary

- **400,000 sessions -> 14,060 orders**, a **3.52%** conversion rate.
- **73.73% of carts abandon**, representing **INR 10.89 crore** of potential GMV.
- The largest volumetric drop is browse -> cart (**84.48%**), but it is mostly
  shopping intent and price comparison.
- The largest **fixable** leak is **checkout start -> shipping/address:
  33.76%**, and mobile is **37.04%** vs **28.92%** on desktop.
- Payment selection loses another **24.41%**; authorisation **6.53%**.
- The #1 recommendation is **guest checkout + address autofill + PIN-code
  lookup**: 10,141 reachable abandoners, ~2,028 incremental orders,
  **INR 47.8 lakh**, 6 person-weeks, **RICE 1,521**.
- The plan is testable: **886 sessions per variant, 42 days**, with payment
  success, AOV and return rate as guardrails.

---

## 2. Business context

Kartly sells across six categories - Fashion, Electronics, Beauty, Home &
Kitchen, Sports, Grocery - through Mobile (59.84%), Desktop (29.92%) and Tablet
(10.03%) traffic from organic, paid, social, email, direct and affiliate
channels.

The product team asked a focused question: **"Where in the checkout flow are
customers dropping off most, and what should we fix first?"** The analysis is
deliberately cut in two:

1. **Pre-checkout demand quality** - acquisition, assortment, price, intent.
2. **Inside-checkout product quality** - the steps the product team controls.

Conflating the two is the most common mistake in cart-abandonment analyses.

---

## 3. Data and method

### 3.1 The seven-step funnel

| Step | Event | Label |
|---:|---|---|
| 0 | `session_start` | Session start |
| 1 | `product_view` | Product view |
| 2 | `add_to_cart` | Add to cart |
| 3 | `checkout_start` | Checkout started |
| 4 | `shipping_details` | Shipping details completed |
| 5 | `payment_details` | Payment details completed |
| 6 | `order_placed` | Order placed |

`max_step` is derived from the event log and reconciled with order rows; it is
the authoritative funnel flag. The event-log reconciliation is an independent
audit and matches within **0.034%** (137 sessions, explained by dropped corrupt
timestamps).

### 3.2 Data quality

The ETL logs **24 checks**. Headline issues: 31,659 event-name variants
normalised, 5,031 duplicate event ids removed, 3,916 invalid prices repaired,
800 duplicate sessions removed, 837 missing devices imputed, 69,407 missing
survey reasons set to `not_specified`, 42 duplicate orders removed. Nothing is
silently dropped; `outputs/tables/data_quality_report.csv` is the audit trail.

### 3.3 Metrics

- Conversion = orders / sessions.
- Cart abandonment = (carts - orders) / carts.
- Checkout completion = orders / checkout starts.
- Step drop-off = 1 - (next step reached / current step reached).
- Revenue at risk = sum of cart value for abandoned carts.
- 95% Wilson intervals for every step conversion.
- RICE = reach x (impact/3) x confidence / effort_weeks, with
  **reason-aware reach**: single-cause fixes are weighted by the cited reason,
  step redesigns use the full step population.

---

## 4. Findings

### 4.1 The funnel: one huge drop, then a fixable leak

![Overall funnel](../outputs/plots/09_overall_funnel.png)

| Step | Reached | % of sessions | Step conversion | Drop-off |
|---|---:|---:|---:|---:|
| Session start | 400,000 | 100% | - | - |
| Product view | 344,969 | 86.24% | 86.24% | 13.76% |
| Add to cart | 53,523 | 13.38% | 15.52% | **84.48%** |
| Checkout started | 30,042 | 7.51% | 56.13% | 43.87% |
| Shipping details | 19,901 | 4.98% | 66.24% | **33.76%** |
| Payment details | 15,043 | 3.76% | 75.59% | 24.41% |
| Order placed | 14,060 | 3.52% | 93.47% | 6.53% |

The browse -> cart drop is 291,446 sessions. It is real, but it mixes intent,
price comparison and traffic quality. The **checkout** drops are smaller in
volume but far more actionable.

![Step drop-off](../outputs/plots/10_step_dropoff.png)

### 4.2 Device: the mobile gap is at the forms

![Device checkout conversion](../outputs/plots/11_device_checkout_conversion.png)

| Transition | Mobile | Desktop | Gap (pp) |
|---|---:|---:|---:|
| Product view | 85.77% | 87.04% | 1.28 |
| Add to cart | 14.36% | 17.72% | 3.36 |
| Checkout start | 52.63% | 61.25% | **8.61** |
| Shipping | 62.96% | 71.08% | **8.12** |
| Payment | 72.40% | 79.51% | 7.12 |
| Order | 93.47% | 93.38% | -0.09 |

Mobile is 60% of traffic and converts at **2.76% vs 4.98%**. The gap compounds
at checkout start and the address step, then closes at authorisation. This is a
form/UX problem, not a discovery problem.

![Drop-off heatmap](../outputs/plots/12_dropoff_heatmap.png)

### 4.3 Category: worst absolute vs widest relative gap

![Category mobile gap](../outputs/plots/13_mobile_gap_by_category.png)

| Category | Conversion | Mobile | Desktop | Mobile gap |
|---|---:|---:|---:|---:|
| Grocery | **5.49%** | 4.34% | 8.66% | **4.32 pp** |
| Beauty | 4.12% | 3.24% | 6.58% | 3.34 pp |
| Fashion | 3.58% | 2.84% | 5.75% | 2.91 pp |
| Home & Kitchen | 3.37% | 2.37% | 4.86% | 2.49 pp |
| Sports | 3.22% | 2.43% | 4.66% | 2.23 pp |
| Electronics | **2.44%** | 1.59% | 3.32% | 1.73 pp |

Electronics is the worst absolute category and has the worst mobile shipping
drop (46.80% vs 38.04%). Grocery has the widest relative mobile gap - it is a
desktop-strong category whose mobile form experience is underperforming.

### 4.4 Why they abandon: the reason mix changes by stage

![Reasons by step](../outputs/plots/14_reasons_by_step.png)

Reasons are exit-survey responses; `not_specified` is excluded from shares and
reported separately. **67.2%** of abandoners gave a specified reason
(259,466 of 385,940); 32.8% did not.

| Stage | Top specified reason | Share |
|---|---|---:|
| Before product view | Just browsing | 41.4% |
| Product page | Just browsing | 34.1% |
| Cart | Extra shipping costs too high | 29.9% |
| Shipping / address | Address form too long | 25.7% |
| Payment method | No preferred payment method | 27.0% |
| Payment authorization | Payment failed / OTP timeout | 44.4% |

At the address step, mobile and desktop fail for different reasons:

![Shipping reasons by device](../outputs/plots/15_shipping_reasons_device.png)

- Mobile: address form too long (30.2%), forced account creation (26.8%),
  delivery too slow (11.3%), extra shipping costs (11.0%).
- Desktop: delivery speed (23.9%) and extra shipping costs (14.1%) weigh more.

This is the evidence behind the #1 recommendation: **remove the account
requirement and shorten/auto-fill the address form**.

### 4.5 Payment: method-specific failures

![Payment success](../outputs/plots/16_payment_success.png)

| Method | Sessions | Orders | Success | Failure | Top failure |
|---|---:|---:|---:|---:|---|
| UPI | 6,263 | 6,134 | **97.94%** | 2.06% | Collect request expired |
| Card | 4,477 | 4,031 | 90.04% | 9.96% | OTP timeout (46.4% of card failures) |
| Wallet | 1,491 | 1,390 | 93.23% | 6.77% | Wallet server error |
| Netbanking | 1,468 | 1,236 | **84.20%** | 15.80% | Bank page timeout (45.3%) |
| COD | 1,344 | 1,269 | 94.42% | 5.58% | Pincode not serviceable |

Payment selection loses 24.41% of shipping completers; authorisation loses
6.53%. Card OTP timeout and netbanking page timeouts are the concrete technical
fixes.

### 4.6 Revenue at risk: cart dominates, shipping is the fixable share

![Revenue at risk](../outputs/plots/17_revenue_at_risk.png)

| Stage | Abandoned | Value at risk | Share | Cumulative |
|---|---:|---:|---:|---:|
| Cart | 23,481 | INR 66,453,081 | 61.01% | 61.01% |
| Shipping / address | 10,141 | INR 28,184,257 | 25.88% | **86.89%** |
| Payment method | 4,858 | INR 11,939,244 | 10.96% | 97.85% |
| Payment authorization | 983 | INR 2,339,311 | 2.15% | 100.00% |

The cart stage holds most of the money but is the least fixable. Shipping holds
26% and is highly fixable - the best value per engineering week.

### 4.7 Time of day and source: demand quality

![Time of day](../outputs/plots/18_time_of_day_checkout.png)

| Bucket | Conversion |
|---|---:|
| Night (00-05) | 1.09% |
| Morning (06-11) | **4.40%** |
| Afternoon (12-16) | 3.72% |
| Evening (17-20) | 3.44% |
| Late evening (21-23) | 2.13% |

Evening has the most traffic but not the best conversion. Social is 21.7% of
sessions at **2.07%** conversion (email 4.48%, direct 4.44%). The browse-to-cart
drop is partly a media-buying problem.

---

## 5. Recommendation and prioritisation

### 5.1 RICE ranking

| Rank | Initiative | Reach | Uplift | Effort | RICE | Expected revenue |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Guest checkout + address autofill + PIN lookup | 10,141 | 20% | 6 wk | **1,521.1** | INR 47.8 lakh |
| 2 | All-in price + shipping calculator | 7,010 | 10% | 3 wk | 1,090.4 | INR 16.5 lakh |
| 3 | UPI/card retry + alternate fallback | 5,841 | 18% | 4 wk | 827.5 | INR 24.8 lakh |
| 4 | Delivery-date transparency | 3,985 | 6% | 2 wk | 398.5 | INR 5.6 lakh |
| 5 | Mobile one-page checkout + speed budget | 5,747 | 10% | 8 wk | 287.3 | INR 13.6 lakh |

![Priority matrix](../outputs/plots/19_priority_matrix.png)

The ranking uses **reason-aware reach**. For single-cause fixes, reach is stage
abandoners x the cited reason's share of specified responses. Counting all cart
abandoners would make the price calculator #1 (reach 23,481, RICE 3,652), but
only 29.9% cited shipping cost; its weighted reach is 7,010. Step-level
redesigns (guest checkout, payment retry, mobile one-page) use the full step
population and carry lower uplift assumptions. That is the difference between a
defensible plan and a vanity one.

### 5.2 The #1 fix

**Guest checkout + address autofill + PIN-code lookup**

- Targets the biggest fixable leak: 10,141 abandoners at the address step.
- Mobile is 37.04% vs 28.92% desktop; mobile users cite form length (30.2%) and
  forced account (26.8%).
- 6 person-weeks, 90% confidence, RICE 1,521.
- Expected: +2,028 orders, **INR 4.78 M**, before any CRM recovery.
- Unblocks the mobile one-page checkout, which should land after it.

### 5.3 Parallel CRM play

An abandoned-cart email/WhatsApp/push sequence reaches 39,463 sessions, assumes
4% recovery (~1,579 orders / INR 3.72 M) and costs 2 weeks. It is **not** a
substitute for fixing the checkout - it recovers a small share of the same
leak - so it is owned by Growth/CRM, not the checkout squad.

---

## 6. Experiment design

| Item | Guest checkout | Payment retry |
|---|---|---|
| Baseline | 62.96% shipping completion | 70.65% payment success |
| MDE | +10% relative | +8% relative |
| Alpha / power | 0.05 / 0.80 | 0.05 / 0.80 |
| Sample / variant | 886 | 957 |
| Eligible / day | 42.5 | 54.5 |
| Duration | 42 days | 36 days |
| Guardrails | Payment success, AOV, return/cancel, page load | Fraud/chargeback, duplicates, latency |

Decision rule: ship if the primary metric lifts by at least the MDE with 95%
confidence and no guardrail degrades beyond its tolerance. Do not stop early on
a promising interim read.

---

## 7. Limitations and honesty

- **Synthetic data.** Calibrated, not observed. The methods transfer; the
  effect sizes do not.
- **Survey non-response.** 32.8% of abandoners gave no reason. The reason shares
  are within specified responses and the non-response rate is shown.
- **Revenue at risk is GMV, not profit.** No margin or cost-to-serve.
- **Uplifts are assumptions.** The experiment table is the control.
- **Attribution is session-level.** Cross-device journeys are not modelled.
- **The browse-to-cart drop is not owned by checkout.** It is partly media mix,
  price and assortment; assigning it to the product squad would be a category
  error.

---

## 8. Reproducibility

```bash
pip install -r requirements.txt
python scripts/01_generate_data.py
python scripts/02_clean_etl.py
python scripts/03_eda.py
python scripts/04_funnel_analytics.py
python scripts/06_load_to_db.py
python scripts/05_export_excel.py
python scripts/verify_project.py
```

Outputs: 19 charts, 24 analysis tables, 24 SQL result CSVs, a 17-sheet Excel
workbook and a SQLite database. The five-page Power BI report is committed as
`powerbi/cart_abandonment_dashboard.pbix`, with design notes in
`docs/05_bi_dashboards.md`.

---

## Appendix - headline KPI table

| KPI | Value |
|---|---:|
| Sessions | 400,000 |
| Unique visitors | 199,271 |
| Product views | 344,969 |
| Carts | 53,523 |
| Checkout starts | 30,042 |
| Shipping completed | 19,901 |
| Payment completed | 15,043 |
| Orders | 14,060 |
| Conversion | 3.52% |
| Cart abandonment | 73.73% |
| Checkout completion | 46.80% |
| AOV | INR 2,359.43 |
| Gross revenue | INR 33,173,646 |
| Net revenue | INR 31,817,495 |
| Abandoned cart value | INR 108,915,893 |
| Recoverable (15%) | INR 16,337,384 |
| Mobile conversion | 2.76% |
| Desktop conversion | 4.98% |
| Mobile share | 59.84% |
| Returning visitor share | 36.14% |
| Payment failure | 6.53% |
| Return/cancel rate | 4.25% |
| Biggest checkout drop | Shipping/address, 33.76% |
