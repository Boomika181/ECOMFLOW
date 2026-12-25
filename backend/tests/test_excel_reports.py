from datetime import datetime, timezone
from pathlib import Path

from openpyxl import load_workbook

from app.services.excel_reports import generate_excel_report


def test_excel_report_generation_has_all_five_sheets_and_formatting(tmp_path: Path):
    out_file = tmp_path / "test_report.xlsx"
    sales_analytics = {
        "total_revenue": 500.0,
        "total_orders": 2,
        "units_sold": 5,
        "average_order_value": 250.0,
        "revenue_by_product": [
            {
                "product_id": "WF-101",
                "product_name": "Water Filter",
                "category": "Water Filters",
                "units_sold": 5,
                "orders_count": 2,
                "revenue": 500.0,
                "unit_cost": 40.0,
                "estimated_profit": 300.0,
                "profit_margin_pct": 60.0,
            }
        ],
        "revenue_by_category": [
            {"category": "Water Filters", "units_sold": 5, "orders_count": 2, "revenue": 500.0, "revenue_share_pct": 100.0}
        ],
        "revenue_by_channel": [
            {"sales_channel": "Direct Web", "units_sold": 5, "orders_count": 2, "revenue": 500.0, "revenue_share_pct": 100.0}
        ],
        "daily_sales_trends": [
            {"date": "2026-11-01", "orders_count": 2, "units_sold": 5, "revenue": 500.0}
        ],
    }
    inventory_report = {
        "low_stock_count": 1,
        "out_of_stock_count": 0,
        "discrepancy_count": 0,
        "items": [
            {
                "product_id": "WF-101",
                "product_name": "Water Filter",
                "category": "Water Filters",
                "warehouse": "WH-NORTH",
                "opening_stock": 12,
                "units_sold": 5,
                "closing_stock": 7,
                "reorder_level": 10,
                "status": "Low Stock",
                "discrepancy_note": None,
            }
        ],
        "restock_alerts": [
            {
                "product_id": "WF-101",
                "product_name": "Water Filter",
                "category": "Water Filters",
                "warehouse": "WH-NORTH",
                "available_stock": 7,
                "reorder_level": 10,
                "suggested_reorder_qty": 13,
                "priority": "High",
                "status": "Low Stock",
                "discrepancy_note": None,
            }
        ],
    }
    data_quality = {
        "total_rows_received": 10,
        "valid_rows": 9,
        "invalid_rows": 1,
        "duplicate_records": 1,
        "sales_total_rows": 6,
        "sales_valid_rows": 5,
        "sales_invalid_rows": 1,
        "inventory_valid_rows": 2,
        "products_valid_rows": 2,
        "errors": [
            {
                "row_number": 4,
                "field": "sales.order_id",
                "value": "ORD-1",
                "severity": "error",
                "message": "Duplicate order record",
            }
        ],
    }

    generate_excel_report(
        output_path=out_file,
        run_id="run-test-1234",
        generated_at=datetime.now(timezone.utc),
        sales_analytics=sales_analytics,
        inventory_report=inventory_report,
        data_quality=data_quality,
    )

    assert out_file.exists()
    wb = load_workbook(out_file)
    assert wb.sheetnames == [
        "Executive Summary",
        "Sales Analysis",
        "Inventory Report",
        "Restock Alerts",
        "Data Quality",
    ]
    assert wb["Executive Summary"]["B5"].value.startswith("=SUM(")
    assert wb["Inventory Report"].freeze_panes == "A2"
    total_cf_rules = sum(len(cf.rules) for cf in wb["Inventory Report"].conditional_formatting)
    assert total_cf_rules >= 4
    assert wb["Restock Alerts"]["A2"].value == "WF-101"
    assert wb["Data Quality"]["B4"].value == 10
