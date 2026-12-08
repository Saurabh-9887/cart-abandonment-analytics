# 02 - Data Generation, ETL & Python

This project has two data scripts before the analysis: a generator and a
cleaner. Both are deterministic and both are part of the portfolio - the ETL is
where most real analyst time goes, so it is deliberately messy.

---

## 1. `scripts/01_generate_data.py` - the synthetic clickstream

**Seed:** `20251206` (every run reproduces every number in the project).
**Volume:** 400,000 sessions, 120 products, 6 categories, 6 traffic sources,
12 months of 2025, INR currency.

### The generator model

Each session draws:

1. **A date/hour** - weekday and month weights, an October festive bump, a
   device-specific hour distribution (mobile peaks 20:00-23:00, desktop peaks
   in office hours).
2. **Device, source, city, category** - category has device multipliers, e.g.
   Electronics skews desktop (1.55x) and Fashion skews mobile (1.25x).
3. **A funnel path** using conditional probabilities:

```python
p_view     = .93  * device/visitor/category/source/hour/month multipliers
p_cart     = .12  * ...          # given a product view
p_checkout = .52  * ...          # given a cart
p_ship     = .79  * ...          # given checkout start
p_pay      = .84  * ...          # given shipping details
p_order    = .95  * payment_method_multiplier
```

The multipliers are where the business texture lives: mobile is worse at forms
and payment, Electronics is worse at checkout (price comparison), Social traffic
is high-volume/low-intent, late-night hours have lower intent, and netbanking /
card are more likely to fail authorisation.

4. **An exit reason** conditional on the abandonment stage, with device
   multipliers (`Address form too long` and `Forced account creation` are
   heavier on mobile; `Delivery too slow` is heavier on desktop, and
   `Security / trust concerns` is heavier on desktop at the payment step). About one-third of abandoners are set to `not_specified` to model
   survey non-response.
5. **Events** - 1-5 product views per viewing session, plus one event per
   reached step. Raw data is intentionally dirty:
   - 0.2% duplicate sessions and duplicate event ids
   - event-name variants (`Add To Cart`, `addtocart`, `cart_add`)
   - 0.2% corrupted `step_index`
   - ~0.03% invalid timestamps
   - missing device labels, negative/missing prices, missing survey reasons

### Why synthetic?

Real clickstreams are proprietary. A synthetic generator calibrated to public
benchmarks (Baymard's ~70% cart abandonment, common payment-failure patterns,
mobile form friction) gives a fully reproducible dataset with known ground
truth. The README and every report state this explicitly. **Do not present it
as real company data.**

### Outputs

`data/raw/products.csv`, `sessions_raw.csv`, `events_raw.csv`, `orders_raw.csv`.

---

## 2. `scripts/02_clean_etl.py` - cleaning and funnel derivation

The cleaner logs **24 checks** to `outputs/tables/data_quality_report.csv`.
The exact audit table (publication run) is:

| Table | Check | Rows | % | Action |
|---|---|---:|---:|---|
| products | duplicate product ids | 0 | 0.000 | removed duplicates |
| products | invalid prices repaired | 0 | 0.000 | replaced with median |
| events | event_name variants normalised | 31,659 | 2.507 | canonical event names |
| events | invalid event names dropped | 0 | 0.000 | dropped rows |
| events | raw step_index corrected | 2,055 | 0.163 | re-derived from event_name |
| events | invalid timestamps dropped | 385 | 0.030 | dropped rows |
| events | timestamps outside 2025 dropped | 0 | 0.000 | dropped rows |
| events | duplicate event_id removed | 5,031 | 0.398 | kept first |
| events | exact duplicate events removed | 0 | 0.000 | kept first |
| events | invalid prices repaired from catalog | 3,916 | 0.310 | negatives/missing replaced |
| events | product events missing product_id | 0 | 0.000 | kept; excluded from product joins |
| sessions | duplicate sessions removed | 800 | 0.200 | kept first |
| sessions | invalid session_start dropped | 0 | 0.000 | kept first |
| sessions | missing/invalid device imputed | 837 | 0.209 | set to Unknown |
| sessions | negative cart values repaired | 29 | 0.007 | rebuilt from events |
| sessions | missing exit-survey reasons | 69,407 | 17.317 | set to not_specified |
| sessions | cart values rebuilt from events | 29 | 0.007 | sum of add_to_cart values |
| orders | duplicate orders removed | 42 | 0.298 | kept first |
| orders | invalid order values repaired | 0 | 0.000 | replaced with median |
| orders | orders without a matching session | 0 | 0.000 | audited |
| sessions | conversions recovered from order rows | 4 | 0.001 | set max_step = 6 |
| sessions | order_placed sessions without order row | 0 | 0.000 | value imputed from cart |
| sessions | sessions with no surviving events | 11 | 0.003 | retained at step 0 |
| sessions | sessions reaching a step without its event | 37 | 0.009 | max_step authoritative |

Two rows deserve a sentence in an interview:

- **`missing exit-survey reasons` (17.3%)** - these are *missing values*, not
  "no reason". They are filled with `not_specified` and **excluded from reason
  shares**, so the shares are within specified responses and the non-response
  rate is reported alongside. The generator also marks ~18% of abandoners as
  genuine non-response, so the final `not_specified` share is 32.8%, not 17.3%.
- **`sessions reaching a step without its event` (37)** - a step flag can exist
  even when a corrupt event was dropped. `max_step` remains authoritative for
  the funnel; the event-log reconciliation reports the 137-session (0.034%)
  variance rather than hiding it.

### Funnel derivation

The key design decision: **the funnel is derived from events, then reconciled
with orders**, not read from a self-reported field.

```python
ev_agg = events.groupby("session_id").agg(
    max_step=("step_index", "max"),
    n_events=("event_id", "count"),
    last_event=("event_timestamp", "max"),
    cart_from_events=("line_value", "sum"),
)
sessions = sessions.merge(ev_agg, on="session_id", how="left")
sessions["max_step"] = sessions["max_step"].fillna(0).astype(int)
```

Then order rows repair edge cases:

```python
# a genuine order forces the session to step 6
sessions.loc[sessions["order_id"].isin(orders["order_id"]), "max_step"] = 6
```

`abandon_stage` is the *first* step not reached, mapped as:

```python
ABANDON_STAGE = {
    0: "Before product view", 1: "Product page", 2: "Cart",
    3: "Shipping / address form", 4: "Payment method",
    5: "Payment authorization", 6: "Purchased",
}
```

`revenue_at_risk` is cart value for abandoned carts, zero for converted
sessions. `order_status` only counts as realised revenue when Delivered or
Shipped. `duration_sec` is capped at 30 minutes to stop idle tabs skewing
averages.

### Pandas concepts demonstrated

`merge` with validation, `groupby.agg`, `pivot_table`, `fillna` with explicit
defaults, `np.where` / `np.select` for vectorised rules, `clip`, `to_datetime`
with `errors="coerce"`, `value_counts(normalize=True)`, categorical mapping via
dicts, and a small audit-function pattern:

```python
QUALITY = []
def q(table, check, affected, total, action):
    QUALITY.append({...})
```

That pattern is why the data-quality report is generated, not hand-written.

---

## 3. `scripts/03_eda.py` - eight overview charts

The EDA is deliberately separate from the funnel analysis so the story has a
"wide" phase and a "deep" phase.

| Chart | Question |
|---|---|
| `01_monthly_traffic_conversion.png` | Is the problem seasonal? (No - stable 3.0-3.9%) |
| `02_device_traffic_conversion.png` | Which device under-converts? (Mobile) |
| `03_category_conversion.png` | Which category under-converts? (Electronics 2.44%) |
| `04_source_conversion.png` | Which channel has low intent? (Social 2.07%) |
| `05_hourly_traffic_conversion.png` | When does traffic peak vs convert? (8-10 pm vs morning) |
| `06_day_of_week_conversion.png` | Weekday effects |
| `07_order_value_distribution.png` | AOV distribution and outliers |
| `08_order_value_by_category.png` | AOV differences by category |

Outputs also include `monthly_trend.csv`, `category_summary.csv`,
`source_summary.csv`, `hourly_traffic.csv`, `day_of_week.csv`,
`segment_summary.csv`, `order_value_by_category.csv`.

---

## 4. `scripts/04_funnel_analytics.py` - the core analysis

This is the analytical heart. It writes 11 charts (`09`-`19`) and every
business table in `outputs/tables/`:

1. `funnel_overall.csv` - reach, step conversion, drop-off, share of total drop.
2. `funnel_by_device.csv`, `funnel_by_category.csv`,
   `funnel_by_time_of_day.csv`, `funnel_by_source.csv`.
3. `dropoff_matrix_step_device.csv` - step x device matrix for the heatmap.
4. `abandon_reasons.csv` and `abandon_reasons_by_device.csv` - reason shares
   within each stage, excluding `not_specified` from the denominator.
5. `lost_revenue_by_step.csv` - abandoned cart value by stage, with mobile share
   and top reason.
6. `payment_performance.csv` - success and failure by payment method.
7. `category_device_gap.csv` - mobile vs desktop conversion and shipping drop.
8. `fix_prioritization.csv` - RICE-ranked fixes with evidence.
9. `recovery_playbook.csv` - the parallel CRM/cart-recovery play.
10. `experiment_design.csv` - sample size and duration per test.
11. `kpi_snapshot.csv` - 27 headline metrics.

### Reason-aware reach (the subtle bit)

A naive RICE uses every abandoner at a stage as "reach". That overstates a fix
aimed at a specific reason. For **single-cause fixes**, the project weights reach
by the reason's share of **specified** responses:

```python
def reason_reach(ab, stage, reason):
    sub = ab[ab["abandon_stage"] == stage]
    specified = sub[sub["abandon_reason"] != "not_specified"]
    share = (specified["abandon_reason"] == reason).mean()
    return int(round(len(sub) * share))
```

That is why the price calculator's reach is 7,010 (29.85% of 23,481 cart
abandoners), not 23,481. It is the difference between an honest plan and a
vanity one. **Step-level redesigns** (guest checkout, payment retry, mobile
one-page) use the full step population instead, with lower uplift assumptions
(20%, 18%, 10%) to absorb the reasons they do not fix.

### RICE

```python
reach * (impact_score / 3) * (confidence_pct / 100) / effort_weeks
```

Impact is 1-3, confidence is 60-90%, effort is person-weeks. The output is in
`fix_prioritization.csv`, sorted descending, with priority 1-5.

### Charts

| Chart | Message |
|---|---|
| `09_overall_funnel.png` | Seven-step funnel, 400k -> 14k |
| `10_step_dropoff.png` | Two panels: pre-checkout vs inside-checkout drop |
| `11_device_checkout_conversion.png` | Mobile vs desktop conversion by step |
| `12_dropoff_heatmap.png` | Step x device drop-off matrix |
| `13_mobile_gap_by_category.png` | Category mobile gap (pp) |
| `14_reasons_by_step.png` | Reason mix by abandonment stage |
| `15_shipping_reasons_device.png` | Address-step reasons, mobile vs desktop |
| `16_payment_success.png` | Payment success by method |
| `17_revenue_at_risk.png` | Abandoned value by stage |
| `18_time_of_day_checkout.png` | Conversion by time bucket |
| `19_priority_matrix.png` | Effort vs expected revenue, bubble = reach |

---

## 5. Reproducibility

```bash
python scripts/01_generate_data.py
python scripts/02_clean_etl.py
python scripts/03_eda.py
python scripts/04_funnel_analytics.py
python scripts/06_load_to_db.py
python scripts/05_export_excel.py
python scripts/verify_project.py
```

`data/raw/` and `data/processed/` are gitignored because they are large and
regenerated deterministically. A 10,000-session / 50,000-event random sample is
committed in `data/samples/` so the data can be read on GitHub; rebuild it with
`python scripts/make_data_sample.py`. The seed is fixed, so a fresh clone
produces the same 400,000 sessions and the same headline numbers.

---

## 6. Likely ETL interview questions

**"Why keep 11 sessions with no events, and what is the 137 gap?"**
The 11 are real sessions that arrived; dropping them would understate the top
of the funnel. The event-log reconciliation's 137-session gap at step 0 is
those 11 plus 126 sessions whose `session_start` event was lost to duplicate or
timestamp cleaning. They sit at step 0, have no revenue, and the variance is
documented (0.034%) rather than hidden.

**"Why not drop the 37 sessions that reached a step without its event?"**
Because the session-level order/step data is more reliable than a single
corrupt event. Dropping them would bias the funnel downward. The event-log
reconciliation is the audit, not the source of truth.

**"Why fill missing reasons with `not_specified` instead of dropping?"**
Dropping would silently inflate reason shares. Keeping the row and excluding it
from the denominator preserves the non-response rate (32.8%) and makes the
assumption visible.

**"Why cap duration at 30 minutes?"**
Idle tabs create 8-hour "sessions" that are not shopping behaviour. The cap is a
documented modelling choice; it barely moves the 90-second average.

**"How do you know the funnel is monotonic?"**
The event-derived step flags are monotonic by construction (`max_step >= k`
implies all prior steps), and the audit counts any session whose event evidence
disagrees. The 37 exceptions are logged.
