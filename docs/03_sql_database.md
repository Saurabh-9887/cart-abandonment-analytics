# 03 - SQL Schema, Queries & Database

The project ships a portable SQL layer that runs unchanged on **SQLite 3.35+**
(default, zero install) and **MySQL 8** (production-style). `sql/01_schema.sql`
builds the tables and views, `sql/02_load_data.sql` is the MySQL bulk-load
reference, `sql/03_kpi_queries.sql` answers 12 business questions, and
`sql/04_advanced_queries.sql` contains 12 advanced queries. Every query writes a
CSV to `outputs/sql_results/`.

---

## 1. Why SQL is central, not decorative

The Python funnel computes the same KPIs. The SQL layer exists to prove:

- the numbers survive a **different execution engine** (reconciliation, not
  trust);
- the schema is **queryable by a BI tool or another analyst**;
- the heavy logic (funnel, reason shares, percentiles, Wilson intervals) is
  expressed in portable SQL, not hidden in a notebook.

The loader runs both query files and then asserts Python and SQL agree on
sessions, orders and cart abandonment.

---

## 2. Schema

Four tables, intentionally close to a star schema:

```
products_clean (120) 1 ─────< events_clean (1,257,347)
                              │
sessions_clean (400,000) 1 ───┘
      │ 1
      └────< orders_clean (14,060)
```

`products_clean` is the only dimension; `sessions_clean` is the session-grain
fact and also acts as the bridge to events and orders. At this scale a fully
normalised star schema is unnecessary; the views below do the semantic work.

### Key columns and indexes

| Table | Grain | Primary key | Notable indexes |
|---|---|---|---|
| `sessions_clean` | session | `session_id` | device, category, month, max_step, is_converted, abandon_stage, time_of_day, session_date |
| `events_clean` | event | `event_id` | session_id, step_index, event_name |
| `orders_clean` | order | `order_id` | session_id, device_type |
| `products_clean` | product | `product_id` | - |

`13` indexes exist in total. They matter for the 1.26M-row event table and for
BI filters on device/category/month.

### Eight business views

| View | What it exposes |
|---|---|
| `v_funnel` | Seven-step reach and step conversion from `max_step` |
| `v_checkout` | Checkout-only funnel (steps 3-6) |
| `v_abandoned` | Abandoned sessions with value, stage and reason |
| `v_payment` | Payment method, attempts, error, success flag |
| `v_daily` | Daily sessions, carts, orders, revenue, conversion |
| `v_category_device` | Category x device sessions and conversion |
| `v_reason_shares` | Reason share within stage, excluding `not_specified` |
| `v_step_device` | Step x device reach and drop-off |

A view gives a BI tool a safe, pre-joined surface - and gives an interviewer a
one-line answer to "how would a stakeholder query this?".

---

## 3. The 12 KPI queries (`03_kpi_queries.sql`)

| # | Output | Business question | Technique |
|---:|---|---|---|
| 1 | `kpi_01_executive_kpis.csv` | One-row executive snapshot | conditional aggregation |
| 2 | `kpi_02_funnel_overall.csv` | Seven-step funnel and drop-off | CTE + `LAG` |
| 3 | `kpi_03_funnel_by_device.csv` | Funnel by device | `GROUP BY` + window |
| 4 | `kpi_04_funnel_by_category.csv` | Funnel by category | window rank |
| 5 | `kpi_05_funnel_by_time_of_day.csv` | Funnel by time bucket | window rank |
| 6 | `kpi_06_checkout_by_device.csv` | Checkout-step conversion by device | conditional aggregation |
| 7 | `kpi_07_abandon_reasons.csv` | Reason shares by stage, non-response shown | `SUM() OVER` |
| 8 | `kpi_08_lost_revenue_by_step.csv` | Abandoned value by stage | filtered aggregate |
| 9 | `kpi_09_payment_performance.csv` | Success/failure by method | `GROUP BY` |
| 10 | `kpi_10_category_device_gap.csv` | Mobile vs desktop gap by category | self-join / pivot |
| 11 | `kpi_11_monthly_trend.csv` | Monthly sessions, orders, revenue, conversion | `GROUP BY` |
| 12 | `kpi_12_source_performance.csv` | Channel volume, conversion, AOV | `GROUP BY` |

### Example - the funnel with `LAG`

```sql
WITH funnel AS (
    SELECT 0 AS step_order, 'Session start' AS step_name, COUNT(*) AS sessions_reached
    FROM sessions_clean
    UNION ALL SELECT 1, 'Product view',     SUM(max_step >= 1) FROM sessions_clean
    UNION ALL SELECT 2, 'Add to cart',      SUM(max_step >= 2) FROM sessions_clean
    UNION ALL SELECT 3, 'Checkout started', SUM(max_step >= 3) FROM sessions_clean
    UNION ALL SELECT 4, 'Shipping details', SUM(max_step >= 4) FROM sessions_clean
    UNION ALL SELECT 5, 'Payment details',  SUM(max_step >= 5) FROM sessions_clean
    UNION ALL SELECT 6, 'Order placed',     SUM(max_step >= 6) FROM sessions_clean
)
SELECT step_order, step_name, sessions_reached,
       LAG(sessions_reached) OVER (ORDER BY step_order) AS previous_step,
       ROUND(100.0 * sessions_reached
             / LAG(sessions_reached) OVER (ORDER BY step_order), 2) AS pct_of_previous
FROM funnel;
```

`SUM(max_step >= 1)` works because a boolean is 1/0 in both SQLite and MySQL.
That is a deliberate portability choice.

---

## 4. The 12 advanced queries (`04_advanced_queries.sql`)

| # | Output | What it adds | Technique |
|---:|---|---|---|
| 1 | `adv_01_event_funnel_reconciliation.csv` | Rebuild funnel from events, compare to `max_step` | CTE union + variance test |
| 2 | `adv_02_step_conversion_ci.csv` | 95% Wilson CI per step | `SQRT`, algebraic CI |
| 3 | `adv_03_device_dropoff_rank.csv` | Rank devices at each checkout step | `RANK() OVER` |
| 4 | `adv_04_category_checkout_rank.csv` | Rank categories by checkout completion | `RANK()` + CTE |
| 5 | `adv_05_new_vs_returning_monthly.csv` | New vs returning conversion by month | conditional aggregation |
| 6 | `adv_06_day_hour_heatmap.csv` | Day x hour sessions, carts, conversion | `GROUP BY` |
| 7 | `adv_07_payment_failure_matrix.csv` | Method x error failures and share | `SUM() OVER (PARTITION BY)` |
| 8 | `adv_08_revenue_at_risk_pareto.csv` | Pareto of abandoned value | `SUM() OVER (ORDER BY)` |
| 9 | `adv_09_mobile_gap_decomposition.csv` | Mobile-desktop gap at each step | pivot + union |
| 10 | `adv_10_reason_lift_mobile.csv` | Which reasons over-index on mobile | share vs baseline |
| 11 | `adv_11_session_depth_distribution.csv` | Sessions and value by funnel depth | `GROUP BY` |
| 12 | `adv_12_prioritization_inputs.csv` | Reason-aware RICE inputs | CTE + `RANK()` |

### The Wilson interval (ADV 2)

Normal-approximation intervals break when conversion is near 0% or 100%. Wilson
stays inside [0, 1] and behaves at small n, which matters for the payment step:

```sql
ROUND(100.0 * (
    (p + 1.96*1.96/(2.0*n_prev)
     - 1.96*SQRT(p*(1-p)/n_prev + 1.96*1.96/(4.0*n_prev*n_prev)))
    / (1 + 1.96*1.96/n_prev)
), 2) AS ci_low_pct
```

Published intervals:

| Step | Conversion | 95% CI |
|---|---:|---|
| Product view | 86.24% | 86.14 - 86.35% |
| Add to cart | 15.52% | 15.39 - 15.64% |
| Checkout started | 56.13% | 55.71 - 56.55% |
| Shipping details | 66.24% | 65.71 - 66.78% |
| Payment details | 75.59% | 74.99 - 76.18% |
| Order placed | 93.47% | 93.06 - 93.85% |

The intervals do not overlap between shipping and payment, so the ranking of
the two biggest checkout leaks is statistically stable.

### The Pareto (ADV 8)

`SUM(share) OVER (ORDER BY value DESC)` gives the cumulative share. It shows
that the **Cart stage alone is 61.0%** of abandoned value, and cart + shipping
is **86.9%**. That is why the recommendation targets the address step, not the
small payment-authorisation tail.

### Reason-aware RICE (ADV 12)

The first version of this query counted every abandoner at a stage - which made
the price calculator look like the #1 fix. That is the classic "vanity reach"
error. The corrected query weights **single-cause fixes** (price calculator,
delivery transparency) by the reason's share of specified responses:

```sql
CAST(ROUND(t.abandoners * 1.0 * r.responses / NULLIF(t.specified, 0), 0) AS INTEGER)
```

It keeps **step-level redesigns** (guest checkout, payment retry, mobile
one-page) at the full step population, with lower uplift assumptions. It now
reproduces the Python table exactly: guest checkout 1,521, price calculator
1,090, payment retry 828.

---

## 5. Portable SQL notes (MySQL 8 vs SQLite)

| Concern | Handling |
|---|---|
| Boolean sums | `SUM(condition)` works in both |
| Integer division | Every ratio multiplies by `1.0` first |
| `NULL` denominators | `NULLIF(x, 0)` everywhere |
| `SQRT` / `POWER` | Available in SQLite 3.35+ builds with math functions; this repo's Python SQLite is 3.45.1 |
| Date functions | Not used in the shared queries; month is precomputed in the ETL |
| `FULL OUTER JOIN` | Avoided; `LEFT JOIN` + `COALESCE` instead |
| Identifier casing | snake_case everywhere |

The loader parses markers of the form
`-- => outputs/sql_results/<name>.csv` and executes each query up to its
semicolon. Adding a query is a three-line change: comment, marker, SQL.

---

## 6. The loader (`scripts/06_load_to_db.py`)

```bash
# default: SQLite
python scripts/06_load_to_db.py

# optional: MySQL 8
set CART_MYSQL_HOST=localhost
set CART_MYSQL_USER=root
set CART_MYSQL_PASSWORD=yourpass
set CART_MYSQL_DB=cart_abandonment
python scripts/06_load_to_db.py
```

What it does:

1. Drops/recreates the target database objects.
2. Applies `sql/01_schema.sql` (4 tables + 8 views).
3. Bulk-loads `products`, `sessions`, `orders`, `events` (1,671,527 rows).
4. Creates 13 indexes.
5. Runs `03_kpi_queries.sql` and `04_advanced_queries.sql`, writing 24 CSVs.
   (`sql/02_load_data.sql` mirrors steps 2-3 for MySQL CLI users; the loader
   does not call it because it bulk-loads through the driver.)
6. Runs integrity checks and fails loudly if they break.

Current integrity output:

```
sessions                 : 400,000
orders (session / orders) : 14,060 / 14,060
cart abandonment         : 73.73%
event/session funnel diff : 137 sessions (0.034%)
  cause: corrupt event timestamps dropped; max_step stays authoritative
all integrity checks passed
```

The check tolerates **<= 0.05%** event-log variance and asserts it explicitly,
rather than asserting perfect equality and hiding dropped corrupt events.

---

## 7. Query results worth memorising

| Result | Value |
|---|---|
| Checkout completion | 46.80% |
| Shipping/address drop | 33.76% |
| Mobile shipping drop | 37.04% |
| Desktop shipping drop | 28.92% |
| Payment-method drop | 24.41% |
| Authorisation drop | 6.53% |
| Cart share of abandoned value | 61.01% |
| Cart + shipping cumulative | 86.89% |
| UPI / Card / Netbanking success | 97.94% / 90.04% / 84.20% |
| Top card failure | OTP timeout (46.4% of card failures) |

---

## 8. SQL interview questions

**"Why not use a full star schema?"**
At 400k sessions and 1.26M events, a snowflaked model adds joins without adding
correctness. The session table is the fact; products is the only dimension that
needs reuse. The eight views provide the semantic layer a star schema would.

**"How do you compute a funnel in SQL?"**
Seven `SUM(CASE WHEN max_step >= k ...)` branches unioned into one row set, then
`LAG` for the previous step and a ratio. The event log is a second, independent
funnel used for reconciliation.

**"Why Wilson and not 1.96*sqrt(p(1-p)/n)?"**
The normal approximation produces bounds outside [0,1] for extreme rates and is
unreliable for small n. Wilson is the standard for conversion-rate intervals.

**"What is the most advanced query?"**
ADV 12: it joins stage totals to reason counts, applies reason weighting to
single-cause fixes and full-step reach to redesigns, then ranks by RICE with a
window function. It also encodes a business judgement (don't count people who
didn't cite the reason) that a junior query would miss.

**"How would you optimise this?"**
The event table is the only heavy scan; indexes on `session_id` and `step_index`
cover the funnel reconciliation. For a warehouse, materialise the session fact
and pre-aggregate the reason shares. In BigQuery/Snowflake, use `QUALIFY` for
the rank filters.
