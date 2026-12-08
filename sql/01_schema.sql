-- ============================================================================
-- 01_schema.sql
-- Cart Abandonment Pattern Analysis - database schema
-- Portable across MySQL 8 and SQLite 3.35+
--
-- Four cleaned tables (fact + dimensions) and a small business-view layer.
-- The loader (scripts/06_load_to_db.py) drops and recreates these objects so
-- the schema is safe to re-run.
-- ============================================================================

CREATE TABLE IF NOT EXISTS sessions_clean (
    session_id              VARCHAR(16) PRIMARY KEY,
    visitor_id              VARCHAR(16),
    session_start           DATETIME,
    device_type             VARCHAR(20),
    browser                 VARCHAR(30),
    traffic_source          VARCHAR(30),
    city                    VARCHAR(60),
    state                   VARCHAR(60),
    is_new_visitor          INT,
    primary_category        VARCHAR(40),
    landing_page            VARCHAR(30),
    cart_value              DOUBLE,
    shipping_fee            DOUBLE,
    delivery_days_estimate  INT,
    payment_method          VARCHAR(20),
    payment_attempts        INT,
    payment_error           VARCHAR(60),
    max_step                INT,
    last_step_name          VARCHAR(40),
    abandon_stage           VARCHAR(40),
    abandon_reason          VARCHAR(60),
    is_converted            INT,
    order_id                VARCHAR(20),
    order_value             DOUBLE,
    order_status            VARCHAR(20),
    revenue_realized        DOUBLE,
    n_events                INT,
    duration_sec            DOUBLE,
    revenue_at_risk         DOUBLE,
    time_of_day             VARCHAR(30),
    day_of_week             INT,
    day_name                VARCHAR(12),
    is_weekend              INT,
    session_hour            INT,
    session_date            VARCHAR(10),
    month                   VARCHAR(10),
    month_name              VARCHAR(4),
    week                    INT
);

CREATE TABLE IF NOT EXISTS events_clean (
    event_id         VARCHAR(12) PRIMARY KEY,
    session_id       VARCHAR(16),
    event_timestamp  DATETIME,
    event_name       VARCHAR(30),
    step_index       INT,
    product_id       VARCHAR(10),
    category         VARCHAR(40),
    price            DOUBLE,
    quantity         INT,
    line_value       DOUBLE
);

CREATE TABLE IF NOT EXISTS orders_clean (
    order_id          VARCHAR(10) PRIMARY KEY,
    session_id        VARCHAR(16),
    order_timestamp   DATETIME,
    order_value       DOUBLE,
    item_count        INT,
    payment_method    VARCHAR(20),
    shipping_fee      DOUBLE,
    discount_amount   DOUBLE,
    city              VARCHAR(60),
    state             VARCHAR(60),
    device_type       VARCHAR(20),
    primary_category  VARCHAR(40),
    is_first_order    INT,
    order_status      VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS products_clean (
    product_id    VARCHAR(10) PRIMARY KEY,
    product_name  TEXT,
    category      VARCHAR(40),
    price         DOUBLE,
    rating        DOUBLE,
    stock         INT
);

-- ----------------------------------------------------------------------------
-- Indexes for the common analytical paths
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_sess_device     ON sessions_clean (device_type);
CREATE INDEX IF NOT EXISTS idx_sess_category   ON sessions_clean (primary_category);
CREATE INDEX IF NOT EXISTS idx_sess_month      ON sessions_clean (month);
CREATE INDEX IF NOT EXISTS idx_sess_step       ON sessions_clean (max_step);
CREATE INDEX IF NOT EXISTS idx_sess_converted  ON sessions_clean (is_converted);
CREATE INDEX IF NOT EXISTS idx_sess_abandon    ON sessions_clean (abandon_stage);
CREATE INDEX IF NOT EXISTS idx_sess_tod        ON sessions_clean (time_of_day);
CREATE INDEX IF NOT EXISTS idx_sess_date       ON sessions_clean (session_date);
CREATE INDEX IF NOT EXISTS idx_events_session  ON events_clean (session_id);
CREATE INDEX IF NOT EXISTS idx_events_step     ON events_clean (step_index);
CREATE INDEX IF NOT EXISTS idx_events_name     ON events_clean (event_name);
CREATE INDEX IF NOT EXISTS idx_orders_session  ON orders_clean (session_id);
CREATE INDEX IF NOT EXISTS idx_orders_device   ON orders_clean (device_type);

-- ============================================================================
-- Business views - the layer Power BI / Excel / ad-hoc SQL connect to
-- ============================================================================

-- Seven-step funnel counts. Percentages are added by the query layer because
-- window functions over a UNION view behave differently across engines.
CREATE VIEW v_funnel AS
SELECT 0 AS step_order, 'Session start' AS step_name, COUNT(*) AS sessions_reached
FROM sessions_clean
UNION ALL
SELECT 1, 'Product view', SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END) FROM sessions_clean
UNION ALL
SELECT 2, 'Add to cart', SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END) FROM sessions_clean
UNION ALL
SELECT 3, 'Checkout started', SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END) FROM sessions_clean
UNION ALL
SELECT 4, 'Shipping details completed', SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END) FROM sessions_clean
UNION ALL
SELECT 5, 'Payment details completed', SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END) FROM sessions_clean
UNION ALL
SELECT 6, 'Order placed', SUM(CASE WHEN max_step >= 6 THEN 1 ELSE 0 END) FROM sessions_clean;

-- Sessions that entered checkout - the denominator for checkout completion
CREATE VIEW v_checkout AS
SELECT * FROM sessions_clean WHERE max_step >= 3;

-- Sessions that added to cart but did not purchase
CREATE VIEW v_abandoned AS
SELECT * FROM sessions_clean WHERE is_converted = 0;

-- Sessions that reached the payment page
CREATE VIEW v_payment AS
SELECT * FROM sessions_clean WHERE max_step >= 5;

-- Daily demand / conversion trend
CREATE VIEW v_daily AS
SELECT session_date,
       COUNT(*)                                                      AS sessions,
       SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)                AS carts,
       SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                AS checkouts,
       SUM(is_converted)                                             AS orders,
       ROUND(100.0 * AVG(is_converted), 2)                           AS conversion_pct,
       ROUND(SUM(order_value), 2)                                    AS revenue_inr,
       ROUND(SUM(revenue_at_risk), 2)                                AS revenue_at_risk_inr
FROM sessions_clean
GROUP BY session_date;

-- Category x device performance
CREATE VIEW v_category_device AS
SELECT primary_category,
       device_type,
       COUNT(*)                                                      AS sessions,
       SUM(is_converted)                                             AS orders,
       ROUND(100.0 * AVG(is_converted), 2)                           AS conversion_pct,
       ROUND(AVG(cart_value), 2)                                     AS avg_cart_value_inr,
       ROUND(SUM(order_value), 2)                                    AS revenue_inr,
       ROUND(SUM(revenue_at_risk), 2)                                AS revenue_at_risk_inr
FROM sessions_clean
GROUP BY primary_category, device_type;

-- Specified abandonment reasons (survey non-responses excluded from the
-- denominator, but still counted in v_abandoned)
CREATE VIEW v_reason_shares AS
SELECT abandon_stage,
       abandon_reason,
       COUNT(*) AS responses
FROM v_abandoned
WHERE abandon_reason <> 'not_specified'
GROUP BY abandon_stage, abandon_reason;

-- Step reach by device, wide format
CREATE VIEW v_step_device AS
SELECT device_type,
       COUNT(*)                                                      AS sessions,
       SUM(CASE WHEN max_step >= 1 THEN 1 ELSE 0 END)                AS product_view,
       SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END)                AS add_to_cart,
       SUM(CASE WHEN max_step >= 3 THEN 1 ELSE 0 END)                AS checkout_start,
       SUM(CASE WHEN max_step >= 4 THEN 1 ELSE 0 END)                AS shipping_details,
       SUM(CASE WHEN max_step >= 5 THEN 1 ELSE 0 END)                AS payment_details,
       SUM(CASE WHEN max_step >= 6 THEN 1 ELSE 0 END)                AS order_placed
FROM sessions_clean
GROUP BY device_type;
