# Master Interview Guide - Index & Study Plan

Everything an interviewer can ask about the **Cart Abandonment Pattern
Analysis** project, organised so that learning this folder means never being
stuck for an answer.

**Business question:** *Where in the checkout flow are customers dropping off
most, and what should the product team fix first?*

---

## The 16 golden numbers (memorise these first)

| # | Number | Meaning | Source (verify in) |
|---|---|---|---|
| 1 | 400,000 | Sessions analysed (12 months, 2025) | `outputs/tables/kpi_snapshot.csv` |
| 2 | 199,271 | Unique visitors | `outputs/tables/kpi_snapshot.csv` |
| 3 | 344,969 | Sessions that viewed a product (86.24%) | `outputs/tables/funnel_overall.csv` |
| 4 | 53,523 | Sessions that added to cart (13.38%) | `outputs/tables/funnel_overall.csv` |
| 5 | 30,042 | Checkout starts | `outputs/tables/funnel_overall.csv` |
| 6 | 19,901 | Shipping details completed | `outputs/tables/funnel_overall.csv` |
| 7 | 15,043 | Payment details completed | `outputs/tables/funnel_overall.csv` |
| 8 | 14,060 | Orders placed | `outputs/tables/kpi_snapshot.csv` |
| 9 | 3.52% | Overall session-to-order conversion | `outputs/tables/kpi_snapshot.csv` |
| 10 | 73.73% | Cart abandonment rate | `outputs/tables/kpi_snapshot.csv` |
| 11 | 46.80% | Checkout completion (orders / checkout starts) | `outputs/tables/kpi_snapshot.csv` |
| 12 | 33.76% | Shipping/address drop-off - **biggest checkout leak** | `outputs/tables/funnel_overall.csv` |
| 13 | 2.76% vs 4.98% | Mobile vs desktop conversion (2.22 pp gap) | `outputs/tables/kpi_snapshot.csv` |
| 14 | INR 108.9 M | Abandoned cart value (10.89 crore) | `outputs/tables/kpi_snapshot.csv` |
| 15 | INR 2,359 | Average order value | `outputs/tables/kpi_snapshot.csv` |
| 16 | 1,521 | RICE score of the #1 fix (guest checkout) | `outputs/tables/fix_prioritization.csv` |

Three supporting numbers worth carrying:

- **37.04% vs 28.92%** - mobile vs desktop shipping-step drop (8.1 pp gap).
- **2.44% vs 5.49%** - Electronics (worst category) vs Grocery (best).
- **97.94% vs 84.20%** - UPI vs netbanking payment success.

---

## The one-paragraph answer

> Kartly converts 3.52% of sessions and abandons 73.73% of carts. The largest
> *volumetric* drop is browse -> cart (84.48% of product viewers never add to
> cart), but that is mostly intent and price comparison, not a fixable product
> defect. Inside checkout, the biggest fixable leak is **checkout start ->
> shipping/address details, where 33.76% of checkout starters leave** - 37.04%
> on mobile vs 28.92% on desktop. Payment method selection loses another 24.41%,
> and payment authorisation 6.53%. The first fix should be **guest checkout +
> address autofill + PIN-code lookup**: it reaches 10,141 abandoners, has a
> 90% confidence assumption, costs ~6 person-weeks and scores RICE 1,521,
> ahead of price transparency (1,090) and payment retry (828).

---

## Study plan (2 hours)

| Time | Read | What you should be able to do |
|---|---|---|
| 0-10 min | `docs/01_project_story.md` | Tell the 60-second pitch and the data caveat |
| 10-30 min | `docs/02_etl_python.md` | Defend every cleaning decision and the funnel derivation |
| 30-55 min | `docs/03_sql_database.md` | Explain the schema, the 24 queries and two window-function queries |
| 55-75 min | `docs/04_analytics_statistics.md` | Derive funnel truth, Wilson CIs, RICE and experiment sizing |
| 75-95 min | `docs/05_bi_dashboards.md` | Walk through all five dashboard pages and the DAX |
| 95-110 min | `docs/06_insights_recommendations.md` | Give the recommendation and handle "why not X first?" |
| 110-120 min | `docs/07_interview_playbook.md` | Rapid-fire 100+ questions and the closing checklist |

---

## File map

```
cart-abandonment-analytics/
├── data/
│   └── samples/                 # committed 10k sessions / 50k events / 5k orders
├── scripts/
│   ├── 01_generate_data.py      # seeded synthetic clickstream -> data/raw/
│   ├── 02_clean_etl.py          # 24 logged cleaning checks -> data/processed/
│   ├── 03_eda.py                # 8 overview charts -> outputs/plots/
│   ├── 04_funnel_analytics.py   # 11 funnel charts + every business table
│   ├── 05_export_excel.py       # 17-sheet stakeholder workbook
│   ├── 06_load_to_db.py         # SQLite/MySQL load + 24 SQL queries
│   ├── make_data_sample.py      # rebuilds data/samples from the full data
│   └── verify_project.py        # one-command end-to-end proof
├── sql/
│   ├── 01_schema.sql            # 4 tables, 13 indexes, 8 business views
│   ├── 02_load_data.sql         # MySQL bulk-load reference
│   ├── 03_kpi_queries.sql       # 12 KPI/business questions
│   └── 04_advanced_queries.sql  # 12 advanced queries (CIs, windows, Pareto)
├── powerbi/
│   ├── cart_abandonment_dashboard.pbix  # the 5-page report
│   ├── Screenshots/             # one PNG per report page
│   └── theme.json               # report theme
├── outputs/
│   ├── plots/                   # 01-19 PNG charts
│   ├── tables/                  # analysis tables (CSV)
│   ├── sql_results/             # all 24 query outputs (CSV)
│   └── cart_abandonment_workbook.xlsx
├── report/
│   ├── executive_summary.md     # one-page decision brief
│   └── insights_report.md       # full analytical narrative
├── docs/                        # this study pack
└── resume/                      # bullets, post, interview prep
```

---

## Five questions that decide the interview

1. **"What is the biggest drop-off?"**
   Browse -> cart (84.48%), but it is largely intent, not a checkout bug. Inside
   checkout it is the address step (33.76%).
2. **"So which is it?"**
   Distinguish **volumetric size** from **fixability**. The product team owns
   checkout, so the address step wins - and it wins on RICE, not just on size.
3. **"Why guest checkout before mobile one-page checkout?"**
   Guest checkout reaches everyone at the address step (10,141) at 6 weeks and
   90% confidence; a one-page redesign reaches only mobile (5,747), costs 8
   weeks and depends on the guest-checkout change landing first.
4. **"How do you know these numbers are not noise?"**
   Every step has a Wilson 95% CI in `adv_02_step_conversion_ci.csv`; the
   address step's interval is 65.71-66.78%, far from the payment step's
   74.99-76.18%, so the ranking is stable.
5. **"What is synthetic here?"**
   Everything. The generator is calibrated to Baymard-style abandonment
   benchmarks and public payment-failure patterns. It is a methods portfolio,
   not evidence about a real company.

---

## What not to claim

- Do **not** say this is real Kartly/company data. It is synthetic and the
  README, workbook cover and reports say so.
- Do **not** say the fixes *will* produce the stated revenue. The uplift is an
  assumption; the experiment table exists to test it.
- Do **not** say "mobile is the problem" without the step evidence. Mobile is
  worse mainly at the address and payment steps, not at browse.
- Do **not** quote the naive SQL RICE table - the reason-aware reach is the
  authoritative version and it matches `fix_prioritization.csv`.
