import pandas as pd

from app.services.inventory_engine import (
    STATUS_IN_STOCK,
    STATUS_LOW_STOCK,
    STATUS_OUT_OF_STOCK,
    STATUS_OVERSOLD,
    reconcile_inventory,
)
from app.services.sales_analytics import compute_sales_analytics


def _sample_products_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"product_id": "P1", "product_name": "Filter A", "category": "Water Filters", "unit_cost": 40.0, "selling_price": 100.0},
            {"product_id": "P2", "product_name": "Cartridge B", "category": "Filter Cartridges", "unit_cost": 10.0, "selling_price": 25.0},
            {"product_id": "P3", "product_name": "Valve C", "category": "Components", "unit_cost": 5.0, "selling_price": 15.0},
            {"product_id": "P4", "product_name": "Mat D", "category": "Accessories", "unit_cost": 8.0, "selling_price": 20.0},
        ]
    )


def test_sales_analytics_mathematical_correctness():
    products_df = _sample_products_df()
    sales_df = pd.DataFrame(
        [
            {"order_id": "O1", "order_date": "2026-11-01", "product_id": "P1", "quantity": 2, "unit_price": 100.0, "sales_channel": "Direct Web"},
            {"order_id": "O1", "order_date": "2026-11-01", "product_id": "P2", "quantity": 4, "unit_price": 25.0, "sales_channel": "Direct Web"},
            {"order_id": "O2", "order_date": "2026-11-02", "product_id": "P2", "quantity": 2, "unit_price": 25.0, "sales_channel": "Amazon"},
        ]
    )

    analytics = compute_sales_analytics(sales_df, products_df)
    # Revenue: (2*100) + (4*25) + (2*25) = 200 + 100 + 50 = 350.00
    assert analytics["total_revenue"] == 350.0
    # Unique orders: O1, O2 = 2
    assert analytics["total_orders"] == 2
    # Units sold: 2 + 4 + 2 = 8
    assert analytics["units_sold"] == 8
    # AOV: 350 / 2 = 175.00
    assert analytics["average_order_value"] == 175.0
    assert len(analytics["daily_sales_trends"]) == 2
    assert analytics["best_selling_products"][0]["product_id"] == "P1"
    # P3 and P4 had 0 sales so they appear in lowest performing
    low_ids = {p["product_id"] for p in analytics["lowest_performing_products"]}
    assert "P3" in low_ids and "P4" in low_ids


def test_inventory_reconciliation_low_oos_and_overselling():
    products_df = _sample_products_df()
    inventory_df = pd.DataFrame(
        [
            {"product_id": "P1", "available_stock": 50, "reorder_level": 15, "warehouse": "WH-1"},  # sell 10 -> 40 In Stock
            {"product_id": "P2", "available_stock": 20, "reorder_level": 12, "warehouse": "WH-1"},  # sell 12 -> 8 Low Stock
            {"product_id": "P3", "available_stock": 10, "reorder_level": 5, "warehouse": "WH-2"},   # sell 10 -> 0 Out of Stock
            {"product_id": "P4", "available_stock": 5, "reorder_level": 10, "warehouse": "WH-2"},   # sell 9 -> Oversold by 4!
        ]
    )
    sales_df = pd.DataFrame(
        [
            {"order_id": "O1", "order_date": "2026-11-01", "product_id": "P1", "quantity": 10, "unit_price": 100.0, "sales_channel": "Web"},
            {"order_id": "O2", "order_date": "2026-11-01", "product_id": "P2", "quantity": 12, "unit_price": 25.0, "sales_channel": "Web"},
            {"order_id": "O3", "order_date": "2026-11-02", "product_id": "P3", "quantity": 10, "unit_price": 15.0, "sales_channel": "Web"},
            {"order_id": "O4", "order_date": "2026-11-02", "product_id": "P4", "quantity": 9, "unit_price": 20.0, "sales_channel": "Web"},
        ]
    )

    report = reconcile_inventory(inventory_df, sales_df, products_df, reorder_multiplier=2.0)
    by_id = {item["product_id"]: item for item in report["items"]}

    assert by_id["P1"]["closing_stock"] == 40
    assert by_id["P1"]["status"] == STATUS_IN_STOCK

    assert by_id["P2"]["closing_stock"] == 8
    assert by_id["P2"]["status"] == STATUS_LOW_STOCK

    assert by_id["P3"]["closing_stock"] == 0
    assert by_id["P3"]["status"] == STATUS_OUT_OF_STOCK

    # Oversold item must NOT have negative closing stock
    assert by_id["P4"]["closing_stock"] == 0
    assert by_id["P4"]["status"] == STATUS_OVERSOLD
    assert by_id["P4"]["has_discrepancy"] is True
    assert by_id["P4"]["oversold_units"] == 4
    assert "Oversold by 4" in by_id["P4"]["discrepancy_note"]

    assert report["in_stock_count"] == 1
    assert report["low_stock_count"] == 1
    assert report["out_of_stock_count"] == 2  # P3 + oversold P4
    assert report["discrepancy_count"] == 1
    assert len(report["restock_alerts"]) == 3


def test_empty_datasets_handled_gracefully():
    empty_sales = pd.DataFrame(columns=["order_id", "order_date", "product_id", "quantity", "unit_price", "sales_channel"])
    empty_products = pd.DataFrame(columns=["product_id", "product_name", "category", "unit_cost", "selling_price"])
    empty_inv = pd.DataFrame(columns=["product_id", "available_stock", "reorder_level", "warehouse"])

    sales_res = compute_sales_analytics(empty_sales, empty_products)
    assert sales_res["total_revenue"] == 0.0
    assert sales_res["average_order_value"] == 0.0

    inv_res = reconcile_inventory(empty_inv, empty_sales, empty_products)
    assert inv_res["total_skus"] == 0
    assert inv_res["restock_alerts"] == []
