-- ============================================================================
-- 03_kpi_queries.sql
-- Core business KPIs. Every query writes one CSV to outputs/sql_results/
-- (the '-- =>' marker is read by scripts/06_load_to_db.py).
--
-- Portable across MySQL 8 and SQLite 3.35+.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- KPI 1. Executive snapshot
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_01_executive_kpis.csv
SELECT
    COUNT(*)                                                              AS total_sessions,
    COUNT(DISTINCT visitor_id)                                            AS unique_visitors,
    SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END)                        AS product_view_sessions,
    SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)                        AS cart_sessions,
    SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                        AS checkout_starts,
    SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)                        AS shipping_completed,
    SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END)                        AS payment_completed,
    SUM(is_converted)                                                     AS orders,
    ROUND(100.0 * SUM(is_converted) / COUNT(*), 2)                        AS conversion_pct,
    ROUND(100.0 * (1.0 - 1.0 * SUM(is_converted)
        / NULLIF(SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END), 0)), 2)   AS cart_abandonment_pct,
    ROUND(100.0 * SUM(is_converted)
        / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0), 2)    AS checkout_completion_pct,
    ROUND(SUM(order_value) / NULLIF(SUM(is_converted), 0), 2)             AS avg_order_value_inr,
    ROUND(SUM(order_value), 2)                                            AS gross_revenue_inr,
    ROUND(SUM(revenue_realized), 2)                                       AS net_revenue_inr,
    ROUND(SUM(revenue_at_risk), 2)                                        AS abandoned_cart_value_inr,
    ROUND(SUM(revenue_at_risk) * 0.15, 2)                                 AS recoverable_revenue_inr,
    ROUND(100.0 * SUM(CASE WHEN device_type = 'Mobile' THEN 1 ELSE 0 END)
        / COUNT(*), 2)                                                    AS mobile_session_share_pct,
    ROUND(100.0 * AVG(CASE WHEN device_type = 'Mobile' THEN is_converted END), 2)  AS mobile_conversion_pct,
    ROUND(100.0 * AVG(CASE WHEN device_type = 'Desktop' THEN is_converted END), 2) AS desktop_conversion_pct,
    ROUND(100.0 * (AVG(CASE WHEN device_type = 'Desktop' THEN is_converted END)
        - AVG(CASE WHEN device_type = 'Mobile' THEN is_converted END)), 2)         AS mobile_desktop_gap_pp,
    ROUND(100.0 * SUM(CASE WHEN max_step = 5 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END), 0), 2)    AS payment_failure_rate_pct
FROM sessions_clean;

-- ----------------------------------------------------------------------------
-- KPI 2. Overall seven-step funnel
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_02_funnel_overall.csv
WITH f AS (
    SELECT * FROM v_funnel
),
calc AS (
    SELECT step_order,
           step_name,
           sessions_reached,
           LAG(sessions_reached) OVER (ORDER BY step_order) AS prev_reached
    FROM f
)
SELECT
    step_order,
    step_name,
    sessions_reached,
    ROUND(100.0 * sessions_reached
        / (SELECT sessions_reached FROM f WHERE step_order = 0), 2)        AS pct_of_total_sessions,
    CASE WHEN step_order = 0 THEN 100.0
         ELSE ROUND(100.0 * sessions_reached / NULLIF(prev_reached, 0), 2)
    END                                                                    AS pct_of_previous_step,
    COALESCE(prev_reached - sessions_reached, 0)                           AS drop_off_sessions,
    CASE WHEN step_order = 0 THEN 0.0
         ELSE ROUND(100.0 - 100.0 * sessions_reached / NULLIF(prev_reached, 0), 2)
    END                                                                    AS drop_off_pct_of_previous,
    CASE step_order
        WHEN 1 THEN 'Before product view'
        WHEN 2 THEN 'Product page'
        WHEN 3 THEN 'Cart'
        WHEN 4 THEN 'Shipping / address form'
        WHEN 5 THEN 'Payment method'
        WHEN 6 THEN 'Payment authorization'
    END                                                                    AS drop_off_stage,
    ROUND(100.0 * COALESCE(prev_reached - sessions_reached, 0)
        / NULLIF((SELECT sessions_reached FROM f WHERE step_order = 0)
               - (SELECT sessions_reached FROM f WHERE step_order = 6), 0), 2) AS share_of_total_dropoff_pct
FROM calc
ORDER BY step_order;

-- ----------------------------------------------------------------------------
-- KPI 3. Funnel by device
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_03_funnel_by_device.csv
SELECT
    device_type,
    COUNT(*)                                                              AS sessions,
    SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END)                        AS product_views,
    SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)                        AS carts,
    SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                        AS checkouts,
    SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)                        AS shipping_completed,
    SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END)                        AS payment_completed,
    SUM(is_converted)                                                     AS orders,
    ROUND(100.0 * SUM(is_converted) / COUNT(*), 2)                        AS conversion_pct,
    ROUND(100.0 * SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS cart_rate_pct,
    ROUND(100.0 * (1.0 - 1.0 * SUM(is_converted)
        / NULLIF(SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END), 0)), 2)   AS cart_abandonment_pct
FROM sessions_clean
GROUP BY device_type
ORDER BY sessions DESC;

-- ----------------------------------------------------------------------------
-- KPI 4. Funnel by product category
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_04_funnel_by_category.csv
SELECT
    primary_category,
    COUNT(*)                                                              AS sessions,
    SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)                        AS carts,
    SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                        AS checkouts,
    SUM(is_converted)                                                     AS orders,
    ROUND(100.0 * SUM(is_converted) / COUNT(*), 2)                        AS conversion_pct,
    ROUND(100.0 * SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0), 2)    AS checkout_to_shipping_pct,
    ROUND(100.0 * SUM(is_converted)
        / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0), 2)    AS checkout_completion_pct,
    ROUND(SUM(order_value), 2)                                            AS revenue_inr,
    ROUND(SUM(revenue_at_risk), 2)                                        AS revenue_at_risk_inr
FROM sessions_clean
GROUP BY primary_category
ORDER BY conversion_pct;

-- ----------------------------------------------------------------------------
-- KPI 5. Funnel by time of day
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_05_funnel_by_time_of_day.csv
SELECT
    time_of_day,
    COUNT(*)                                                              AS sessions,
    SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)                        AS carts,
    SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                        AS checkouts,
    SUM(is_converted)                                                     AS orders,
    ROUND(100.0 * SUM(is_converted) / COUNT(*), 2)                        AS conversion_pct,
    ROUND(100.0 * SUM(is_converted)
        / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0), 2)    AS checkout_completion_pct,
    ROUND(100.0 * (1.0 - 1.0 * SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0)), 2)   AS shipping_drop_pct
FROM sessions_clean
GROUP BY time_of_day
ORDER BY CASE time_of_day
    WHEN 'Night (00-05)' THEN 1
    WHEN 'Morning (06-11)' THEN 2
    WHEN 'Afternoon (12-16)' THEN 3
    WHEN 'Evening (17-20)' THEN 4
    WHEN 'Late evening (21-23)' THEN 5
END;

-- ----------------------------------------------------------------------------
-- KPI 6. Checkout step conversion by device
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_06_checkout_by_device.csv
SELECT
    device_type,
    SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                        AS checkout_starts,
    SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)                        AS shipping_completed,
    SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END)                        AS payment_completed,
    SUM(is_converted)                                                     AS orders,
    ROUND(100.0 * SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0), 2)    AS checkout_to_shipping_pct,
    ROUND(100.0 * SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END), 0), 2)    AS shipping_to_payment_pct,
    ROUND(100.0 * SUM(is_converted)
        / NULLIF(SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END), 0), 2)    AS payment_to_order_pct,
    ROUND(100.0 - 100.0 * SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END), 0), 2)    AS shipping_drop_pct
FROM sessions_clean
GROUP BY device_type
ORDER BY checkout_starts DESC;

-- ----------------------------------------------------------------------------
-- KPI 7. Abandonment reasons by stage (survey non-responses shown explicitly)
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_07_abandon_reasons.csv
WITH totals AS (
    SELECT abandon_stage, COUNT(*) AS all_abandoners
    FROM v_abandoned
    GROUP BY abandon_stage
),
specified AS (
    SELECT abandon_stage, COUNT(*) AS specified_responses
    FROM v_abandoned
    WHERE abandon_reason <> 'not_specified'
    GROUP BY abandon_stage
)
SELECT
    a.abandon_stage,
    a.abandon_reason,
    COUNT(*)                                                              AS responses,
    t.all_abandoners,
    s.specified_responses,
    ROUND(100.0 * s.specified_responses / t.all_abandoners, 2)            AS response_rate_pct,
    CASE WHEN a.abandon_reason = 'not_specified' THEN 0.0
         ELSE ROUND(100.0 * COUNT(*) / NULLIF(s.specified_responses, 0), 2)
    END                                                                    AS share_of_step_responses_pct
FROM v_abandoned a
JOIN totals t      ON a.abandon_stage = t.abandon_stage
JOIN specified s   ON a.abandon_stage = s.abandon_stage
GROUP BY a.abandon_stage, a.abandon_reason, t.all_abandoners, s.specified_responses
ORDER BY CASE a.abandon_stage
    WHEN 'Product page' THEN 1
    WHEN 'Cart' THEN 2
    WHEN 'Shipping / address form' THEN 3
    WHEN 'Payment method' THEN 4
    WHEN 'Payment authorization' THEN 5
    ELSE 6
END, responses DESC;

-- ----------------------------------------------------------------------------
-- KPI 8. Lost revenue by abandonment stage
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_08_lost_revenue_by_step.csv
SELECT
    abandon_stage,
    COUNT(*)                                                              AS abandoned_sessions,
    ROUND(SUM(revenue_at_risk), 2)                                        AS abandoned_cart_value_inr,
    ROUND(AVG(revenue_at_risk), 2)                                        AS avg_cart_value_inr,
    ROUND(100.0 * SUM(CASE WHEN device_type = 'Mobile' THEN 1 ELSE 0 END)
        / COUNT(*), 1)                                                    AS mobile_share_pct,
    ROUND(100.0 * SUM(revenue_at_risk)
        / (SELECT SUM(revenue_at_risk) FROM sessions_clean), 2)            AS share_of_revenue_at_risk_pct
FROM sessions_clean
WHERE revenue_at_risk > 0
GROUP BY abandon_stage
ORDER BY SUM(revenue_at_risk) DESC;

-- ----------------------------------------------------------------------------
-- KPI 9. Payment method performance
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_09_payment_performance.csv
SELECT
    payment_method,
    COUNT(*)                                                              AS payment_sessions,
    SUM(is_converted)                                                     AS orders,
    COUNT(*) - SUM(is_converted)                                         AS failed_sessions,
    ROUND(100.0 * AVG(is_converted), 2)                                   AS success_rate_pct,
    ROUND(100.0 * (1.0 - AVG(is_converted)), 2)                           AS failure_rate_pct,
    ROUND(AVG(payment_attempts), 2)                                       AS avg_attempts,
    ROUND(SUM(order_value), 2)                                            AS revenue_inr
FROM sessions_clean
WHERE max_step >= 5
GROUP BY payment_method
ORDER BY payment_sessions DESC;

-- ----------------------------------------------------------------------------
-- KPI 10. Mobile vs desktop conversion gap by category
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_10_category_device_gap.csv
SELECT
    primary_category,
    SUM(CASE WHEN device_type = 'Mobile' THEN 1 ELSE 0 END)               AS mobile_sessions,
    SUM(CASE WHEN device_type = 'Desktop' THEN 1 ELSE 0 END)              AS desktop_sessions,
    ROUND(100.0 * AVG(CASE WHEN device_type = 'Mobile' THEN is_converted END), 2)  AS mobile_conversion_pct,
    ROUND(100.0 * AVG(CASE WHEN device_type = 'Desktop' THEN is_converted END), 2) AS desktop_conversion_pct,
    ROUND(100.0 * (AVG(CASE WHEN device_type = 'Desktop' THEN is_converted END)
        - AVG(CASE WHEN device_type = 'Mobile' THEN is_converted END)), 2)         AS conversion_gap_pp,
    ROUND(100.0 * (1.0 - 1.0 * SUM(CASE WHEN device_type = 'Mobile' AND max_step >= 4 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN device_type = 'Mobile' AND max_step >= 3 THEN 1 ELSE 0 END), 0)), 2) AS mobile_shipping_drop_pct,
    ROUND(100.0 * (1.0 - 1.0 * SUM(CASE WHEN device_type = 'Desktop' AND max_step >= 4 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN device_type = 'Desktop' AND max_step >= 3 THEN 1 ELSE 0 END), 0)), 2) AS desktop_shipping_drop_pct
FROM sessions_clean
GROUP BY primary_category
ORDER BY conversion_gap_pp DESC;

-- ----------------------------------------------------------------------------
-- KPI 11. Monthly trend
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_11_monthly_trend.csv
SELECT
    month,
    COUNT(*)                                                              AS sessions,
    SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)                        AS carts,
    SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                        AS checkouts,
    SUM(is_converted)                                                     AS orders,
    ROUND(100.0 * AVG(is_converted), 2)                                   AS conversion_pct,
    ROUND(100.0 * (1.0 - 1.0 * SUM(is_converted)
        / NULLIF(SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END), 0)), 2)   AS cart_abandonment_pct,
    ROUND(SUM(order_value), 2)                                            AS revenue_inr,
    ROUND(SUM(order_value) / NULLIF(SUM(is_converted), 0), 2)             AS aov_inr
FROM sessions_clean
GROUP BY month
ORDER BY month;

-- ----------------------------------------------------------------------------
-- KPI 12. Traffic-source performance
-- ----------------------------------------------------------------------------
-- => outputs/sql_results/kpi_12_source_performance.csv
SELECT
    traffic_source,
    COUNT(*)                                                              AS sessions,
    SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)                        AS carts,
    SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                        AS checkouts,
    SUM(is_converted)                                                     AS orders,
    ROUND(100.0 * AVG(is_converted), 2)                                   AS conversion_pct,
    ROUND(100.0 * (1.0 - 1.0 * SUM(is_converted)
        / NULLIF(SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END), 0)), 2)   AS cart_abandonment_pct,
    ROUND(SUM(order_value) / NULLIF(SUM(is_converted), 0), 2)             AS aov_inr,
    ROUND(SUM(order_value), 2)                                            AS revenue_inr
FROM sessions_clean
GROUP BY traffic_source
ORDER BY conversion_pct DESC;
