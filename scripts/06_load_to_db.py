"""
06_load_to_db.py
----------------
Builds a real analytical database from the cleaned CSVs and runs every query in
sql/03_kpi_queries.sql and sql/04_advanced_queries.sql, writing each result to
outputs/sql_results/.

  - Default backend: SQLite (embedded, zero config) - always works.
  - MySQL backend: set environment variables to point at a MySQL 8 server and
    the same schema + queries run unchanged:
        CART_MYSQL_HOST, CART_MYSQL_USER, CART_MYSQL_PASSWORD,
        CART_MYSQL_DB (default: cart_abandonment)

Run:  python scripts/06_load_to_db.py
"""
from __future__ import annotations

import os
import re
import sqlite3
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "outputs" / "sql_results"

QUERY_FILES = ["03_kpi_queries.sql", "04_advanced_queries.sql"]
TABLES = [
    ("products_clean", "products_clean.csv"),
    ("sessions_clean", "sessions_clean.csv"),
    ("orders_clean", "orders_clean.csv"),
    ("events_clean", "events_clean.csv"),
]
VIEWS = [
    "v_funnel", "v_checkout", "v_abandoned", "v_payment",
    "v_daily", "v_category_device", "v_reason_shares", "v_step_device",
]
CHUNKSIZE = 100_000


def connect():
    host = os.environ.get("CART_MYSQL_HOST")
    if host:
        import pymysql
        print("Using MySQL backend")
        conn = pymysql.connect(
            host=host,
            user=os.environ.get("CART_MYSQL_USER", "root"),
            password=os.environ.get("CART_MYSQL_PASSWORD", ""),
            database=os.environ.get("CART_MYSQL_DB", "cart_abandonment"),
            charset="utf8mb4",
            local_infile=True,
        )
        return conn, "mysql"
    db = ROOT / "outputs" / "cart_abandonment.sqlite3"
    print(f"Using SQLite backend -> {db}")
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA journal_mode=OFF")
    conn.execute("PRAGMA synchronous=OFF")
    conn.execute("PRAGMA temp_store=MEMORY")
    return conn, "sqlite"


def cursor(conn, backend: str):
    return conn.cursor() if backend == "mysql" else conn


def reset_db(conn, backend: str) -> None:
    cur = cursor(conn, backend)
    for view in VIEWS:
        cur.execute(f"DROP VIEW IF EXISTS {view}")
    for table, _ in TABLES:
        cur.execute(f"DROP TABLE IF EXISTS {table}")
    conn.commit()
    print("existing tables/views dropped")


def split_statements(sql_text: str) -> list[str]:
    lines = [line for line in sql_text.splitlines() if not line.strip().startswith("--")]
    return [s.strip() for s in re.split(r";\s*\n", "\n".join(lines)) if s.strip()]


def load_schema(conn, backend: str) -> list[str]:
    schema = (SQL_DIR / "01_schema.sql").read_text(encoding="utf-8")
    statements = split_statements(schema)
    table_stmts = [s for s in statements if not s.upper().startswith("CREATE INDEX")]
    index_stmts = [s for s in statements if s.upper().startswith("CREATE INDEX")]
    cur = cursor(conn, backend)
    for stmt in table_stmts:
        cur.execute(stmt)
    conn.commit()
    print(f"01_schema.sql applied ({len(table_stmts)} tables/views)")
    return index_stmts


def create_indexes(conn, backend: str, index_stmts: list[str]) -> None:
    cur = cursor(conn, backend)
    for stmt in index_stmts:
        if backend == "mysql":
            stmt = stmt.replace("CREATE INDEX IF NOT EXISTS", "CREATE INDEX")
        cur.execute(stmt)
    conn.commit()
    print(f"{len(index_stmts)} indexes created")


def table_columns(conn, backend: str, table: str) -> list[str]:
    cur = cursor(conn, backend)
    if backend == "sqlite":
        return [r[1] for r in cur.execute(f"PRAGMA table_info({table})")]
    cur.execute(f"SHOW COLUMNS FROM {table}")
    return [r[0] for r in cur.fetchall()]


def bulk_load(conn, backend: str, table: str, csv_name: str) -> int:
    path = PROC / csv_name
    table_cols = table_columns(conn, backend, table)
    cols = [c for c in pd.read_csv(path, nrows=1).columns if c in table_cols]
    ph = ",".join(["%s" if backend == "mysql" else "?"] * len(cols))
    sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({ph})"
    cur = cursor(conn, backend)
    total = 0
    started = time.time()
    for chunk in pd.read_csv(path, chunksize=CHUNKSIZE, usecols=cols, low_memory=False):
        rows = chunk.where(pd.notna(chunk), None).values.tolist()
        cur.executemany(sql, rows)
        total += len(rows)
        print(f"  {table}: {total:>9,} rows", end="\r")
    conn.commit()
    print(f"  {table}: {total:>9,} rows | {time.time() - started:.1f}s")
    return total


def run_query_file(conn, backend: str, fname: str) -> int:
    text = (SQL_DIR / fname).read_text(encoding="utf-8")
    target = None
    buf: list[str] = []
    count = 0
    for line in text.splitlines():
        m = re.match(r"--\s*=>\s*(\S+)", line)
        if m:
            target = ROOT / m.group(1)
            continue
        if line.strip().startswith("--") or not line.strip():
            continue
        buf.append(line)
        if line.rstrip().endswith(";"):
            stmt = "\n".join(buf).rstrip()
            buf = []
            if target is None:
                raise RuntimeError(f"{fname}: query without '-- => output.csv' marker:\n{stmt}")
            target.parent.mkdir(parents=True, exist_ok=True)
            df = pd.read_sql_query(stmt, conn)
            df.to_csv(target, index=False)
            print(f"  {target.name:<42} {len(df):>5,} rows | {df.shape[1]:>2} cols")
            count += 1
            target = None
    if buf:
        raise RuntimeError(f"{fname}: unfinished SQL statement at end of file")
    return count


def integrity_checks(conn) -> None:
    print("\nIntegrity checks")
    sess = pd.read_sql_query(
        "SELECT COUNT(*) AS sessions, SUM(is_converted) AS orders, "
        "SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END) AS carts "
        "FROM sessions_clean", conn).iloc[0]
    orders = pd.read_sql_query("SELECT COUNT(*) AS orders FROM orders_clean", conn).iloc[0, 0]
    funnel = pd.read_sql_query("SELECT sessions_reached FROM v_funnel ORDER BY step_order", conn)
    event_funnel = pd.read_sql_query(
        "SELECT step_index, COUNT(DISTINCT session_id) AS n "
        "FROM events_clean GROUP BY step_index ORDER BY step_index", conn)
    diff = (funnel["sessions_reached"].values - event_funnel["n"].values)
    max_diff = int(abs(diff).max())
    max_var_pct = float(abs(diff).max() / sess["sessions"] * 100)
    cart_abandon = (1 - sess["orders"] / sess["carts"]) * 100
    print(f"  sessions                 : {int(sess['sessions']):,}")
    print(f"  orders (session / orders) : {int(sess['orders']):,} / {int(orders):,}")
    print(f"  cart abandonment         : {cart_abandon:.2f}%")
    print(f"  event/session funnel diff : {max_diff:,} sessions ({max_var_pct:.3f}%)")
    print("    cause: corrupt event timestamps dropped; max_step stays authoritative")
    assert int(sess["orders"]) == int(orders), "order counts disagree"
    assert max_var_pct < 0.05, "event funnel and session funnel disagree by more than 0.05%"
    print("  all integrity checks passed")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn, backend = connect()
    try:
        reset_db(conn, backend)
        index_stmts = load_schema(conn, backend)
        total = 0
        for table, csv_name in TABLES:
            total += bulk_load(conn, backend, table, csv_name)
        print(f"Loaded {total:,} rows across {len(TABLES)} tables")
        create_indexes(conn, backend, index_stmts)
        for fname in QUERY_FILES:
            print(f"\nRunning {fname}")
            n = run_query_file(conn, backend, fname)
            print(f"  -> {n} query results written")
        integrity_checks(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
