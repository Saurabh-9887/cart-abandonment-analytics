# Cart Abandonment Analytics

This is a portfolio project about **Kartly**, a fictional Indian online store.
I used 400,000 synthetic shopping sessions to answer one question:

> Where do customers leave the checkout flow, and what should the product team
> fix first?

The short answer: the biggest drop is browsing to cart, but most of that is
normal shopping behaviour. The biggest **fixable** leak is the shipping/address
step, especially on mobile. My first recommendation is guest checkout with
address autofill and PIN-code lookup.

I built this because most funnel dashboards stop at *where* people leave. The
harder and more useful question is *which leak is worth fixing first*. That is
what the RICE section is for.

**A note on the data:** this is synthetic data. I generated it with a seeded
script and calibrated it to public benchmarks such as Baymard-style cart
abandonment, mobile form friction and payment failures. It is **not** real
Kartly or company data. The method and the way I made the recommendation are
the point. The effect sizes are assumptions to test.

---

## Start here

If you have two minutes, read the one-page summary:

- [One-page executive summary](report/executive_summary.md)
- [Full analysis with charts](report/insights_report.md)
- [Dashboard screenshots](powerbi/Screenshots)
- [Sample of the data](data/samples)
- [How the pipeline works](docs/02_etl_python.md)

---

## What I found

| Metric | Result |
|---|---|
| Sessions | 400,000 |
| Orders | 14,060 |
| Conversion rate | **3.52%** |
| Cart abandonment | **73.73%** |
| Average order value | INR 2,359 |
| Abandoned cart value | **INR 10.89 crore** |
| Biggest checkout drop | **Shipping/address, 33.76%** |
| Mobile vs desktop conversion | 2.76% vs 4.98% |

The browse-to-cart step has the largest drop: **84.48%** of product viewers do
not add anything to the cart. That is mostly intent and price comparison, not a
broken button. Once someone starts checkout, the picture changes:

- **Shipping/address** loses **33.76%** of checkout starters. On mobile it is
  **37.04%**, compared with **28.92%** on desktop.
- **Payment method** loses another **24.41%**.
- **Payment authorisation** loses **6.53%**. OTP timeouts are the largest single
  cause.

Mobile shoppers who leave at the address step blame the form (30.2%) and forced
account creation (26.8%). Desktop shoppers are more likely to mention delivery
speed (23.9%) and extra shipping costs (14.1%).

---

## What I recommend

I ranked five fixes with **RICE** (reach x impact x confidence / effort). For
single-cause fixes, reach comes from the number of people who cited that
reason, not everyone at the step. That keeps the estimate honest.

1. **Guest checkout + address autofill + PIN-code lookup**
   - 10,141 reachable abandoners
   - about 2,028 extra orders, or INR 47.8 lakh
   - 6 person-weeks, RICE **1,521**
2. **All-in price and shipping calculator before checkout**
   - INR 16.5 lakh, 3 weeks, RICE **1,090**
3. **One-tap UPI, card retry and alternate payment fallback**
   - INR 24.8 lakh, 4 weeks, RICE **828**

Delivery-date transparency (RICE 399) and a mobile one-page checkout (RICE 287)
come next. I would sequence the mobile redesign after guest checkout, because
guest checkout fixes the biggest reason first.

I also pre-registered the test: **886 sessions per variant for 42 days**, with
shipping-step completion as the primary metric and payment success, AOV,
returns and page load as guardrails.

The full reasoning is in [the insights report](report/insights_report.md) and
[the recommendation notes](docs/06_insights_recommendations.md).

---

## Dashboard

Built in Power BI Desktop. Five pages: Executive Overview, Checkout Funnel,
Segment Diagnosis, Why They Abandon, and Action Plan. The report reads the
cleaned session table plus the pre-aggregated CSV outputs, with DAX measures for
step reach, drop-off, the mobile gap and recoverable revenue. Design notes are
in [`docs/05_bi_dashboards.md`](docs/05_bi_dashboards.md).

**Open the dashboard:** [`powerbi/cart_abandonment_dashboard.pbix`](powerbi/cart_abandonment_dashboard.pbix)

GitHub will show a **Download** button for the PBIX. If you do not have Power BI
Desktop, the five screenshots below show every page.

![Executive Overview](powerbi/Screenshots/01-executive-overview.png)
![Checkout Funnel](powerbi/Screenshots/02-checkout-funnel.png)
![Segment Diagnosis](powerbi/Screenshots/03-segment-diagnosis.png)
![Why They Abandon](powerbi/Screenshots/04-why-they-abandon.png)
![Action Plan](powerbi/Screenshots/05-action-plan.png)

---

## How the project is built

I kept the pipeline in numbered scripts so it is easy to follow and rerun.

1. **Generate** a seeded clickstream with realistic device, category, time and
   payment behaviour.
2. **Clean** it and log every data-quality decision.
3. **Explore** the data with overview charts.
4. **Analyse the funnel**, segments, reasons, lost revenue and fix priorities.
5. **Load** the cleaned tables into SQLite and run 12 KPI queries plus 12
   advanced SQL queries.
6. **Export** a 17-sheet Excel workbook and build the Power BI report.

The same schema and queries run on MySQL 8 if you want a server instead of
SQLite.

---

## Run it yourself

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

pip install -r requirements.txt

python scripts/01_generate_data.py
python scripts/02_clean_etl.py
python scripts/03_eda.py
python scripts/04_funnel_analytics.py
python scripts/06_load_to_db.py
python scripts/05_export_excel.py
```

Then verify everything:

```bash
python scripts/verify_project.py
```

The full pipeline takes a few minutes. The SQLite database is about 350 MB and
is not committed. If you only want the fast checks:

```bash
python scripts/verify_project.py --skip-db
```

Current result: **50/50 checks passed** on the full run, **49/49** on the fast
path. The checks rebuild the database, compare SQL with Python and assert the
headline numbers.

One small integrity note: the event log and the session table differ by **137
sessions (0.034%)** because corrupt timestamps were dropped during cleaning.
The session table's `max_step` remains the source of truth for the funnel. The
check allows up to 0.05% variance and reports it rather than hiding it.

---

## What is in the repo

| Folder | What it contains |
|---|---|
| `data/samples/` | 10,000 sessions, 50,000 events, 5,000 orders and all 120 products, committed so the data can be read without running anything |
| `scripts/` | Data generation, cleaning, EDA, funnel analysis, Excel export, database load, verification |
| `sql/` | Schema, MySQL load reference, 12 KPI queries, 12 advanced queries |
| `outputs/` | 19 charts, 24 analysis tables, 24 SQL result CSVs, Excel workbook |
| `powerbi/` | The PBIX report, its five page screenshots and the report theme |
| `report/` | One-page summary and full analytical write-up |
| `docs/` | Detailed notes on ETL, SQL, statistics, BI and interview prep |
| `resume/` | Project blurb, resume bullets, LinkedIn post, interview notes |

The scripts generate 400,000 sessions and 1.26 million events. Those full CSVs
stay out of Git because `sessions_clean.csv` is 105 MB, over GitHub's 100 MB
file limit. The smaller random samples in `data/samples/` are committed instead,
and `python scripts/make_data_sample.py` rebuilds them from the full data. The
seed is fixed, so a fresh run reproduces the same numbers.

---

## What I would do differently with real data

The synthetic data lets me demonstrate the method, but it cannot tell me what a
real customer would do. With real checkout logs I would:

- validate the survey non-response rate and treat it as missing data, not as
  "no reason";
- test the 20% guest-checkout uplift in a real A/B test before promising
  revenue;
- check whether the mobile gap is caused by the form, page speed, or the
  customers that mobile traffic brings in;
- add session recordings or support tickets to explain the "other" reasons.

That is the difference between a dashboard and a decision. The dashboard shows
where the leak is. The experiment shows whether the fix works.

---

## What I learned

- The tallest bar is not always the most useful one. Browse-to-cart is huge, but
  it is mostly shopping intent. The address step is smaller and more fixable.
- "Mobile converts worse" is too broad to act on. The gap is concentrated in
  the address form and payment, which have different owners and different fixes.
- A simple estimate with a stated assumption is more useful than a precise
  number with no explanation. The 20% uplift is an assumption, not a promise.

---

## Terms used

- **Cart abandonment:** someone adds an item to the cart but does not order.
- **Funnel:** the steps from session start to order placed.
- **RICE:** reach x impact x confidence / effort. A way to rank fixes.
- **A/B test:** show the current checkout to one group and the changed checkout
  to another, then compare.
- **Lakh / crore:** Indian number units. 1 lakh = 100,000; 1 crore = 10,000,000.
  So INR 47.8 lakh is about INR 4.78 million, and INR 10.89 crore is about
  INR 108.9 million.

---

## Tools

Python (Pandas, NumPy, Matplotlib, Seaborn, openpyxl), SQL (SQLite and MySQL 8),
Power BI (data model, DAX, five-page report), and basic experiment statistics
(Wilson intervals, sample size, minimum detectable effect, guardrails).

---

## Licence

MIT. See [LICENSE](LICENSE). The synthetic data is generated by this repository
and carries the same licence.
