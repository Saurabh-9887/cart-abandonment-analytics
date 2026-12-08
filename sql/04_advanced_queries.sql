-- ============================================================================
-- 04_advanced_queries.sql
-- Advanced SQL: CTEs, window functions, event-log reconciliation, confidence
-- intervals, Pareto analysis, rank/lift calculations.
--
-- Portable across MySQL 8 and SQLite 3.35+ (math functions required for the
-- Wilson interval query).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- ADV 1. Rebuild the funnel from the raw event log and reconcile it against
--        the session-level max_step field. A clean pipeline should match.
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_01_event_funnel_reconciliation.csv
WITH event_funnel AS (
    SELECT step_index, COUNT(DISTINCT session_id) AS event_sessions
    FROM events_clean
    GROUP BY step_index
),
session_funnel AS (
    SELECT 0 AS step_index, COUNT(*) AS session_sessions FROM sessions_clean
    UNION ALL
    SELECT 1, SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END) FROM sessions_clean
    UNION ALL
    SELECT 2, SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END) FROM sessions_clean
    UNION ALL
    SELECT 3, SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END) FROM sessions_clean
    UNION ALL
    SELECT 4, SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END) FROM sessions_clean
    UNION ALL
    SELECT 5, SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END) FROM sessions_clean
    UNION ALL
    SELECT 6, SUM(CASE WHEN max_step >= 6 THEN 1 ELSE 0 END) FROM sessions_clean
)
SELECT
    e.step_index,
    s.session_sessions,
    e.event_sessions,
    e.event_sessions - s.session_sessions                              AS difference,
    ROUND(100.0 * ABS(e.event_sessions - s.session_sessions)
        / NULLIF(s.session_sessions, 0), 4)                            AS variance_pct,
    CASE WHEN ABS(e.event_sessions - s.session_sessions)
              <= 0.0005 * s.session_sessions THEN 'match (<=0.05%)'
         ELSE 'review' END                                             AS reconciliation_status
FROM event_funnel e
JOIN session_funnel s ON e.step_index = s.step_index
ORDER BY e.step_index;

-- ----------------------------------------------------------------------------
-- ADV 2. Step conversion with 95% Wilson confidence intervals.
--        Wide intervals mean the step needs more traffic before declaring a
--        statistically meaningful win.
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_02_step_conversion_ci.csv
WITH steps AS (
    SELECT 1 AS step_order, 'Product view' AS step_name,
           SUM(CASE WHEN max_step >= 0 THEN 1 ELSE 0 END) AS n_prev,
           SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END) AS n_cur
    FROM sessions_clean
    UNION ALL
    SELECT 2, 'Add to cart',
           SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END),
           SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)
    FROM sessions_clean
    UNION ALL
    SELECT 3, 'Checkout started',
           SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END),
           SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)
    FROM sessions_clean
    UNION ALL
    SELECT 4, 'Shipping details completed',
           SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END),
           SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)
    FROM sessions_clean
    UNION ALL
    SELECT 5, 'Payment details completed',
           SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END),
           SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END)
    FROM sessions_clean
    UNION ALL
    SELECT 6, 'Order placed',
           SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END),
           SUM(CASE WHEN max_step >= 6 THEN 1 ELSE 0 END)
    FROM sessions_clean
),
conv AS (
    SELECT step_order, step_name, n_prev, n_cur,
           1.0 * n_cur / NULLIF(n_prev, 0) AS p
    FROM steps
)
SELECT
    step_order,
    step_name,
    n_prev,
    n_cur,
    ROUND(100.0 * p, 2)                                                AS conversion_pct,
    ROUND(100.0 * ((p + 1.96 * 1.96 / (2.0 * n_prev)
        - 1.96 * SQRT(p * (1 - p) / n_prev + 1.96 * 1.96 / (4.0 * n_prev * n_prev)))
        / (1 + 1.96 * 1.96 / n_prev)), 2)                              AS ci_low_pct,
    ROUND(100.0 * ((p + 1.96 * 1.96 / (2.0 * n_prev)
        + 1.96 * SQRT(p * (1 - p) / n_prev + 1.96 * 1.96 / (4.0 * n_prev * n_prev)))
        / (1 + 1.96 * 1.96 / n_prev)), 2)                              AS ci_high_pct
FROM conv
ORDER BY step_order;

-- ----------------------------------------------------------------------------
-- ADV 3. Rank devices by checkout drop-off at every step (window functions)
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_03_device_dropoff_rank.csv
WITH dev AS (
    SELECT device_type,
           ROUND(100.0 * (1.0 - 1.0 * SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)
               / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0)), 2) AS shipping_drop_pct,
           ROUND(100.0 * (1.0 - 1.0 * SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END)
               / NULLIF(SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END), 0)), 2) AS payment_drop_pct,
           ROUND(100.0 * (1.0 - 1.0 * SUM(is_converted)
               / NULLIF(SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END), 0)), 2) AS authorization_drop_pct
    FROM sessions_clean
    GROUP BY device_type
)
SELECT
    device_type,
    shipping_drop_pct,
    payment_drop_pct,
    authorization_drop_pct,
    RANK() OVER (ORDER BY shipping_drop_pct DESC)                      AS shipping_rank,
    RANK() OVER (ORDER BY payment_drop_pct DESC)                       AS payment_rank,
    RANK() OVER (ORDER BY authorization_drop_pct DESC)                 AS authorization_rank
FROM dev
ORDER BY shipping_rank;

-- ----------------------------------------------------------------------------
-- ADV 4. Rank categories by checkout completion (worst first)
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_04_category_checkout_rank.csv
WITH cat AS (
    SELECT primary_category,
           SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)             AS checkouts,
           SUM(is_converted)                                          AS orders,
           ROUND(100.0 * SUM(is_converted)
               / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0), 2) AS checkout_completion_pct,
           ROUND(100.0 * SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)
               / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0), 2) AS checkout_to_shipping_pct,
           ROUND(SUM(revenue_at_risk), 2)                             AS revenue_at_risk_inr
    FROM sessions_clean
    GROUP BY primary_category
)
SELECT
    primary_category,
    checkouts,
    orders,
    checkout_completion_pct,
    checkout_to_shipping_pct,
    revenue_at_risk_inr,
    RANK() OVER (ORDER BY checkout_completion_pct)                     AS worst_rank,
    RANK() OVER (ORDER BY checkout_completion_pct DESC)                AS best_rank
FROM cat
ORDER BY worst_rank;

-- ----------------------------------------------------------------------------
-- ADV 5. New vs returning visitor conversion by month
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_05_new_vs_returning_monthly.csv
SELECT
    month,
    SUM(CASE WHEN is_new_visitor = 1 THEN 1 ELSE 0 END)                AS new_sessions,
    SUM(CASE WHEN is_new_visitor = 0 THEN 1 ELSE 0 END)                AS returning_sessions,
    ROUND(100.0 * AVG(CASE WHEN is_new_visitor = 1 THEN is_converted END), 2)  AS new_conversion_pct,
    ROUND(100.0 * AVG(CASE WHEN is_new_visitor = 0 THEN is_converted END), 2)  AS returning_conversion_pct,
    ROUND(100.0 * (AVG(CASE WHEN is_new_visitor = 0 THEN is_converted END)
        - AVG(CASE WHEN is_new_visitor = 1 THEN is_converted END)), 2)         AS returning_lift_pp
FROM sessions_clean
GROUP BY month
ORDER BY month;

-- ----------------------------------------------------------------------------
-- ADV 6. Day-of-week x hour conversion heatmap input
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_06_day_hour_heatmap.csv
SELECT
    day_of_week,
    day_name,
    session_hour,
    COUNT(*)                                                           AS sessions,
    SUM(is_converted)                                                  AS orders,
    ROUND(100.0 * AVG(is_converted), 2)                                AS conversion_pct
FROM sessions_clean
GROUP BY day_of_week, day_name, session_hour
ORDER BY day_of_week, session_hour;

-- ----------------------------------------------------------------------------
-- ADV 7. Payment failure matrix: method x error, with share of failures
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_07_payment_failure_matrix.csv
WITH failures AS (
    SELECT payment_method, payment_error, COUNT(*) AS failures
    FROM sessions_clean
    WHERE max_step = 5
      AND payment_error NOT IN ('not_applicable', 'unknown')
    GROUP BY payment_method, payment_error
),
method_totals AS (
    SELECT payment_method, COUNT(*) AS failures_total
    FROM sessions_clean
    WHERE max_step = 5
    GROUP BY payment_method
)
SELECT
    f.payment_method,
    f.payment_error,
    f.failures,
    t.failures_total,
    ROUND(100.0 * f.failures / NULLIF(t.failures_total, 0), 2)         AS share_of_method_failures_pct,
    ROUND(100.0 * f.failures
        / (SELECT COUNT(*) FROM sessions_clean WHERE max_step >= 5), 2) AS share_of_all_payment_sessions_pct
FROM failures f
JOIN method_totals t ON f.payment_method = t.payment_method
ORDER BY f.failures DESC;

-- ----------------------------------------------------------------------------
-- ADV 8. Revenue-at-risk Pareto: which stages hold the money?
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_08_revenue_at_risk_pareto.csv
WITH r AS (
    SELECT abandon_stage, SUM(revenue_at_risk) AS risk
    FROM sessions_clean
    WHERE revenue_at_risk > 0
    GROUP BY abandon_stage
)
SELECT
    abandon_stage,
    ROUND(risk, 2)                                                     AS revenue_at_risk_inr,
    ROUND(100.0 * risk / NULLIF(SUM(risk) OVER (), 0), 2)              AS share_pct,
    ROUND(100.0 * SUM(risk) OVER (ORDER BY risk DESC
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        / NULLIF(SUM(risk) OVER (), 0), 2)                             AS cumulative_share_pct,
    RANK() OVER (ORDER BY risk DESC)                                   AS risk_rank
FROM r
ORDER BY risk_rank;

-- ----------------------------------------------------------------------------
-- ADV 9. Decompose the mobile vs desktop conversion gap step by step
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_09_mobile_gap_decomposition.csv
WITH dev AS (
    SELECT device_type,
           1.0 * SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END) / COUNT(*) AS p_view,
           1.0 * SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)
               / NULLIF(SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END), 0) AS p_cart,
           1.0 * SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)
               / NULLIF(SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END), 0) AS p_checkout,
           1.0 * SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)
               / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0) AS p_ship,
           1.0 * SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END)
               / NULLIF(SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END), 0) AS p_pay,
           1.0 * SUM(is_converted)
               / NULLIF(SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END), 0) AS p_order
    FROM sessions_clean
    WHERE device_type IN ('Mobile', 'Desktop')
    GROUP BY device_type
),
m AS (SELECT * FROM dev WHERE device_type = 'Mobile'),
d AS (SELECT * FROM dev WHERE device_type = 'Desktop')
SELECT 'Mobile' AS device_type,
       ROUND(100.0 * p_view, 2) AS product_view_pct,
       ROUND(100.0 * p_cart, 2) AS cart_pct,
       ROUND(100.0 * p_checkout, 2) AS checkout_pct,
       ROUND(100.0 * p_ship, 2) AS shipping_pct,
       ROUND(100.0 * p_pay, 2) AS payment_pct,
       ROUND(100.0 * p_order, 2) AS order_pct
FROM m
UNION ALL
SELECT 'Desktop',
       ROUND(100.0 * p_view, 2),
       ROUND(100.0 * p_cart, 2),
       ROUND(100.0 * p_checkout, 2),
       ROUND(100.0 * p_ship, 2),
       ROUND(100.0 * p_pay, 2),
       ROUND(100.0 * p_order, 2)
FROM d
UNION ALL
SELECT 'Gap (desktop - mobile)',
       ROUND(100.0 * (d.p_view - m.p_view), 2),
       ROUND(100.0 * (d.p_cart - m.p_cart), 2),
       ROUND(100.0 * (d.p_checkout - m.p_checkout), 2),
       ROUND(100.0 * (d.p_ship - m.p_ship), 2),
       ROUND(100.0 * (d.p_pay - m.p_pay), 2),
       ROUND(100.0 * (d.p_order - m.p_order), 2)
FROM m, d;

-- ----------------------------------------------------------------------------
-- ADV 10. Reason lift: which abandonment reasons are over-indexed on mobile?
--         Lift > 1 means the reason is more common on mobile than desktop.
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_10_reason_lift_mobile.csv
WITH r AS (
    SELECT abandon_stage,
           abandon_reason,
           SUM(CASE WHEN device_type = 'Mobile' THEN 1 ELSE 0 END)   AS mobile_responses,
           SUM(CASE WHEN device_type = 'Desktop' THEN 1 ELSE 0 END)  AS desktop_responses,
           COUNT(*)                                                  AS responses
    FROM v_abandoned
    WHERE abandon_reason <> 'not_specified'
      AND device_type IN ('Mobile', 'Desktop')
    GROUP BY abandon_stage, abandon_reason
),
t AS (
    SELECT abandon_stage,
           SUM(CASE WHEN device_type = 'Mobile' THEN 1 ELSE 0 END)   AS mobile_total,
           SUM(CASE WHEN device_type = 'Desktop' THEN 1 ELSE 0 END)  AS desktop_total
    FROM v_abandoned
    WHERE abandon_reason <> 'not_specified'
      AND device_type IN ('Mobile', 'Desktop')
    GROUP BY abandon_stage
),
shares AS (
    SELECT r.abandon_stage,
           r.abandon_reason,
           r.responses,
           ROUND(100.0 * r.mobile_responses / NULLIF(t.mobile_total, 0), 2)   AS mobile_share_pct,
           ROUND(100.0 * r.desktop_responses / NULLIF(t.desktop_total, 0), 2) AS desktop_share_pct
    FROM r
    JOIN t ON r.abandon_stage = t.abandon_stage
)
SELECT
    abandon_stage,
    abandon_reason,
    responses,
    mobile_share_pct,
    desktop_share_pct,
    ROUND(mobile_share_pct / NULLIF(desktop_share_pct, 0), 2)          AS mobile_vs_desktop_lift
FROM shares
ORDER BY abandon_stage, mobile_vs_desktop_lift DESC;

-- ----------------------------------------------------------------------------
-- ADV 11. Session-depth distribution and value by depth
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_11_session_depth_distribution.csv
SELECT
    max_step,
    COUNT(*)                                                           AS sessions,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)                 AS share_pct,
    ROUND(100.0 * AVG(is_converted), 2)                                AS conversion_pct,
    ROUND(AVG(cart_value), 2)                                          AS avg_cart_value_inr,
    ROUND(AVG(duration_sec), 1)                                        AS avg_duration_sec
FROM sessions_clean
GROUP BY max_step
ORDER BY max_step;

-- ----------------------------------------------------------------------------
-- ADV 12. Prioritisation inputs: reach, uplift, confidence, effort -> RICE
--         (mirrors the Python fix_prioritization table)
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/adv_12_prioritization_inputs.csv
-- Reach is reason-aware. Single-cause fixes (price calculator, delivery
-- transparency) are weighted by the cited reason's share of specified
-- responses; step-level redesigns (guest checkout, payment retry, mobile
-- one-page) use the full step population. This mirrors the Python table.
WITH aov AS (
    SELECT AVG(order_value) AS aov_inr
    FROM sessions_clean
    WHERE is_converted = 1
),
stage_totals AS (
    SELECT abandon_stage,
           COUNT(*)                                             AS abandoners,
           SUM(CASE WHEN abandon_reason <> 'not_specified' THEN 1 ELSE 0 END) AS specified
    FROM sessions_clean
    WHERE is_converted = 0
    GROUP BY abandon_stage
),
reason_counts AS (
    SELECT abandon_stage, abandon_reason, COUNT(*) AS responses
    FROM sessions_clean
    WHERE is_converted = 0
    GROUP BY abandon_stage, abandon_reason
),
reason_reach AS (
    SELECT r.abandon_stage, r.abandon_reason,
           CAST(ROUND(t.abandoners * 1.0 * r.responses
                      / NULLIF(t.specified, 0), 0) AS INTEGER) AS reach_sessions
    FROM reason_counts r
    JOIN stage_totals t ON r.abandon_stage = t.abandon_stage
    WHERE r.abandon_reason <> 'not_specified'
),
initiatives AS (
    SELECT 'Guest checkout + address autofill' AS initiative,
           'Shipping / address form' AS funnel_step,
           (SELECT abandoners FROM stage_totals
             WHERE abandon_stage = 'Shipping / address form')          AS reach_sessions,
           0.20 AS assumed_uplift, 3 AS impact_score,
           0.90 AS confidence, 6 AS effort_weeks
    UNION ALL
    SELECT 'All-in price + shipping calculator',
           'Cart / checkout start',
           (SELECT reach_sessions FROM reason_reach
             WHERE abandon_stage = 'Cart'
               AND abandon_reason = 'Extra shipping costs too high'),
           0.10, 2, 0.70, 3
    UNION ALL
    SELECT 'UPI + card retry + payment fallback',
           'Payment method / authorization',
           (SELECT SUM(abandoners) FROM stage_totals
             WHERE abandon_stage IN ('Payment method', 'Payment authorization')),
           0.18, 2, 0.85, 4
    UNION ALL
    SELECT 'Delivery-date transparency',
           'Cart / shipping form',
           (SELECT COALESCE(SUM(reach_sessions), 0) FROM reason_reach
             WHERE abandon_reason = 'Delivery too slow'
               AND abandon_stage IN ('Cart', 'Shipping / address form')),
           0.06, 1, 0.60, 2
    UNION ALL
    SELECT 'Mobile one-page checkout',
           'Shipping / address form (mobile)',
           (SELECT COUNT(*) FROM sessions_clean
             WHERE abandon_stage = 'Shipping / address form'
               AND device_type = 'Mobile'),
           0.10, 2, 0.60, 8
)
SELECT
    initiative,
    funnel_step,
    reach_sessions,
    assumed_uplift,
    impact_score,
    confidence,
    effort_weeks,
    ROUND(reach_sessions * (impact_score / 3.0)
        * confidence / effort_weeks, 1)                                AS rice_score,
    ROUND(ROUND(reach_sessions * assumed_uplift) * (SELECT aov_inr FROM aov), 0)
                                                                       AS expected_incremental_revenue_inr,
    RANK() OVER (ORDER BY reach_sessions * (impact_score / 3.0)
        * confidence / effort_weeks DESC)                              AS priority_rank
FROM initiatives
ORDER BY rice_score DESC;
