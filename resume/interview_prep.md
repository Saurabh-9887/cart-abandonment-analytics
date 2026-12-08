# Interview Prep - Cart Abandonment Analytics (project-specific)

The full 110-question drill is in `docs/07_interview_playbook.md`. This file is
the 20-minute warm-up.

---

## 1. The 30-second version

Kartly converts 3.52% and abandons 73.7% of carts, leaving INR 10.89 crore at
risk. Browse-to-cart is the biggest drop (84.5%) but mostly intent. Inside
checkout, the biggest fixable leak is the address step (33.8%; mobile 37.0% vs
desktop 28.9%). I ranked five fixes with reason-aware RICE; guest checkout +
address autofill wins (RICE 1,521, ~INR 47.8 lakh, 6 weeks). The plan is a
42-day A/B test with 886 sessions per variant.

## 2. The five numbers to write on the whiteboard

1. 400,000 sessions -> 14,060 orders = 3.52%.
2. 73.73% cart abandonment; INR 108.9 M at risk.
3. 33.76% address-step drop; 37.04% mobile vs 28.92% desktop.
4. 10,141 reachable; +2,028 orders; INR 4.78 M; RICE 1,521.
5. 886/variant, 42 days.

## 3. Questions you will definitely get

**"Why not fix the 84% browse-to-cart drop?"**
It is mostly intent: "just browsing" 34.1%, "price too high" 24.0%, social
traffic 2.07% conversion. The checkout squad cannot fix it. The address step is
smaller but fixable and measurable.

**"Why is the price calculator not #1?"**
Reason-weighted reach: 7,010 people cited shipping cost, not 23,481. Using all
cart abandoners would be vanity reach and would rank it #1 incorrectly.

**"Why guest checkout before a mobile redesign?"**
Reach 10,141 vs 5,747; 6 vs 8 weeks; 90% vs 60% confidence; and the one-page
flow depends on removing forced accounts first.

**"How do you know 33.76% isn't noise?"**
Wilson 95% CI for the shipping step is 65.71-66.78% conversion; payment is
74.99-76.18%. They do not overlap, so the ranking is stable.

**"What is the 137-session gap?"**
11 sessions have no events and 126 lost their start event to cleaning. It is
0.034% and is reported in `adv_01_event_funnel_reconciliation.csv`.

**"What is the riskiest assumption?"**
The 20% uplift. It is why the test exists. The funnel evidence does not depend
on it.

**"Is this real data?"**
No - synthetic, seeded and calibrated to public benchmarks. I say it in the
README, workbook and report.

**"How would you improve it?"**
Add experiment exposure and margin data; replace the synthetic generator with a
real event stream; add a survival/hazard model per step.

## 4. SQL you may be asked to write

Funnel:

```sql
WITH f AS (
  SELECT 0 step, COUNT(*) n FROM sessions_clean
  UNION ALL SELECT 1, SUM(max_step >= 1) FROM sessions_clean
  UNION ALL SELECT 2, SUM(max_step >= 2) FROM sessions_clean
  UNION ALL SELECT 3, SUM(max_step >= 3) FROM sessions_clean
  UNION ALL SELECT 4, SUM(max_step >= 4) FROM sessions_clean
  UNION ALL SELECT 5, SUM(max_step >= 5) FROM sessions_clean
  UNION ALL SELECT 6, SUM(max_step >= 6) FROM sessions_clean
)
SELECT step, n,
       LAG(n) OVER (ORDER BY step) prev,
       ROUND(100.0 * n / LAG(n) OVER (ORDER BY step), 2) pct
FROM f ORDER BY step;
```

Reason share:

```sql
SELECT abandon_stage, abandon_reason,
       COUNT(*) * 1.0
       / SUM(CASE WHEN abandon_reason <> 'not_specified' THEN COUNT(*) ELSE 0 END)
         OVER (PARTITION BY abandon_stage) AS share
FROM sessions_clean
WHERE is_converted = 0
GROUP BY abandon_stage, abandon_reason;
```

## 5. Behavioural answers

**"Tell me about a mistake."**
The first RICE SQL counted all stage abandoners and ranked the price calculator
#1. I compared it with the Python table, found the reach mismatch, rewrote the
query to weight by reason share, and the recommendation flipped to guest
checkout. Lesson: reach must match the reason, not the stage.

**"How do you handle disagreement?"**
Bring both numbers. "Yes, browse-to-cart is the biggest bar. Here is the
checkout step we control, and here is the incremental orders per engineering
week." Let the stakeholder see the trade-off rather than arguing about the
chart.

**"Why should we hire you?"**
I can take a messy event log, build a defensible funnel, find the fixable leak,
quantify it, and design the test - and I document the assumptions so the
decision survives scrutiny.

## 6. Questions to ask them

- What does your checkout instrumentation look like today?
- Who owns the address step - checkout, payments, or growth?
- How do you prioritise product experiments, and what is your current MDE?
- What does success look like in the first 90 days?

## 7. Final checks

- [ ] Can I say the pitch without notes?
- [ ] Can I defend the address step over browse-to-cart?
- [ ] Can I explain reason-aware reach?
- [ ] Can I write the funnel SQL?
- [ ] Can I state the synthetic caveat unprompted?
- [ ] Do I have three questions for them?
