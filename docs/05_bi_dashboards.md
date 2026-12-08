# 05 - Power BI report

The report is the main BI deliverable: five pages that move a viewer from "how
healthy is the funnel?" to "what should we ship first?". I built it in Power BI
Desktop on Windows and committed the finished file as
`powerbi/cart_abandonment_dashboard.pbix`. If you do not have Desktop installed,
the five PNGs in `powerbi/Screenshots/` show every page.

| File | What it is |
|---|---|
| `powerbi/cart_abandonment_dashboard.pbix` | The five-page report |
| `powerbi/Screenshots/` | One screenshot per page, used in the README |
| `powerbi/theme.json` | Report theme (navy/orange) |
| `powerbi/theme_min.json` | Smaller fallback theme |

---

## 1. The pages

**Page 1 - Executive Overview.** Seven KPI cards (sessions, orders, conversion,
cart abandonment, checkout completion, AOV, abandoned value), the seven-step
funnel bar, and a monthly revenue/conversion combo. The headline measure is a
text measure, so it rewrites itself when a slicer changes.

**Page 2 - Checkout Funnel.** The checkout-only view: step reach, drop-off
percentage of the previous step, and a step x device matrix with conditional
formatting. This is the page that answers "where inside checkout do we lose
people?".

**Page 3 - Segment Diagnosis.** Category completion, a mobile-vs-desktop scatter
with a parity line, hour-of-day conversion, time bucket and traffic source. The
scatter is the important one: a category below the diagonal has a mobile
problem, a category near the origin has a demand problem.

**Page 4 - Why They Abandon.** Reason shares by stage, shipping reasons split by
device, payment method success rates, the failure matrix, and abandoned value by
stage. The `not_specified` share is shown on purpose, because a 32.8%
non-response rate changes how much weight the reason bars deserve.

**Page 5 - Action Plan.** The RICE table, an effort-vs-revenue scatter sized by
reach, and the pre-registered experiment design. The page ends with the
recommendation in plain language, not another chart.

---

## 2. Data model

```
Calendar (Date) 1 ---- * sessions_clean (Session Date)
products_clean 1 ---- * events_clean (product_id)
sessions_clean 1 ---- * events_clean (session_id)
sessions_clean 1 ---- 1 orders_clean (order_id)
```

Two layers of data:

1. **Fact and dimensions** for slicing - `sessions_clean` (400,000 rows),
   `orders_clean` (14,060), `products_clean` (120), and `events_clean` (1.26M,
   optional, only for product-level drill).
2. **Pre-aggregated tables** from `outputs/tables/` for ranked visuals -
   `funnel_overall`, `funnel_by_device`, `funnel_by_category`,
   `funnel_by_time_of_day`, `abandon_reasons`, `lost_revenue_by_step`,
   `payment_performance`, `category_device_gap`, `monthly_trend`,
   `fix_prioritization`, `experiment_design`.

The session grain keeps the KPI cards simple: `COUNTROWS(sessions_clean)` is
total sessions, and step reach is a `CALCULATE` over `max_step`. There is no
many-to-many relationship and no bidirectional filter in the model.

---

## 3. Measure logic

The funnel measures follow the same shape:

```dax
Total Sessions  = COUNTROWS(sessions_clean)
Carts           = CALCULATE([Total Sessions], sessions_clean[max_step] >= 2)
Checkout Starts = CALCULATE([Total Sessions], sessions_clean[max_step] >= 3)
Orders          = CALCULATE([Total Sessions], sessions_clean[is_converted] = 1)

Conversion %        = DIVIDE([Orders], [Total Sessions])
Shipping Drop-off % = 1 - DIVIDE([Shipping Done], [Checkout Starts])
```

`DIVIDE` is used instead of `/` throughout so a zero denominator returns blank
rather than an error.

Two measures needed more care:

- **Reason Share %** removes the reason filter from the denominator
  (`REMOVEFILTERS(sessions_clean[abandon_reason])`) and excludes
  `not_specified`. Without that, clicking a bar shows its share of all
  abandoners instead of its share of people who named a reason.
- **Recoverable Revenue** is `Abandoned Cart Value * 0.15`. The 15% is an
  assumption I state in the report and the README, not a measured result.

---

## 4. Design choices

- One accent colour (orange) on the current bottleneck. If every bar is
  highlighted, none of them is.
- Business-question titles ("Where do we lose the most people?") instead of
  field names.
- Base counts next to every rate, so a 4.4% conversion on a small segment is not
  read like a 4.4% on the whole store.
- Non-response and synthetic-data caveats visible in the report, not only in the
  README.
- Currency formatted as `INR #,##0`; rates as `0.0%`.
- Page navigation buttons and a reset-filters bookmark.

---

## 5. What I got wrong the first time

- Importing the theme did not restyle the visuals I had already formatted by
  hand. Power BI keeps explicit visual formatting over the theme, so the report
  looked half-themed until I reset the visuals and applied the palette again.
- My first version of the reason chart used all abandoners as the denominator,
  which made every reason look smaller than it was. The fix was the
  `REMOVEFILTERS` denominator above.
- I initially treated the browse-to-cart drop as the headline problem. It is the
  biggest bar, but it is mostly shopping intent. The address step is smaller and
  actually owned by the product team, which is why it leads the recommendation.

---

## 6. If this grew to 10M rows

Import mode would stop being comfortable. I would move the storage layer to a
warehouse (BigQuery or Snowflake), partition by month, keep only the session
grain in the model, and use aggregations for the ranked visuals. The measure
logic would not change; only where the data lives would.
