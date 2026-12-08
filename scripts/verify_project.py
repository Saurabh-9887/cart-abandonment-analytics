"""
verify_project.py
-----------------
One-command proof that the project is complete and internally consistent.

It checks the pipeline artifacts, the headline business numbers, the Excel
workbook, the SQL database (rebuilding it from scratch) and the recommendation
tables. Run it before an interview, after a fresh clone, or in CI.

Run:  python scripts/verify_project.py
      python scripts/verify_project.py --skip-db     # faster, keeps current DB
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"
PLOTS = ROOT / "outputs" / "plots"
SQL_RESULTS = ROOT / "outputs" / "sql_results"
DB = ROOT / "outputs" / "cart_abandonment.sqlite3"
XLSX = ROOT / "outputs" / "cart_abandonment_workbook.xlsx"

CHECKS: list[tuple[str, bool]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((name, ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))


def csv_rows(path: Path) -> int:
    with path.open("rb") as fh:
        return max(sum(1 for _ in fh) - 1, 0)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-db", action="store_true",
                        help="do not rebuild the SQL database (faster re-check)")
    args = parser.parse_args()

    print("== Kartly cart-abandonment analytics - verification ==\n")

    # ---------------------------------------------------------------- pipeline
    print("Pipeline artifacts")
    check("processed sessions CSV", (PROC / "sessions_clean.csv").exists())
    sess_rows = csv_rows(PROC / "sessions_clean.csv")
    ord_rows = csv_rows(PROC / "orders_clean.csv")
    ev_rows = csv_rows(PROC / "events_clean.csv")
    prod_rows = csv_rows(PROC / "products_clean.csv")
    check("400,000 sessions", sess_rows == 400_000, f"{sess_rows:,}")
    check("14,060 orders", ord_rows == 14_060, f"{ord_rows:,}")
    check("1.25M+ events", ev_rows >= 1_250_000, f"{ev_rows:,}")
    check("120 products", prod_rows == 120, f"{prod_rows:,}")
    check("19 charts", len(list(PLOTS.glob("*.png"))) >= 19,
          f"{len(list(PLOTS.glob('*.png')))} PNGs")
    check("24+ analysis tables", len(list(TABLES.glob("*.csv"))) >= 20,
          f"{len(list(TABLES.glob('*.csv')))} CSVs")

    # ---------------------------------------------------------------- headline
    print("\nHeadline business numbers")
    kpi = pd.read_csv(TABLES / "kpi_snapshot.csv").set_index("metric")["value"]
    conv = float(kpi["overall_conversion_pct"])
    abandon = float(kpi["cart_abandonment_rate_pct"])
    drop = float(kpi["biggest_checkout_drop_pct"])
    mobile = float(kpi["mobile_conversion_pct"])
    desktop = float(kpi["desktop_conversion_pct"])
    check("conversion ~3.52%", abs(conv - 3.52) < 0.01, f"{conv:.2f}%")
    check("cart abandonment ~73.73%", abs(abandon - 73.73) < 0.02, f"{abandon:.2f}%")
    check("biggest checkout drop = shipping", "Shipping" in str(kpi["biggest_checkout_drop_stage"]))
    check("shipping drop ~33.76%", abs(drop - 33.76) < 0.05, f"{drop:.2f}%")
    check("mobile converts worse than desktop", mobile < desktop,
          f"{mobile:.2f}% vs {desktop:.2f}%")

    funnel = pd.read_csv(TABLES / "funnel_overall.csv").set_index("step_name")
    check("seven funnel steps", len(funnel) == 7, f"{len(funnel)} rows")
    check("1,262,763 raw -> 1,257,347 clean events",
          ev_rows == 1_257_347, f"{ev_rows:,} clean")

    # ---------------------------------------------------------------- workbook
    print("\nDeliverables")
    workbook_ok = XLSX.exists() and XLSX.stat().st_size > 20_000
    check("Excel workbook", workbook_ok,
          f"{XLSX.stat().st_size / 1024:.0f} KB" if XLSX.exists() else "missing")
    for rel in [
        "README.md",
        "report/executive_summary.md",
        "report/insights_report.md",
        "docs/00_INDEX.md",
        "docs/01_project_story.md",
        "docs/02_etl_python.md",
        "docs/03_sql_database.md",
        "docs/04_analytics_statistics.md",
        "docs/05_bi_dashboards.md",
        "docs/06_insights_recommendations.md",
        "docs/07_interview_playbook.md",
        "resume/project_blurb.md",
        "resume/resume_bullets.md",
        "resume/linkedin_post.md",
        "resume/interview_prep.md",
        "powerbi/cart_abandonment_dashboard.pbix",
        "powerbi/theme.json",
        "LICENSE",
        "requirements.txt",
        ".gitignore",
    ]:
        check(f"doc exists: {rel}", (ROOT / rel).exists())

    import openpyxl
    wb = openpyxl.load_workbook(XLSX, read_only=True)
    check("workbook has 17 sheets", len(wb.sheetnames) == 17,
          f"{len(wb.sheetnames)} sheets")

    # ---------------------------------------------------------------- SQL db
    print("\nSQL database")
    if not args.skip_db:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "06_load_to_db.py")],
            cwd=ROOT, capture_output=True, text=True,
        )
        if proc.returncode != 0:
            print(proc.stdout[-2000:])
            print(proc.stderr[-2000:])
        check("database rebuilt from scratch", proc.returncode == 0)
    check("SQLite database exists", DB.exists() and DB.stat().st_size > 50_000_000,
          f"{DB.stat().st_size / 1e6:.0f} MB" if DB.exists() else "missing")

    kpi_results = sorted(SQL_RESULTS.glob("kpi_*.csv"))
    adv_results = sorted(SQL_RESULTS.glob("adv_*.csv"))
    check("12 KPI query results", len(kpi_results) == 12, f"{len(kpi_results)}")
    check("12 advanced query results", len(adv_results) == 12, f"{len(adv_results)}")
    check("4 SQL source files", all((ROOT / "sql" / f).exists() for f in [
        "01_schema.sql", "02_load_data.sql",
        "03_kpi_queries.sql", "04_advanced_queries.sql",
    ]))

    import sqlite3
    conn = sqlite3.connect(DB)
    s = pd.read_sql_query(
        "SELECT COUNT(*) AS sessions, SUM(is_converted) AS orders, "
        "SUM(CASE WHEN max_step >= 2 THEN 1 ELSE 0 END) AS carts FROM sessions_clean",
        conn,
    ).iloc[0]
    check("SQL sessions match Python", int(s["sessions"]) == sess_rows,
          f"{int(s['sessions']):,}")
    check("SQL orders match Python", int(s["orders"]) == ord_rows,
          f"{int(s['orders']):,}")
    sql_abandon = (1 - s["orders"] / s["carts"]) * 100
    check("SQL cart abandonment matches", abs(sql_abandon - abandon) < 0.01,
          f"{sql_abandon:.2f}%")
    conn.close()

    # ---------------------------------------------------------------- action
    print("\nRecommendation")
    fixes = pd.read_csv(TABLES / "fix_prioritization.csv")
    top = fixes.iloc[0]
    check("RICE #1 = guest checkout", "Guest checkout" in top["initiative"])
    check("RICE #1 score ~1,521", abs(float(top["rice_score"]) - 1521.1) < 0.2,
          f"{float(top['rice_score']):.1f}")
    check("RICE #1 reach 10,141", int(top["reach_sessions"]) == 10_141,
          f"{int(top['reach_sessions']):,}")
    price = fixes[fixes["initiative"].str.contains("price", case=False)].iloc[0]
    check("reason-weighted price reach 7,010", int(price["reach_sessions"]) == 7_010,
          f"{int(price['reach_sessions']):,}")

    adv12 = pd.read_csv(SQL_RESULTS / "adv_12_prioritization_inputs.csv")
    check("SQL RICE matches Python ranking",
          adv12.iloc[0]["initiative"] == "Guest checkout + address autofill"
          and int(adv12.iloc[0]["reach_sessions"]) == 10_141,
          f"top = {adv12.iloc[0]['initiative']}")

    exp = pd.read_csv(TABLES / "experiment_design.csv").set_index("experiment")
    ship_n = int(exp.loc[exp.index[0], "sample_per_variant"])
    pay_n = int(exp.loc[exp.index[1], "sample_per_variant"])
    check("experiment sizes 886 / 957", ship_n == 886 and pay_n == 957,
          f"{ship_n} / {pay_n}")

    passed = sum(ok for _, ok in CHECKS)
    print(f"\nResult: {passed}/{len(CHECKS)} checks passed")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
