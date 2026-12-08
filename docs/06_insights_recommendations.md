# 06 - Insights, Recommendations & Defence

This is the "so what" document. It states the findings, the recommendation,
the evidence, and what would change the answer.

---

## 1. The findings in order of importance

### Finding 1 - The funnel leaks at every step, but not equally

| Step | Reached | Step conversion | Drop-off |
|---|---:|---:|---:|
| Session start | 400,000 | 100% | - |
| Product view | 344,969 | 86.24% | 13.76% |
| Add to cart | 53,523 | 15.52% | **84.48%** |
| Checkout started | 30,042 | 56.13% | 43.87% |
| Shipping details | 19,901 | 66.24% | **33.76%** |
| Payment details | 15,043 | 75.59% | 24.41% |
| Order placed | 14,060 | 93.47% | 6.53% |

The product-view -> cart drop is the largest bar (84.48%, 291,446 sessions). The
shipping/address drop is the largest **inside checkout** (33.76%, 10,141
sessions). The first is mostly intent; the second is a product defect.

### Finding 2 - Mobile loses the checkout, not the browse

| Transition | Mobile | Desktop | Gap |
|---|---:|---:|---:|
| Product view | 85.77% | 87.04% | 1.28 pp |
| Add to cart | 14.36% | 17.72% | 3.36 pp |
| Checkout start | 52.63% | 61.25% | 8.61 pp |
| Shipping | 62.96% | 71.08% | 8.12 pp |
| Payment | 72.40% | 79.51% | 7.12 pp |
| Order | 93.47% | 93.38% | -0.09 pp |

Mobile converts at **2.76% vs 4.98%** (2.22 pp). The gap is concentrated at
checkout start, shipping and payment - forms, not discovery.

### Finding 3 - The address form fails for mobile-specific reasons

At the shipping step, mobile abandoners cite:

- Address form too long: **30.2%**
- Forced account creation: **26.8%**
- Delivery too slow: 11.3%
- Extra shipping costs: 11.0%

Desktop abandoners weight delivery speed (23.9%) and extra shipping costs
(14.1%) more. The fix should therefore lead with **guest checkout + autofill**,
not a generic "improve shipping".

### Finding 4 - Payment is the second leak, and it is method-specific

| Method | Sessions | Orders | Success | Failure | Top failure |
|---|---:|---:|---:|---:|---|
| UPI | 6,263 | 6,134 | **97.94%** | 2.06% | Collect request expired |
| Card | 4,477 | 4,031 | 90.04% | 9.96% | OTP timeout (46.4% of card failures) |
| Wallet | 1,491 | 1,390 | 93.23% | 6.77% | Wallet server error |
| Netbanking | 1,468 | 1,236 | **84.20%** | 15.80% | Bank page timeout |
| COD | 1,344 | 1,269 | 94.42% | 5.58% | Pincode not serviceable |

Payment method selection loses 24.41% of shipping completers; authorisation
loses 6.53% of payment completers. Card OTP timeout is the biggest single
technical failure, followed by netbanking bank-page timeouts.

### Finding 5 - Category tells two different stories

- **Electronics is the worst absolute category** (2.44%) and has the worst
  mobile shipping drop (46.80% vs 38.04%). High price, comparison shopping,
  payment trust.
- **Grocery has the widest relative mobile gap** (4.32 pp: 4.34% mobile vs
  8.66% desktop). It converts well on desktop and poorly on mobile - a
  form/address problem, not an assortment problem.

### Finding 6 - Time of day is a budget lever

Evening traffic peaks, but **morning converts best** (4.40% vs evening 3.44%
and night 1.09%). Late-night traffic has low intent. This is a media-planning
insight, not a checkout one.

### Finding 7 - Social traffic inflates the top of the funnel

Social is 21.7% of sessions and converts at **2.07%** (email 4.48%, direct
4.44%). The browse-to-cart drop is partly a traffic-quality problem, which is
why it should not be owned by the checkout squad.

---

## 2. The recommendation

**Ship first: guest checkout + address autofill + PIN-code lookup.**

| Dimension | Value |
|---|---|
| Funnel step | Shipping / address form |
| Reach (all address-step abandoners; step-level fix) | 10,141 |
| Assumed uplift | 20% relative |
| Expected incremental orders | 2,028 |
| Expected incremental revenue | INR 4,784,933 (~INR 47.8 lakh) |
| Effort | 6 person-weeks |
| Confidence | 90% |
| RICE | **1,521.1** |
| Owner | Checkout product squad |

**Why it wins**

1. It targets the biggest fixable checkout leak (33.76%, 10,141 people).
2. Mobile is 37.04% vs desktop 28.92% - the gap is concentrated here.
3. Mobile abandoners explicitly cite form length (30.2%) and forced account
   (26.8%).
4. It is cheaper than a full mobile redesign (6 vs 8 weeks) and has higher
   confidence (90% vs 60%).
5. It unblocks the mobile one-page checkout: you cannot test a one-page flow
   while forced account creation still exists.

**Then, in order**

| Rank | Initiative | Reach | Revenue | Effort | RICE |
|---:|---|---:|---:|---:|---:|
| 2 | All-in price + shipping calculator | 7,010 | INR 1,653,963 | 3 wk | 1,090.4 |
| 3 | UPI/card retry + alternate fallback | 5,841 | INR 2,479,765 | 4 wk | 827.5 |
| 4 | Delivery-date transparency | 3,985 | INR 563,905 | 2 wk | 398.5 |
| 5 | Mobile one-page checkout + speed budget | 5,747 | INR 1,356,675 | 8 wk | 287.3 |

**Run in parallel (not a checkout fix):** abandoned-cart email/WhatsApp/push
sequence. Reach 39,463, 4% recovery assumption, 2 weeks, ~1,579 orders /
INR 3.72 M. Owned by Growth/CRM, not the checkout squad.

---

## 3. The experiment

Pre-registered before launch:

| Item | Guest checkout | Payment retry |
|---|---|---|
| Hypothesis | Removing forced account + autofill lifts shipping completion by >=10% relative | Auto-retry + fallback recovers >=8% relative of failed payments |
| Primary metric | Checkout start -> shipping completed | Shipping completed -> order placed |
| Baseline | 62.96% | 70.65% |
| MDE | 10% relative | 8% relative |
| Alpha / power | 0.05 / 0.80 | 0.05 / 0.80 |
| Sample per variant | 886 | 957 |
| Eligible / day | 42.5 | 54.5 |
| Duration | **42 days** | **36 days** |
| Guardrails | Payment success, AOV, return/cancel rate, page load < 2.5 s | Fraud/chargeback, duplicate orders, payment latency |

**Decision rule:** ship if the primary metric lifts by at least the MDE with
95% confidence and no guardrail degrades by more than its pre-agreed tolerance.
Stop early only for a guardrail breach, not for a promising interim read.

---

## 4. Why not fix browse-to-cart first?

Because it is mostly **intent and price comparison**, not a product defect:

- "Just browsing" is 34.1% of product-page abandoners.
- "Price too high" is 24.0%.
- "Found a better option" is 18.0%.
- Social traffic (21.7% of sessions) converts at 2.07%.

A checkout team cannot fix a shopper who is still deciding. The right owners
are merchandising, pricing and media buying. Fixing the address form is a
smaller bar but a higher conversion per engineering week.

**The interview line:** "The biggest drop and the biggest fixable drop are
different. I optimise for incremental orders per engineering week, not for the
tallest bar on a chart."

## 5. Why not payment first?

Payment is the second leak, but:

- The address step loses 10,141 people; payment method loses 4,858.
- Address step revenue at risk is INR 28.2 M vs payment method INR 11.9 M.
- Payment fixes have a 4-week effort and 85% confidence; address has 6 weeks and
  90%, but twice the reach - RICE 1,521 vs 828.
- Payment failures are partly bank-side (netbanking), so the product team's
  control is lower.

Payment retry is still a clear #3 and should be sequenced immediately after.

## 6. Why not the mobile one-page checkout first?

It sounds like the obvious fix, but:

- It reaches only mobile (5,747) vs everyone at the address step (10,141).
- It costs 8 weeks and 60% confidence, because it is a bigger redesign.
- It overlaps with guest checkout: if forced account creation remains, the
  one-page flow cannot remove the biggest friction.
- RICE 287 vs 1,521.

Sequence it after guest checkout, and use the address-step experiment to prove
the demand before committing mobile engineering.

---

## 7. Stakeholder framing

| Audience | What they care about | The message |
|---|---|---|
| CEO / leadership | Growth, cash | 10.9 Cr in abandoned carts; the first fix is worth ~4.8 Cr in expected revenue |
| Product | Where to invest | Address step first; then price transparency; then payment retry |
| Engineering | Scope and risk | Guest checkout is a contained 6-week change; one-page checkout is an 8-week follow-on |
| Marketing | Traffic quality | Social is 21.7% of sessions at 2.07%; shift budget to email/direct/morning |
| Finance | Confidence | Uplifts are assumptions; the test is 42 days and guardrailed |
| Customer support | Why customers leave | Address form and OTP are the top concrete complaints |

---

## 8. What would change the recommendation?

| Signal | New recommendation |
|---|---|
| Guest-checkout test lifts < 5% relative | Re-rank; price calculator or payment retry becomes #1 |
| Mobile gap disappears when controlling for income/city | Mobile redesign is over-valued; focus on pricing |
| Recovered baskets are much smaller than AOV | Revenue estimates fall; prioritise by order count |
| Netbanking failures are bank-side and unfixable | Payment retry focuses on cards/UPI only |
| Social CAC is very low | Browse-to-cart may be profitable as-is; do not "fix" it |
| Survey non-response is correlated with mobile | Reason shares are biased; rely more on funnel evidence |

The recommendation is intentionally falsifiable: each row has a test or a
segment cut that would reveal it.

---

## 9. Roadmap

| Horizon | Work | Success measure |
|---|---|---|
| 0-6 weeks | Guest checkout + address autofill + PIN lookup (mobile A/B) | Shipping completion +10% rel, no guardrail breach |
| 3-6 weeks | All-in price + shipping calculator (parallel) | Cart -> checkout +10% rel |
| 6-10 weeks | UPI/card retry + fallback | Payment success +8% rel |
| 8-16 weeks | Mobile one-page checkout (after guest checkout) | Checkout completion gap < 4 pp |
| Ongoing | Cart recovery email/WhatsApp/push | 4% recovery, incremental orders tracked |
| Ongoing | Shift paid social to email/direct/morning | Blended conversion +0.2 pp |

---

## 10. One-page answer (memorise)

> Kartly converts 3.52% and abandons 73.73% of carts, leaving INR 10.89 crore
> at risk. Browse-to-cart is the biggest drop (84.48%) but it is mostly intent.
> Inside checkout, the biggest fixable leak is the shipping/address step:
> 33.76% of checkout starters leave there, and mobile is 37.04% vs 28.92% on
> desktop. Mobile shoppers cite form length (30.2%) and forced account creation
> (26.8%). So I would ship guest checkout + address autofill + PIN lookup
> first: 10,141 reachable, ~2,028 incremental orders, INR 47.8 lakh, six weeks,
> RICE 1,521. Then all-in pricing (RICE 1,090) and payment retry (828). Each is
> a pre-registered test - 886 sessions per variant, 42 days for the address fix
> - with payment success, AOV and returns as guardrails. The data is synthetic
> and calibrated to public benchmarks; the method is what transfers.
