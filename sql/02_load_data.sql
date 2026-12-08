-- ============================================================================
-- 02_load_data.sql - Load the cleaned CSVs into MySQL (reference version)
-- MySQL 8.0+ : the CSV files must live in a folder allowed by secure_file_priv
-- (check:  SHOW VARIABLES LIKE 'secure_file_priv';  empty = anywhere allowed).
-- Recommended for beginners: use scripts/06_load_to_db.py instead - it loads
-- SQLite by default (zero install) and MySQL when a server is configured.
--
-- NOTE: LOAD DATA LOCAL INFILE needs a LITERAL path - replace the folder below
-- in EVERY statement with the absolute path to this project's data/processed
-- folder (forward slashes, no quotes around the whole statement).
--
-- Run in the mysql CLI (Workbench blocks LOCAL INFILE) as:
--   mysql --local-infile=1 -u root -p cart_abandonment < sql/01_schema.sql
--   mysql --local-infile=1 -u root -p cart_abandonment < sql/02_load_data.sql
-- ============================================================================

SET GLOBAL local_infile = 1;

-- ----------------------------------------------------------------------------
-- products_clean (120 rows) - load first, it is the dimension
-- ----------------------------------------------------------------------------
LOAD DATA LOCAL INFILE 'C:/path/to/cart-abandonment-analytics/data/processed/products_clean.csv'
INTO TABLE products_clean
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '\\'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(product_id, product_name, category, price, rating, stock);

-- ----------------------------------------------------------------------------
-- sessions_clean (400,000 rows) - session-grain fact, drives the funnel
-- ----------------------------------------------------------------------------
LOAD DATA LOCAL INFILE 'C:/path/to/cart-abandonment-analytics/data/processed/sessions_clean.csv'
INTO TABLE sessions_clean
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '\\'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(session_id, visitor_id, session_start, device_type, browser, traffic_source,
 city, state, is_new_visitor, primary_category, landing_page, cart_value,
 shipping_fee, delivery_days_estimate, payment_method, payment_attempts,
 payment_error, max_step, last_step_name, abandon_stage, abandon_reason,
 is_converted, @order_id, order_value, order_status, revenue_realized,
 n_events, duration_sec, revenue_at_risk, time_of_day, day_of_week, day_name,
 is_weekend, session_hour, session_date, month, month_name, week)
SET order_id = NULLIF(@order_id, '');

-- ----------------------------------------------------------------------------
-- orders_clean (14,060 rows)
-- ----------------------------------------------------------------------------
LOAD DATA LOCAL INFILE 'C:/path/to/cart-abandonment-analytics/data/processed/orders_clean.csv'
INTO TABLE orders_clean
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '\\'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(order_id, session_id, order_timestamp, order_value, item_count, payment_method,
 shipping_fee, discount_amount, city, state, device_type, primary_category,
 is_first_order, order_status);

-- ----------------------------------------------------------------------------
-- events_clean (1,257,347 rows) - load last; it is the largest file
-- The CSV column order differs from the table, so the list below is explicit.
-- ----------------------------------------------------------------------------
LOAD DATA LOCAL INFILE 'C:/path/to/cart-abandonment-analytics/data/processed/events_clean.csv'
INTO TABLE events_clean
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '\\'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(session_id, event_timestamp, event_name, step_index, product_id, category,
 price, quantity, event_id, line_value);

-- ----------------------------------------------------------------------------
-- Sanity checks - must match the Python pipeline
-- ----------------------------------------------------------------------------
SELECT 'sessions' AS table_name, COUNT(*) AS rows_loaded FROM sessions_clean
UNION ALL SELECT 'events', COUNT(*) FROM events_clean
UNION ALL SELECT 'orders', COUNT(*) FROM orders_clean
UNION ALL SELECT 'products', COUNT(*) FROM products_clean;

-- Expect: 400,000 sessions / 1,257,347 events / 14,060 orders / 120 products
SELECT ROUND(100.0 * SUM(is_converted) / COUNT(*), 2) AS conversion_pct,
       ROUND(100.0 * SUM(CASE WHEN max_step >= 2 AND is_converted = 0
                             THEN 1 ELSE 0 END)
             / NULLIF(SUM(max_step >= 2), 0), 2)          AS cart_abandonment_pct
FROM sessions_clean;

-- Expect: 3.52% conversion / 73.73% cart abandonment
