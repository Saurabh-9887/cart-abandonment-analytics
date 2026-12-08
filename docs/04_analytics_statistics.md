# 04 - Analytics, Statistics & Business Logic

This document explains how every number is defined, why the funnel is cut the
way it is, and how the recommendation and experiment are built.

---

## 1. KPI definitions

| KPI | Formula | Value |
|---|---|---:|
| Conversion rate | orders / sessions | 3.52% |
| Cart abandonment | (carts - orders) / carts | 73.73% |
| Checkout completion | orders / checkout starts | 46.80% |
| View-to-cart | carts / product views | 15.52% |
| Cart-to-checkout | checkout starts / carts | 56.13% |
| Checkout-to-shipping | shipping completed / checkout starts | 66.24% |
| Shipping-to-payment | payment completed / shipping completed | 75.59% |
| Payment-to-order | orders / payment completed | 93.47% |
| Average order value | gross revenue / orders | INR 2,359.43 |
| Abandoned cart value | sum of cart_value for abandoned carts | INR 108,915,893 |
| Recoverable revenue | 15% of abandoned cart value | INR 16,337,384 |
| Payment failure rate | failed payment-page sessions / payment-page sessions | 6.53% |
| Mobile penetration | mobile sessions / sessions | 59.84% |

**Cart abandonment** is defined at the cart stage: a session that added to cart
but did not order. It is not "all non-converting sessions" - 86% of sessions
never even add to cart.

---

## 2. Why the funnel is cut twice

The seven-step funnel has one enormous drop: product view -> cart, **84.48%**.
Reporting only that number answers "where is the biggest bar" but not "what
should we fix". The project therefore reports **two cuts**:

- **Pre-checkout (demand quality):** session -> view -> cart. This is where
  traffic quality, price and intent live. Social converts at 2.07%, email at
  4.48%; that is a media-mix problem, not a checkout-form problem.
- **Inside checkout (product quality):** checkout start -> shipping -> payment
  -> order. This is where the product team has direct control.

Checkout-only numbers:

| Transition | Reached | Next | Conversion | Drop-off |
|---|---:|---:|---:|---:|
| Checkout started -> shipping | 30,042 | 19,901 | 66.24% | **33.76%** |
| Shipping -> payment | 19,901 | 15,043 | 75.59% | 24.41% |
| Payment -> order | 15,043 | 14,060 | 93.47% | 6.53% |

**The address step is the single biggest fixable leak.** It is 33.76% of a much
smaller base than browse-to-cart, but it is unambiguously a product problem.

---

## 3. Segment diagnosis

### By device

| Device | Sessions | Orders | Conversion | Cart abandon | Shipping drop |
|---|---:|---:|---:|---:|---:|
| Mobile | 239,359 | 6,611 | 2.76% | 77.58% | 37.04% |
| Desktop | 119,667 | 5,965 | 4.98% | 67.68% | 28.92% |
| Tablet | 40,137 | 1,452 | 3.62% | 73.43% | 34.77% |

Mobile is 60% of traffic but converts at **2.76% vs 4.98%** - a **2.22 pp**
gap. The gap is not uniform: it is 1.28 pp at product view, 3.36 pp at add to
cart, **8.61 pp at checkout start**, **8.12 pp at shipping**, 7.12 pp at
payment and -0.09 pp at order. That decomposition is the evidence that mobile's
problem is **forms and checkout**, not browsing.

### By category

| Category | Sessions | Conversion | Mobile conversion | Desktop conversion | Mobile gap |
|---|---:|---:|---:|---:|---:|
| Grocery | 30,900 | **5.49%** | 4.34% | 8.66% | **4.32 pp** |
| Beauty | 67,947 | 4.12% | 3.24% | 6.58% | 3.34 pp |
| Fashion | 124,269 | 3.58% | 2.84% | 5.75% | 2.91 pp |
| Home & Kitchen | 53,516 | 3.37% | 2.37% | 4.86% | 2.49 pp |
| Sports | 38,859 | 3.22% | 2.43% | 4.66% | 2.23 pp |
| Electronics | 84,509 | **2.44%** | 1.59% | 3.32% | 1.73 pp |

Two different stories:

- **Electronics is the worst absolute category** (2.44%) and has the worst
  mobile shipping drop (46.80% vs 38.04% on desktop). High price, comparison
  shopping, and payment trust.
- **Grocery has the widest relative mobile gap** (4.32 pp). It converts well on
  desktop (8.66%) and poorly on mobile (4.34%) - the opposite of what a
  "mobile-first grocery" assumption would predict. This is a form/address
  problem, not an assortment problem.

### By time of day

| Bucket | Sessions | Conversion | Cart abandon |
|---|---:|---:|---:|
| Night (00-05) | 11,660 | **1.09%** | 88.0% |
| Morning (06-11) | 102,512 | **4.40%** | 69.5% |
| Afternoon (12-16) | 121,297 | 3.72% | 73.2% |
| Evening (17-20) | 107,000 | 3.44% | 74.4% |
| Late evening (21-23) | 57,531 | 2.13% | 81.1% |

Traffic peaks in the evening but **morning converts best**. Late-night traffic
has low intent and the worst add-to-cart conversion. This is a scheduling and
campaign-budget insight: shift paid spend toward morning/afternoon, or use
late-night for retargeting rather than conversion.

### By source

| Source | Sessions | Conversion | Cart abandon |
|---|---:|---:|---:|
| Email | 35,172 | **4.48%** | 70.62% |
| Direct | 60,074 | 4.44% | 70.44% |
| Organic Search | 107,246 | 3.91% | 72.14% |
| Paid Search | 83,561 | 3.56% | 73.95% |
| Affiliate | 27,093 | 3.14% | 74.99% |
| Social | 86,854 | **2.07%** | 80.60% |

Social is 21.7% of sessions but the worst converter. The browse-to-cart drop is
partly a **traffic-quality** problem, which is why it should not be assigned to
the checkout squad.

---

## 4. Abandonment reasons

Reasons are exit-survey responses. `not_specified` is excluded from shares and
reported separately: **259,466 of 385,940 abandoners gave a reason (67.2%)**;
126,474 (32.8%) did not. That non-response rate is shown, not buried.

Top specified reason per stage:

| Stage | Abandoners | Top reason | Share |
|---|---:|---|---:|
| Before product view | 55,031 | Just browsing | 41.4% |
| Product page | 291,446 | Just browsing | 34.1% |
| Cart | 23,481 | Extra shipping costs too high | 29.9% |
| Shipping / address | 10,141 | Address form too long | 25.7% |
| Payment method | 4,858 | No preferred payment method | 27.0% |
| Payment authorization | 983 | Payment failed / OTP timeout | 44.4% |

The **reason mix changes by stage**, which is the point of the analysis. "Just
browsing" dominates the top of the funnel; concrete friction dominates
checkout. That is why a single "reduce abandonment" initiative is the wrong
framing.

**Mobile vs desktop at the address step:**

| Reason | Mobile share | Desktop share |
|---|---:|---:|
| Address form too long | 30.2% | 18.3% |
| Forced account creation | 26.8% | 17.8% |
| Delivery too slow | 11.3% | 23.9% |
| Extra shipping costs | 11.0% | 14.1% |

Mobile shoppers cite **form length and forced accounts**; desktop shoppers cite
**delivery speed and shipping cost**. Same step, different fix.

---

## 5. Revenue at risk

For each abandoned session, `revenue_at_risk = cart_value`. It is **potential
GMV**, not profit, and it assumes no later recovery.

| Stage | Abandoned sessions | Value at risk | Share | Cumulative |
|---|---:|---:|---:|---:|
| Cart | 23,481 | INR 66,453,081 | 61.01% | 61.01% |
| Shipping / address | 10,141 | INR 28,184,257 | 25.88% | **86.89%** |
| Payment method | 4,858 | INR 11,939,244 | 10.96% | 97.85% |
| Payment authorization | 983 | INR 2,339,311 | 2.15% | 100.00% |
| **Total** | **39,463** | **INR 108,915,893** | 100% | |

Two readings:

- The **cart stage holds 61% of the money**, but much of it is price comparison
  and intent. The address step holds 25.9% and is highly fixable - the best
  value-per-effort target.
- The **payment authorisation tail is only 2.15% of value** despite being a
  visible failure. It matters for trust, but it is not the first priority by
  revenue.

The 15% recovery assumption (`INR 16.34 M`) is a **planning input**, not a
measured outcome. The CRM playbook in `recovery_playbook.csv` uses a separate
4% recovery assumption for email/WhatsApp/push.

---

## 6. Statistical reasoning

### Wilson confidence intervals

Each step's conversion has a 95% Wilson interval (see
`adv_02_step_conversion_ci.csv`). Key intervals:

- Shipping step: **66.24% (65.71-66.78%)**
- Payment step: **75.59% (74.99-76.18%)**
- Order step: **93.47% (93.06-93.85%)**

Because the shipping and payment intervals do not overlap, the claim "shipping
is a bigger leak than payment" is statistically stable, not a rounding artifact.

### Two-proportion sample size

The experiment table uses the pooled two-proportion formula:

```python
n = ((z_alpha * sqrt(2*p_bar*(1-p_bar))
      + z_beta * sqrt(p1*(1-p1) + p2*(1-p2))) ** 2) / (p2 - p1) ** 2
```

with `alpha=0.05` (two-sided), `power=0.80`, and the MDE expressed as a
**relative** lift.

| Experiment | Baseline | MDE | n / variant | Eligible / day | Days |
|---|---:|---:|---:|---:|---:|
| Guest checkout + address autofill | 62.96% | +10% rel | 886 | 42.5 | 42 |
| Payment retry + fallback | 70.65% | +8% rel | 957 | 54.5 | 36 |

Duration is `n / (eligible_per_day / 2)` because traffic splits 50/50 between
control and variant. The durations also cover at least one full business cycle,
so weekday/weekend mix is balanced.

### Why not test everything at once?

Five simultaneous experiments on the same checkout create interaction effects
and dilute power. The plan sequences the address fix first (it changes the
funnel base for payment), then price transparency, then payment retry. The
mobile one-page redesign is explicitly sequenced **after** guest checkout
because it would otherwise confound the two.

---

## 7. RICE prioritisation

```
RICE = reach * (impact / 3) * (confidence / 100) / effort_weeks
```

| Rank | Initiative | Reach | Impact | Confidence | Effort | RICE |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Guest checkout + address autofill + PIN lookup | 10,141 | 3 | 90% | 6 | **1,521.1** |
| 2 | All-in price + shipping calculator | 7,010 | 2 | 70% | 3 | 1,090.4 |
| 3 | UPI/card retry + alternate fallback | 5,841 | 2 | 85% | 4 | 827.5 |
| 4 | Delivery-date transparency | 3,985 | 1 | 60% | 2 | 398.5 |
| 5 | Mobile one-page checkout + speed budget | 5,747 | 2 | 60% | 8 | 287.3 |

### How reach is defined

Reach is not simply "everyone who abandoned the step". Counting all cart
abandoners gives the price calculator a reach of 23,481 and a RICE of 3,652,
which would make it #1 - but only 29.9% of cart abandoners cited shipping cost.
For fixes that target **one cited cause**, the project uses reason-weighted
reach:

```
reach = stage_abandoners * (reason_responses / specified_responses)
```

so the price calculator's reach is **7,010**, not 23,481. Delivery-date
transparency (3,985) is weighted the same way.

**Step redesigns** are treated differently. Guest checkout/address autofill,
payment retry and the mobile one-page flow target a whole step rather than a
single reason, so their reach is the full step population (10,141, 5,841 and
5,747). Their uplift assumptions are deliberately modest (20%, 18%, 10%) to
absorb the reasons the redesign does not fix.

This mixed rule is a judgement, and it is the most consequential one in the
project. Section 8 shows what happens to the decision if the guest-checkout
uplift is smaller than assumed.

### Expected impact

`expected_incremental_orders = reach * assumed_uplift_pct`,
`expected_incremental_revenue = orders * AOV`.

| Rank | Expected orders | Expected revenue |
|---:|---:|---:|
| 1 | 2,028 | INR 4,784,933 |
| 2 | 701 | INR 1,653,963 |
| 3 | 1,051 | INR 2,479,765 |
| 4 | 239 | INR 563,905 |
| 5 | 575 | INR 1,356,675 |

These are **assumption-driven forecasts**. The experiment design exists to
replace the assumption with a measured lift before a full rollout.

---

## 8. Sensitivity and robustness

| Assumption | If it is wrong | Effect on the decision |
|---|---|---|
| 20% address-step uplift | Real uplift 10% | Guest checkout still ranks top 3, but price calculator may overtake it |
| 15% recovery rate | Real 4% | Recoverable value falls to INR 4.36 M; CRM play remains a parallel, not a substitute |
| AOV holds for recovered orders | Recovered baskets are smaller | Revenue estimates are optimistic; order counts are unaffected |
| Survey reasons are representative | Non-responders differ | Reason-weighted reach shifts; the address step still leads on direct funnel evidence |
| Mobile gap is causal | Gap is device/income mix | The mobile redesign is over-valued; the test would reveal it |

The recommendation is robust to reasonable changes because the **funnel
evidence** (address step loses 33.76%, mobile 37.04%) does not depend on survey
responses. RICE is the prioritisation layer, not the proof.

---

## 9. Common analytical mistakes this project avoids

1. **Confusing volume with fixability.** Browse-to-cart is the biggest bar; the
   address step is the biggest fixable leak.
2. **Counting non-responders as "no reason".** `not_specified` is excluded from
   shares and its rate is reported.
3. **Vanity reach in RICE.** Reason-weighted reach prevents a broad fix from
   looking artificially cheap.
4. **Ignoring the base of a rate.** 33.76% of 30,042 is 10,141 people; 84.48%
   of 344,969 is 291,446. Both are true; they answer different questions.
5. **Treating synthetic calibration as discovery.** The reports state the data
   is synthetic and the uplifts are assumptions.
6. **Using the normal approximation for a 93% rate.** Wilson intervals are used.
7. **Comparing overlapping CIs as if they were different.** Only non-overlapping
   intervals are used for ranking claims.
