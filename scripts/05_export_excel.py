"""
05_export_excel.py
------------------
Build a single, presentation-ready Excel workbook from the analysis outputs:
`outputs/cart_abandonment_workbook.xlsx`.

Sheets (17)
------------
Cover            - project metadata, headline numbers, data caveat
KPI Snapshot     - every headline KPI
Funnel Overall   - seven-step funnel with drop-off
By Device        - funnel split by device
By Category      - funnel split by category
By Time of Day   - funnel split by time bucket
Abandon Reasons  - exit-survey reasons by funnel stage
Payments         - payment-method success and failure reasons
Revenue at Risk  - abandoned value by stage
Fix Priorities   - RICE-ranked product fixes
Experiments      - pre-registered test design
Data Quality     - every cleaning audit row
SQL Executive / Funnel / Payments / Confidence / Pareto
                 - selected SQL query outputs for reviewers

Run `scripts/06_load_to_db.py` first: this workbook reads the SQL result CSVs.

Run:  python scripts/05_export_excel.py
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "outputs" / "tables"
SQL_RESULTS = ROOT / "outputs" / "sql_results"
OUT = ROOT / "outputs" / "cart_abandonment_workbook.xlsx"

NAVY = "1B4965"
ORANGE = "E76F51"
LIGHT = "F1F5F9"
WHITE = "FFFFFF"


def read_table(name: str) -> pd.DataFrame:
    path = TABLES / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing - run scripts/04_funnel_analytics.py first"
        )
    return pd.read_csv(path)


def read_sql(name: str) -> pd.DataFrame:
    path = SQL_RESULTS / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing - run scripts/06_load_to_db.py first"
        )
    return pd.read_csv(path)


def style_sheet(ws, df: pd.DataFrame, title: str) -> None:
    """Apply a consistent header, banding, freeze pane and autofilter."""
    ws.insert_rows(1, 2)
    ws["A1"] = title
    ws["A1"].font = Font(size=14, bold=True, color=NAVY)
    ws["A1"].alignment = Alignment(vertical="center")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(1, df.shape[1]))
    ws.row_dimensions[1].height = 24

    header_row = 3
    thin = Side(style="thin", color="DEE2E6")
    for col_idx, col_name in enumerate(df.columns, start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=col_name)
        cell.font = Font(bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(bottom=thin)
    ws.row_dimensions[header_row].height = 30

    for row_idx in range(len(df)):
        fill = PatternFill("solid", fgColor=LIGHT) if row_idx % 2 else None
        for col_idx in range(1, df.shape[1] + 1):
            cell = ws.cell(row=header_row + 1 + row_idx, column=col_idx)
            cell.border = Border(bottom=thin)
            if fill is not None:
                cell.fill = fill

    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    ws.auto_filter.ref = (
        f"A{header_row}:{get_column_letter(df.shape[1])}{header_row + len(df)}"
    )

    for col_idx, col_name in enumerate(df.columns, start=1):
        values = df[col_name].astype(str)
        width = max(len(str(col_name)), int(values.str.len().max() if len(values) else 0))
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(width + 2, 10), 52)


def number_formats(df: pd.DataFrame) -> dict[str, str]:
    """Pick a display format per column from its name and values."""
    formats: dict[str, str] = {}
    for col in df.columns:
        lower = col.lower()
        if lower.endswith("_pct") or lower.endswith("_pct_of_previous") or "share" in lower:
            formats[col] = "0.00"
        elif lower.endswith("_inr") or lower in {"revenue", "gmv", "order_value"}:
            formats[col] = '#,##0'
        elif lower.endswith("_pp"):
            formats[col] = "0.00"
        elif "rice" in lower:
            formats[col] = "0.0"
    return formats


def write_sheet(writer: pd.ExcelWriter, df: pd.DataFrame, sheet: str, title: str) -> None:
    df.to_excel(writer, sheet_name=sheet, index=False, startrow=0)
    ws = writer.sheets[sheet]
    style_sheet(ws, df, title)
    for col_idx, col in enumerate(df.columns, start=1):
        fmt = number_formats(df).get(col)
        if not fmt:
            continue
        for row in range(4, 4 + len(df)):
            ws.cell(row=row, column=col_idx).number_format = fmt


def write_cover(writer: pd.ExcelWriter) -> None:
    ws = writer.book.create_sheet("Cover", 0)
    kpi = read_table("kpi_snapshot").set_index("metric")["value"]
    rows = [
        ("Kartly Checkout Funnel & Cart Abandonment", ""),
        ("", ""),
        ("Prepared by", "Saurabh - Data Analyst portfolio project"),
        ("Generated", datetime.now().strftime("%d %b %Y, %H:%M")),
        ("Dataset", "Synthetic clickstream calibrated to public D2C benchmarks"),
        ("Data caveat", "Not real Kartly/company data; see README and docs/01_project_story.md"),
        ("", ""),
        ("Headline metric", "Value"),
        ("Sessions analysed", f"{int(float(kpi['total_sessions'])):,}"),
        ("Orders", f"{int(float(kpi['orders'])):,}"),
        ("Conversion rate", f"{float(kpi['overall_conversion_pct']):.2f}%"),
        ("Cart abandonment rate", f"{float(kpi['cart_abandonment_rate_pct']):.2f}%"),
        ("Checkout completion", f"{float(kpi['checkout_completion_pct']):.2f}%"),
        ("Average order value", f"INR {float(kpi['avg_order_value_inr']):,.0f}"),
        ("Abandoned cart value", f"INR {float(kpi['abandoned_cart_value_inr']):,.0f}"),
        ("Biggest checkout drop", f"{kpi['biggest_checkout_drop_stage']} ({float(kpi['biggest_checkout_drop_pct']):.1f}%)"),
        ("Mobile vs desktop conversion", f"{float(kpi['mobile_conversion_pct']):.2f}% vs {float(kpi['desktop_conversion_pct']):.2f}%"),
        ("", ""),
        ("Read next", "report/executive_summary.md -> report/insights_report.md"),
        ("Rebuild everything", "python scripts/verify_project.py"),
    ]
    for r, (label, value) in enumerate(rows, start=1):
        ws.cell(row=r, column=1, value=label)
        ws.cell(row=r, column=2, value=value)
    ws["A1"].font = Font(size=20, bold=True, color=NAVY)
    for r in (1, 8):
        for c in (1, 2):
            cell = ws.cell(row=r, column=c)
            cell.font = Font(bold=True, color=WHITE)
            cell.fill = PatternFill("solid", fgColor=NAVY if r == 1 else ORANGE)
    for r in range(1, len(rows) + 1):
        ws.cell(row=r, column=1).font = Font(
            bold=ws.cell(row=r, column=1).font.bold or r in (1, 8)
        )
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 72
    ws.sheet_view.showGridLines = False


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)

    sheets = [
        ("funnel_overall", "Funnel Overall", "Seven-step funnel: reach and drop-off"),
        ("funnel_by_device", "By Device", "Funnel by device: where mobile leaks"),
        ("funnel_by_category", "By Category", "Funnel by product category"),
        ("funnel_by_time_of_day", "By Time of Day", "Funnel by time of day"),
        ("abandon_reasons", "Abandon Reasons", "Exit-survey reasons by funnel stage"),
        ("payment_performance", "Payments", "Payment-method success and top failure"),
        ("lost_revenue_by_step", "Revenue at Risk", "Abandoned cart value by stage"),
        ("fix_prioritization", "Fix Priorities", "RICE-ranked product fixes"),
        ("experiment_design", "Experiments", "Pre-registered test design"),
        ("data_quality_report", "Data Quality", "Every cleaning audit row"),
    ]

    with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
        write_cover(writer)

        kpi = read_table("kpi_snapshot").rename(columns={"metric": "Metric", "value": "Value", "unit": "Unit"})
        write_sheet(writer, kpi, "KPI Snapshot", "Headline KPIs")

        for name, sheet, title in sheets:
            write_sheet(writer, read_table(name), sheet, title)

        sql_highlights = [
            ("kpi_01_executive_kpis", "SQL Executive"),
            ("kpi_02_funnel_overall", "SQL Funnel"),
            ("kpi_09_payment_performance", "SQL Payments"),
            ("adv_02_step_conversion_ci", "SQL Confidence"),
            ("adv_08_revenue_at_risk_pareto", "SQL Pareto"),
        ]
        for name, sheet in sql_highlights:
            write_sheet(writer, read_sql(name), sheet, f"SQL output: {name}")

    print(f"workbook written -> {OUT}")
    print(f"  {OUT.stat().st_size / 1024:.0f} KB, {len(sheets) + 1 + len(sql_highlights) + 1} sheets")


if __name__ == "__main__":
    main()
