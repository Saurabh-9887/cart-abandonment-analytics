# LinkedIn Post - Cart Abandonment Analytics

## Post (copy-paste)

**73.7% of carts never convert. The biggest drop isn't where most teams look.**

I analysed 400,000 sessions and 1.26 million clickstream events for a fictional
Indian D2C store to answer one product question: *where do customers drop off,
and what should we fix first?*

The headline numbers:
-> 3.52% conversion
-> 73.73% cart abandonment
-> INR 10.89 crore sitting in abandoned carts

The largest drop is browse -> cart: 84.5% of product viewers never add to cart.
But that's mostly intent and price comparison - a marketing and merchandising
problem.

Inside checkout, the biggest **fixable** leak is the shipping/address step:
33.8% of checkout starters leave there. On mobile it's 37.0% vs 28.9% on
desktop. Mobile shoppers cite the address form (30.2%) and forced account
creation (26.8%).

So I ranked five fixes with RICE, using **reason-aware reach** - single-cause
fixes weighted by the reason shoppers actually cited, step redesigns measured
against the full step. The winner:

**Guest checkout + address autofill + PIN-code lookup**
- 10,141 reachable abandoners
- ~2,028 incremental orders / INR 47.8 lakh (planning assumption)
- 6 person-weeks
- RICE 1,521

Then all-in pricing (RICE 1,090) and payment retry (828). Each has a
pre-registered A/B test - 886 sessions per variant, 42 days - with payment
success, AOV and returns as guardrails.

Built with Python (Pandas), portable SQL (SQLite/MySQL: CTEs, window functions,
Wilson intervals, Pareto) and a 5-page Power BI dashboard.

The data is synthetic and calibrated to public benchmarks - the method is the
transferable part. Full repo + one-command verification in the comments.

What's the biggest checkout leak you've seen? I'd be curious whether the address
step shows up as consistently in real funnels.

#DataAnalytics #ProductAnalytics #SQL #PowerBI #Python #Ecommerce
#Experimentation #OpenToWork

---

## Shorter variant (for a comment or repost)

73.7% cart abandonment sounds like a checkout problem. Often it isn't.

On 400K synthetic sessions, browse -> cart was the biggest drop (84.5%) but
mostly intent. The fixable leak was the address step: 33.8% drop, 37.0% on
mobile vs 28.9% on desktop.

Fix #1: guest checkout + address autofill (RICE 1,521, ~INR 47.8 lakh).
Test: 886/variant, 42 days.

Python + SQL + Power BI. Synthetic data, real method.

---

## Posting checklist

- [ ] Attach 1-2 images: `outputs/plots/09_overall_funnel.png` and
      `outputs/plots/10_step_dropoff.png` (or the priority matrix).
- [ ] Put the repo link in the first comment, not the post body.
- [ ] Tag the tools only if relevant (#SQL #PowerBI #Python).
- [ ] Add the synthetic-data caveat in the post, not just the comments.
- [ ] Reply to comments with a number, not "thanks".
- [ ] Do not claim real company impact or real data.
