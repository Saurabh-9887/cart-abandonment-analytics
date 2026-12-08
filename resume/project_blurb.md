# Project Blurb - Cart Abandonment Analytics

## 60-second spoken version

> "I built a cart-abandonment analysis for a fictional Indian D2C store called
> Kartly. I generated 400,000 sessions across 2025 with a seeded clickstream,
> cleaned 1.26 million events, and analysed a seven-step funnel end to end in
> Python, SQL and Power BI. Kartly converts 3.52% and abandons 73.7% of carts,
> which is 10.9 crore of potential revenue. The biggest drop is browse-to-cart
> at 84%, but that is mostly intent. The biggest fixable leak is the
> shipping/address step at 33.8%, and mobile is 37% versus 29% on desktop. I
> ranked five fixes with RICE and guest checkout plus address autofill wins:
> 10,141 reachable people, about 2,000 incremental orders, 47.8 lakh, six
> weeks, RICE 1,521. I also designed the A/B test - 886 sessions per variant,
> 42 days - with guardrails. The data is synthetic and calibrated to public
> benchmarks; the method is what transfers."

## 150-word written version

Kartly is a fictional Indian D2C store. I built a reproducible 400,000-session
clickstream for 2025 and analysed a seven-step purchase funnel to answer where
customers drop off and what the product team should fix first. The analysis
uses Python for ETL and funnel analytics, portable SQL for 24 KPI/advanced
queries, and a five-page Power BI dashboard for stakeholders.

Kartly converts 3.52% and abandons 73.73% of carts, leaving INR 10.89 crore at
risk. Browse-to-cart is the largest drop (84.48%) but is mostly shopping intent.
Inside checkout, the biggest fixable leak is the shipping/address step (33.76%;
mobile 37.04% vs desktop 28.92%). I ranked five fixes with reason-aware RICE
and recommend guest checkout + address autofill + PIN lookup first: 10,141
reachable sessions, ~2,028 incremental orders, INR 47.8 lakh, six weeks, RICE
1,521 - validated by a pre-registered 42-day A/B test.

The data is synthetic and calibrated to public benchmarks. The pipeline,
analysis and decision framing are the transferable work.

## One-liner (LinkedIn headline / portfolio card)

Cart abandonment analytics on 400K sessions: Python + SQL + Power BI, a
33.8% address-step leak, and a RICE-ranked fix worth ~INR 47.8 lakh.

## What makes it different

- It separates **biggest drop** from **biggest fixable leak**.
- It uses **reason-aware reach**, not vanity reach, in RICE.
- It reconciles the event log against the session funnel and reports the
  0.034% variance instead of hiding it.
- It ships a **pre-registered experiment**, not just a recommendation.
- It states the **synthetic-data caveat** everywhere.

## Where to look

| Artifact | Path |
|---|---|
| Executive brief | `report/executive_summary.md` |
| Full analysis | `report/insights_report.md` |
| Study pack | `docs/00_INDEX.md` |
| Dashboard | `powerbi/cart_abandonment_dashboard.pbix` |
| Verification | `python scripts/verify_project.py` |
