from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

NAVY_HEADER_FILL = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
SECTION_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
SUBHEADER_FILL = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
ZEBRA_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
TOTAL_FILL = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")

GREEN_FILL = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
GREEN_FONT = Font(color="166534", bold=True, name="Calibri", size=10)
AMBER_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
AMBER_FONT = Font(color="92400E", bold=True, name="Calibri", size=10)
RED_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
RED_FONT = Font(color="991B1B", bold=True, name="Calibri", size=10)
BLUE_FILL = PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid")
BLUE_FONT = Font(color="1E40AF", bold=True, name="Calibri", size=10)

TITLE_FONT = Font(name="Calibri", size=15, bold=True, color="0F172A")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="475569")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=10, color="0F172A")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")

THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

CURRENCY_FMT = "$#,##0.00"
INT_FMT = "#,##0"
PCT_FMT = "0.00%"


def _style_header_row(ws, row_idx: int, col_count: int, fill=NAVY_HEADER_FILL):
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = fill
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 24


def _style_data_row(ws, row_idx: int, col_count: int, is_zebra: bool = False):
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.font = BODY_FONT
        cell.border = THIN_BORDER
        if is_zebra:
            cell.fill = ZEBRA_FILL
        if cell.alignment is None or cell.alignment.vertical is None:
            cell.alignment = Alignment(vertical="center")
    ws.row_dimensions[row_idx].height = 20


def _style_total_row(ws, row_idx: int, col_count: int):
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = TOTAL_FILL
        cell.font = BOLD_FONT
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 22


def _autofit_columns(ws, min_width: int = 12, max_width: int = 44):
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column)
        max_len = 0
        for cell in col_cells:
            val = cell.value
            if val is None:
                continue
            text = str(val)
            # Don't expand hugely for formulas
            if text.startswith("="):
                text = "$123,456.78"
            max_len = max(max_len, len(text))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_len + 4, max_width))


def generate_excel_report(
    output_path: Path,
    run_id: str,
    generated_at: datetime,
    sales_analytics: Dict[str, Any],
    inventory_report: Dict[str, Any],
    data_quality: Dict[str, Any],
) -> Path:
    """Generate the 5-sheet EcomFlow operational Excel workbook."""
    wb = Workbook()

    # ==========================================================
    # SHEET 1: EXECUTIVE SUMMARY
    # ==========================================================
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"
    ws_exec.views.sheetView[0].showGridLines = True

    ws_exec["A1"] = "EcomFlow — Operational & Inventory Executive Summary"
    ws_exec["A1"].font = TITLE_FONT
    ws_exec["A2"] = (
        f"Run ID: {run_id}   |   Generated: {generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}"
    )
    ws_exec["A2"].font = SUBTITLE_FONT

    ws_exec["A4"] = "Metric"
    ws_exec["B4"] = "Value"
    ws_exec["C4"] = "Notes"
    _style_header_row(ws_exec, 4, 3)

    inv_items = inventory_report.get("items", [])
    inv_last_row = 1 + len(inv_items)
    prod_sales = sales_analytics.get("revenue_by_product", [])
    prod_last_row = 2 + len(prod_sales)

    # Use live Excel formulas where rows exist, fallback to numeric literals if empty
    rev_formula = (
        f"=SUM('Sales Analysis'!F3:F{prod_last_row})"
        if prod_sales
        else sales_analytics.get("total_revenue", 0.0)
    )
    units_formula = (
        f"=SUM('Sales Analysis'!D3:D{prod_last_row})"
        if prod_sales
        else sales_analytics.get("units_sold", 0)
    )
    low_stock_formula = (
        f'=COUNTIF(\'Inventory Report\'!I2:I{inv_last_row},"Low Stock")'
        if inv_items
        else inventory_report.get("low_stock_count", 0)
    )
    oos_formula = (
        f'=COUNTIF(\'Inventory Report\'!I2:I{inv_last_row},"Out of Stock")'
        f'+COUNTIF(\'Inventory Report\'!I2:I{inv_last_row},"Oversold / Discrepancy")'
        if inv_items
        else inventory_report.get("out_of_stock_count", 0)
    )

    kpi_rows = [
        ("Total Revenue", rev_formula, CURRENCY_FMT, "Sum of valid order line revenue"),
        ("Orders Processed", sales_analytics.get("total_orders", 0), INT_FMT, "Unique valid orders processed"),
        ("Units Sold", units_formula, INT_FMT, "Total valid units sold across all channels"),
        ("Average Order Value", "=IF(B6>0,B5/B6,0)", CURRENCY_FMT, "Total Revenue / Orders Processed"),
        ("Low-Stock Products", low_stock_formula, INT_FMT, "SKUs at or below reorder threshold (>0 stock)"),
        ("Out-of-Stock Products", oos_formula, INT_FMT, "SKUs with 0 closing stock (includes oversold)"),
        (
            "Inventory Discrepancies",
            inventory_report.get("discrepancy_count", 0),
            INT_FMT,
            "SKUs where valid orders exceeded opening stock",
        ),
        (
            "Valid Records Processed",
            data_quality.get("valid_rows", 0),
            INT_FMT,
            "Combined valid rows across uploaded CSVs",
        ),
        (
            "Rejected / Invalid Records",
            data_quality.get("invalid_rows", 0),
            INT_FMT,
            "Rows excluded due to validation or duplicate rules",
        ),
    ]

    for idx, (label, val, num_fmt, note) in enumerate(kpi_rows, start=5):
        ws_exec.cell(row=idx, column=1, value=label)
        val_cell = ws_exec.cell(row=idx, column=2, value=val)
        val_cell.number_format = num_fmt
        val_cell.alignment = Alignment(horizontal="right", vertical="center")
        ws_exec.cell(row=idx, column=3, value=note)
        _style_data_row(ws_exec, idx, 3, is_zebra=(idx % 2 == 0))
        ws_exec.cell(row=idx, column=1).font = BOLD_FONT

    ws_exec.freeze_panes = "A5"
    _autofit_columns(ws_exec, min_width=18, max_width=52)

    # ==========================================================
    # SHEET 2: SALES ANALYSIS
    # ==========================================================
    ws_sales = wb.create_sheet(title="Sales Analysis")

    # Section 1: Product-wise Sales
    ws_sales["A1"] = "Product-Wise Sales Performance"
    ws_sales["A1"].font = SECTION_FONT
    for c in range(1, 9):
        ws_sales.cell(row=1, column=c).fill = SECTION_FILL

    prod_headers = [
        "Product ID",
        "Product Name",
        "Category",
        "Units Sold",
        "Orders",
        "Revenue",
        "Estimated Profit",
        "Profit Margin",
    ]
    for c, h in enumerate(prod_headers, start=1):
        ws_sales.cell(row=2, column=c, value=h)
    _style_header_row(ws_sales, 2, len(prod_headers))

    row_cursor = 3
    for i, item in enumerate(prod_sales):
        ws_sales.cell(row=row_cursor, column=1, value=item["product_id"])
        ws_sales.cell(row=row_cursor, column=2, value=item["product_name"])
        ws_sales.cell(row=row_cursor, column=3, value=item["category"])
        c_units = ws_sales.cell(row=row_cursor, column=4, value=item["units_sold"])
        c_units.number_format = INT_FMT
        c_orders = ws_sales.cell(row=row_cursor, column=5, value=item["orders_count"])
        c_orders.number_format = INT_FMT
        c_rev = ws_sales.cell(row=row_cursor, column=6, value=item["revenue"])
        c_rev.number_format = CURRENCY_FMT
        c_prof = ws_sales.cell(row=row_cursor, column=7, value=item["estimated_profit"])
        c_prof.number_format = CURRENCY_FMT
        c_margin = ws_sales.cell(
            row=row_cursor, column=8, value=item["profit_margin_pct"] / 100.0
        )
        c_margin.number_format = PCT_FMT
        _style_data_row(ws_sales, row_cursor, len(prod_headers), is_zebra=(i % 2 == 1))
        row_cursor += 1

    if prod_sales:
        ws_sales.cell(row=row_cursor, column=1, value="TOTAL")
        ws_sales.cell(row=row_cursor, column=4, value=f"=SUM(D3:D{row_cursor - 1})").number_format = INT_FMT
        ws_sales.cell(row=row_cursor, column=6, value=f"=SUM(F3:F{row_cursor - 1})").number_format = CURRENCY_FMT
        ws_sales.cell(row=row_cursor, column=7, value=f"=SUM(G3:G{row_cursor - 1})").number_format = CURRENCY_FMT
        _style_total_row(ws_sales, row_cursor, len(prod_headers))
        ws_sales.auto_filter.ref = f"A2:H{row_cursor - 1}"
        row_cursor += 2
    else:
        row_cursor += 1

    # Section 2: Category-wise Sales
    ws_sales.cell(row=row_cursor, column=1, value="Category-Wise Sales Performance").font = SECTION_FONT
    for c in range(1, 6):
        ws_sales.cell(row=row_cursor, column=c).fill = SECTION_FILL
    row_cursor += 1

    cat_headers = ["Category", "Units Sold", "Orders", "Revenue", "Revenue Share"]
    for c, h in enumerate(cat_headers, start=1):
        ws_sales.cell(row=row_cursor, column=c, value=h)
    _style_header_row(ws_sales, row_cursor, len(cat_headers))
    row_cursor += 1

    for i, cat in enumerate(sales_analytics.get("revenue_by_category", [])):
        ws_sales.cell(row=row_cursor, column=1, value=cat["category"])
        ws_sales.cell(row=row_cursor, column=2, value=cat["units_sold"]).number_format = INT_FMT
        ws_sales.cell(row=row_cursor, column=3, value=cat["orders_count"]).number_format = INT_FMT
        ws_sales.cell(row=row_cursor, column=4, value=cat["revenue"]).number_format = CURRENCY_FMT
        ws_sales.cell(
            row=row_cursor, column=5, value=cat["revenue_share_pct"] / 100.0
        ).number_format = PCT_FMT
        _style_data_row(ws_sales, row_cursor, len(cat_headers), is_zebra=(i % 2 == 1))
        row_cursor += 1

    row_cursor += 1

    # Section 3: Channel-wise Revenue
    ws_sales.cell(row=row_cursor, column=1, value="Channel-Wise Revenue").font = SECTION_FONT
    for c in range(1, 6):
        ws_sales.cell(row=row_cursor, column=c).fill = SECTION_FILL
    row_cursor += 1

    chan_headers = ["Sales Channel", "Units Sold", "Orders", "Revenue", "Revenue Share"]
    for c, h in enumerate(chan_headers, start=1):
        ws_sales.cell(row=row_cursor, column=c, value=h)
    _style_header_row(ws_sales, row_cursor, len(chan_headers))
    row_cursor += 1

    for i, ch in enumerate(sales_analytics.get("revenue_by_channel", [])):
        ws_sales.cell(row=row_cursor, column=1, value=ch["sales_channel"])
        ws_sales.cell(row=row_cursor, column=2, value=ch["units_sold"]).number_format = INT_FMT
        ws_sales.cell(row=row_cursor, column=3, value=ch["orders_count"]).number_format = INT_FMT
        ws_sales.cell(row=row_cursor, column=4, value=ch["revenue"]).number_format = CURRENCY_FMT
        ws_sales.cell(
            row=row_cursor, column=5, value=ch["revenue_share_pct"] / 100.0
        ).number_format = PCT_FMT
        _style_data_row(ws_sales, row_cursor, len(chan_headers), is_zebra=(i % 2 == 1))
        row_cursor += 1

    row_cursor += 1

    # Section 4: Daily Sales Trends
    ws_sales.cell(row=row_cursor, column=1, value="Daily Sales Trends").font = SECTION_FONT
    for c in range(1, 5):
        ws_sales.cell(row=row_cursor, column=c).fill = SECTION_FILL
    row_cursor += 1

    daily_headers = ["Date", "Orders", "Units Sold", "Revenue"]
    for c, h in enumerate(daily_headers, start=1):
        ws_sales.cell(row=row_cursor, column=c, value=h)
    _style_header_row(ws_sales, row_cursor, len(daily_headers))
    row_cursor += 1

    for i, pt in enumerate(sales_analytics.get("daily_sales_trends", [])):
        ws_sales.cell(row=row_cursor, column=1, value=pt["date"])
        ws_sales.cell(row=row_cursor, column=2, value=pt["orders_count"]).number_format = INT_FMT
        ws_sales.cell(row=row_cursor, column=3, value=pt["units_sold"]).number_format = INT_FMT
        ws_sales.cell(row=row_cursor, column=4, value=pt["revenue"]).number_format = CURRENCY_FMT
        _style_data_row(ws_sales, row_cursor, len(daily_headers), is_zebra=(i % 2 == 1))
        row_cursor += 1

    ws_sales.freeze_panes = "A3"
    _autofit_columns(ws_sales)

    # ==========================================================
    # SHEET 3: INVENTORY REPORT
    # ==========================================================
    ws_inv = wb.create_sheet(title="Inventory Report")
    inv_headers = [
        "Product ID",
        "Product Name",
        "Category",
        "Warehouse",
        "Opening Stock",
        "Units Sold",
        "Closing Stock",
        "Reorder Threshold",
        "Inventory Status",
        "Discrepancy Notes",
    ]
    for c, h in enumerate(inv_headers, start=1):
        ws_inv.cell(row=1, column=c, value=h)
    _style_header_row(ws_inv, 1, len(inv_headers))

    for idx, item in enumerate(inv_items, start=2):
        ws_inv.cell(row=idx, column=1, value=item["product_id"])
        ws_inv.cell(row=idx, column=2, value=item["product_name"])
        ws_inv.cell(row=idx, column=3, value=item["category"])
        ws_inv.cell(row=idx, column=4, value=item["warehouse"])
        ws_inv.cell(row=idx, column=5, value=item["opening_stock"]).number_format = INT_FMT
        ws_inv.cell(row=idx, column=6, value=item["units_sold"]).number_format = INT_FMT
        ws_inv.cell(row=idx, column=7, value=item["closing_stock"]).number_format = INT_FMT
        ws_inv.cell(row=idx, column=8, value=item["reorder_level"]).number_format = INT_FMT
        ws_inv.cell(row=idx, column=9, value=item["status"])
        ws_inv.cell(row=idx, column=10, value=item.get("discrepancy_note") or "")
        _style_data_row(ws_inv, idx, len(inv_headers), is_zebra=(idx % 2 == 1))

    if inv_items:
        total_row = len(inv_items) + 2
        ws_inv.cell(row=total_row, column=1, value="TOTAL")
        ws_inv.cell(row=total_row, column=5, value=f"=SUM(E2:E{total_row - 1})").number_format = INT_FMT
        ws_inv.cell(row=total_row, column=6, value=f"=SUM(F2:F{total_row - 1})").number_format = INT_FMT
        ws_inv.cell(row=total_row, column=7, value=f"=SUM(G2:G{total_row - 1})").number_format = INT_FMT
        _style_total_row(ws_inv, total_row, len(inv_headers))

        status_range = f"I2:I{total_row - 1}"
        ws_inv.conditional_formatting.add(
            status_range,
            CellIsRule(operator="equal", formula=['"In Stock"'], fill=GREEN_FILL, font=GREEN_FONT),
        )
        ws_inv.conditional_formatting.add(
            status_range,
            CellIsRule(operator="equal", formula=['"Low Stock"'], fill=AMBER_FILL, font=AMBER_FONT),
        )
        ws_inv.conditional_formatting.add(
            status_range,
            CellIsRule(operator="equal", formula=['"Out of Stock"'], fill=RED_FILL, font=RED_FONT),
        )
        ws_inv.conditional_formatting.add(
            status_range,
            CellIsRule(
                operator="equal",
                formula=['"Oversold / Discrepancy"'],
                fill=RED_FILL,
                font=RED_FONT,
            ),
        )
        ws_inv.auto_filter.ref = f"A1:J{total_row - 1}"

    ws_inv.freeze_panes = "A2"
    _autofit_columns(ws_inv)

    # ==========================================================
    # SHEET 4: RESTOCK ALERTS
    # ==========================================================
    ws_alerts = wb.create_sheet(title="Restock Alerts")
    alert_headers = [
        "Product ID",
        "Product Name",
        "Category",
        "Warehouse",
        "Available Stock",
        "Reorder Level",
        "Suggested Reorder Quantity",
        "Priority",
        "Status",
        "Notes",
    ]
    for c, h in enumerate(alert_headers, start=1):
        ws_alerts.cell(row=1, column=c, value=h)
    _style_header_row(ws_alerts, 1, len(alert_headers))

    alerts = inventory_report.get("restock_alerts", [])
    for idx, alert in enumerate(alerts, start=2):
        ws_alerts.cell(row=idx, column=1, value=alert["product_id"])
        ws_alerts.cell(row=idx, column=2, value=alert["product_name"])
        ws_alerts.cell(row=idx, column=3, value=alert["category"])
        ws_alerts.cell(row=idx, column=4, value=alert["warehouse"])
        ws_alerts.cell(row=idx, column=5, value=alert["available_stock"]).number_format = INT_FMT
        ws_alerts.cell(row=idx, column=6, value=alert["reorder_level"]).number_format = INT_FMT
        ws_alerts.cell(row=idx, column=7, value=alert["suggested_reorder_qty"]).number_format = INT_FMT
        ws_alerts.cell(row=idx, column=8, value=alert["priority"])
        ws_alerts.cell(row=idx, column=9, value=alert["status"])
        ws_alerts.cell(row=idx, column=10, value=alert.get("discrepancy_note") or "")
        _style_data_row(ws_alerts, idx, len(alert_headers), is_zebra=(idx % 2 == 1))

    if alerts:
        total_row = len(alerts) + 2
        ws_alerts.cell(row=total_row, column=1, value="TOTAL")
        ws_alerts.cell(
            row=total_row, column=7, value=f"=SUM(G2:G{total_row - 1})"
        ).number_format = INT_FMT
        _style_total_row(ws_alerts, total_row, len(alert_headers))

        priority_range = f"H2:H{total_row - 1}"
        ws_alerts.conditional_formatting.add(
            priority_range,
            CellIsRule(operator="equal", formula=['"Critical"'], fill=RED_FILL, font=RED_FONT),
        )
        ws_alerts.conditional_formatting.add(
            priority_range,
            CellIsRule(operator="equal", formula=['"High"'], fill=AMBER_FILL, font=AMBER_FONT),
        )
        ws_alerts.conditional_formatting.add(
            priority_range,
            CellIsRule(operator="equal", formula=['"Medium"'], fill=BLUE_FILL, font=BLUE_FONT),
        )
        ws_alerts.auto_filter.ref = f"A1:J{total_row - 1}"

    ws_alerts.freeze_panes = "A2"
    _autofit_columns(ws_alerts)

    # ==========================================================
    # SHEET 5: DATA QUALITY
    # ==========================================================
    ws_dq = wb.create_sheet(title="Data Quality")
    ws_dq["A1"] = "Data Quality & Validation Summary"
    ws_dq["A1"].font = TITLE_FONT

    ws_dq["A3"] = "Metric"
    ws_dq["B3"] = "Count"
    _style_header_row(ws_dq, 3, 2)

    dq_metrics = [
        ("Total Rows Received", data_quality.get("total_rows_received", 0)),
        ("Valid Rows", data_quality.get("valid_rows", 0)),
        ("Invalid Rows", data_quality.get("invalid_rows", 0)),
        ("Duplicate Records", data_quality.get("duplicate_records", 0)),
        ("Sales Rows Received", data_quality.get("sales_total_rows", 0)),
        ("Sales Valid Rows", data_quality.get("sales_valid_rows", 0)),
        ("Sales Invalid Rows", data_quality.get("sales_invalid_rows", 0)),
        ("Inventory Valid Rows", data_quality.get("inventory_valid_rows", 0)),
        ("Products Valid Rows", data_quality.get("products_valid_rows", 0)),
    ]
    for idx, (label, val) in enumerate(dq_metrics, start=4):
        ws_dq.cell(row=idx, column=1, value=label).font = BOLD_FONT
        c = ws_dq.cell(row=idx, column=2, value=val)
        c.number_format = INT_FMT
        _style_data_row(ws_dq, idx, 2, is_zebra=(idx % 2 == 1))

    err_start = 4 + len(dq_metrics) + 2
    ws_dq.cell(row=err_start - 1, column=1, value="Validation Errors & Warnings").font = SECTION_FONT
    for c in range(1, 6):
        ws_dq.cell(row=err_start - 1, column=c).fill = SECTION_FILL

    err_headers = ["Row Number", "Field", "Value", "Severity", "Message"]
    for c, h in enumerate(err_headers, start=1):
        ws_dq.cell(row=err_start, column=c, value=h)
    _style_header_row(ws_dq, err_start, len(err_headers))

    errors = data_quality.get("errors", [])
    for offset, err in enumerate(errors, start=1):
        r = err_start + offset
        ws_dq.cell(row=r, column=1, value=err.get("row_number") if err.get("row_number") is not None else "-")
        ws_dq.cell(row=r, column=2, value=err.get("field", ""))
        ws_dq.cell(row=r, column=3, value=err.get("value") or "")
        ws_dq.cell(row=r, column=4, value=err.get("severity", "error"))
        ws_dq.cell(row=r, column=5, value=err.get("message", ""))
        _style_data_row(ws_dq, r, len(err_headers), is_zebra=(offset % 2 == 0))

    if errors:
        ws_dq.auto_filter.ref = f"A{err_start}:E{err_start + len(errors)}"

    ws_dq.freeze_panes = "A4"
    _autofit_columns(ws_dq, min_width=14, max_width=58)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path
