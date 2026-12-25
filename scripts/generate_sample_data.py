#!/usr/bin/env python3
"""
Deterministic synthetic sample data generator for EcomFlow.
Generates realistic household e-commerce datasets (products, inventory, sales, invalid_sales)
without using any real company or customer information.
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_ROOT / "sample_data"

PRODUCTS = [
    # Water Filters
    ("WF-101", "ClearStream Under-Sink RO Water Filter", "Water Filters", 82.00, 189.99),
    ("WF-102", "PureFlow Countertop Gravity Water Filter", "Water Filters", 46.50, 114.99),
    ("WF-103", "HydroGuard Faucet-Mount Filtration Unit", "Water Filters", 18.00, 44.99),
    ("WF-104", "AquaPitcher 10-Cup Alkaline Filter Pitcher", "Water Filters", 14.25, 36.99),
    ("WF-105", "Whole-Home Dual-Stage Sediment Filter System", "Water Filters", 135.00, 299.99),
    # Filter Cartridges
    ("FC-201", "Activated Carbon Block Cartridge (3-Pack)", "Filter Cartridges", 12.50, 34.99),
    ("FC-202", "RO Membrane Replacement Element 75 GPD", "Filter Cartridges", 19.00, 49.99),
    ("FC-203", "5-Micron Pleated Sediment Cartridge (4-Pack)", "Filter Cartridges", 9.80, 26.99),
    ("FC-204", "Alkaline Mineral Remineralizer Cartridge", "Filter Cartridges", 11.40, 29.99),
    ("FC-205", "Pitcher Replacement Filter Pack (6-Count)", "Filter Cartridges", 14.00, 38.99),
    # Replacement Components
    ("RC-301", "Brushed Nickel Dedicated RO Faucet", "Replacement Components", 16.50, 42.99),
    ("RC-302", "Food-Grade 1/4-Inch Tubing & Fittings Kit", "Replacement Components", 6.20, 18.99),
    ("RC-303", "EPDM Filter Housing O-Ring Seal Set (6-Pack)", "Replacement Components", 3.10, 11.99),
    ("RC-304", "Heavy-Duty Filter Housing Wrench", "Replacement Components", 4.50, 14.99),
    ("RC-305", "3.2-Gallon Pressurized RO Storage Tank", "Replacement Components", 28.00, 69.99),
    # Household Accessories
    ("HA-401", "Digital TDS Water Quality Meter", "Household Accessories", 7.40, 22.99),
    ("HA-402", "Borosilicate Glass Water Carafe 1.5L", "Household Accessories", 9.50, 28.99),
    ("HA-403", "Under-Sink Silicone Leak Detection Mat", "Household Accessories", 8.20, 24.99),
]

# Carefully calibrated opening inventory so sample_data/sales.csv produces
# In Stock, Low Stock, Out of Stock, and Oversold / Discrepancy scenarios.
INVENTORY = [
    ("WF-101", 65, 20, "WH-NORTH"),
    ("WF-102", 42, 18, "WH-NORTH"),
    ("WF-103", 38, 25, "WH-CENTRAL"),   # Will drop to Low Stock
    ("WF-104", 90, 25, "WH-WEST"),
    ("WF-105", 22, 10, "WH-NORTH"),
    ("FC-201", 40, 30, "WH-CENTRAL"),   # High velocity -> Low Stock / Out of Stock
    ("FC-202", 24, 15, "WH-NORTH"),     # Will drop to Low Stock
    ("FC-203", 120, 35, "WH-WEST"),
    ("FC-204", 18, 15, "WH-CENTRAL"),   # Will hit Oversold / Discrepancy
    ("FC-205", 110, 30, "WH-WEST"),
    ("RC-301", 55, 15, "WH-NORTH"),
    ("RC-302", 85, 20, "WH-CENTRAL"),
    ("RC-303", 28, 20, "WH-WEST"),      # Will drop to Low Stock
    ("RC-304", 60, 15, "WH-CENTRAL"),
    ("RC-305", 14, 10, "WH-NORTH"),     # Will drop to Low Stock
    ("HA-401", 75, 20, "WH-WEST"),
    ("HA-402", 48, 15, "WH-NORTH"),
    ("HA-403", 95, 20, "WH-CENTRAL"),
]

CHANNELS = [
    ("Direct Web", 0.42),
    ("Amazon Marketplace", 0.30),
    ("Wholesale B2B", 0.16),
    ("Retail Partners", 0.12),
]


def _pick_channel(rng: random.Random) -> str:
    r = rng.random()
    acc = 0.0
    for name, weight in CHANNELS:
        acc += weight
        if r <= acc:
            return name
    return CHANNELS[0][0]


def generate_datasets() -> None:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)

    # 1. products.csv
    products_path = SAMPLE_DIR / "products.csv"
    with products_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "product_name", "category", "unit_cost", "selling_price"])
        for row in PRODUCTS:
            writer.writerow(row)

    # 2. inventory.csv
    inventory_path = SAMPLE_DIR / "inventory.csv"
    with inventory_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "available_stock", "reorder_level", "warehouse"])
        for row in INVENTORY:
            writer.writerow(row)

    # 3. sales.csv (145 clean realistic orders over 30 days)
    price_map = {p[0]: p[4] for p in PRODUCTS}
    start_day = date(2026, 11, 1)
    sales_rows = []
    order_seq = 10001

    # Targeted orders to guarantee clear stock statuses:
    # FC-201 opening=40 -> sell exactly 40 (exact Out of Stock)
    # FC-204 opening=18 -> sell 23 (Oversold by 5 units -> Discrepancy alert)
    # WF-103 opening=38, reorder=25 -> sell 22 (closing 16 -> Low Stock)
    # FC-202 opening=24, reorder=15 -> sell 15 (closing 9 -> Low Stock)
    # RC-303 opening=28, reorder=20 -> sell 14 (closing 14 -> Low Stock)
    # RC-305 opening=14, reorder=10 -> sell 8 (closing 6 -> Low Stock)
    targeted_sales = [
        ("FC-201", [6, 5, 8, 7, 6, 8]),        # total = 40 -> Out of Stock
        ("FC-204", [5, 6, 4, 5, 3]),           # total = 23 -> Oversold by 5
        ("WF-103", [4, 5, 6, 4, 3]),           # total = 22 -> Low Stock (16 left)
        ("FC-202", [3, 4, 3, 5]),              # total = 15 -> Low Stock (9 left)
        ("RC-303", [4, 3, 4, 3]),              # total = 14 -> Low Stock (14 left)
        ("RC-305", [2, 3, 3]),                 # total = 8  -> Low Stock (6 left)
    ]

    for pid, qtys in targeted_sales:
        for qty in qtys:
            day_offset = rng.randint(0, 29)
            order_dt = (start_day + timedelta(days=day_offset)).isoformat()
            channel = _pick_channel(rng)
            sales_rows.append(
                [f"ORD-{order_seq}", order_dt, pid, qty, f"{price_map[pid]:.2f}", channel]
            )
            order_seq += 1

    # General organic orders for remaining SKUs
    other_pids = [
        "WF-101", "WF-102", "WF-104", "WF-105",
        "FC-203", "FC-205", "RC-301", "RC-302",
        "RC-304", "HA-401", "HA-402", "HA-403",
    ]
    for _ in range(118):
        pid = rng.choice(other_pids)
        day_offset = rng.randint(0, 29)
        order_dt = (start_day + timedelta(days=day_offset)).isoformat()
        qty = rng.choices([1, 2, 3, 4], weights=[0.50, 0.28, 0.14, 0.08])[0]
        channel = _pick_channel(rng)
        sales_rows.append(
            [f"ORD-{order_seq}", order_dt, pid, qty, f"{price_map[pid]:.2f}", channel]
        )
        order_seq += 1

    # Sort chronologically by order_date then order_id
    sales_rows.sort(key=lambda r: (r[1], r[0]))

    sales_path = SAMPLE_DIR / "sales.csv"
    with sales_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["order_id", "order_date", "product_id", "quantity", "unit_price", "sales_channel"])
        writer.writerows(sales_rows)

    # 4. invalid_sales.csv (demonstrates all validation checks)
    invalid_sales_path = SAMPLE_DIR / "invalid_sales.csv"
    invalid_rows = [
        ["ORD-90001", "2026-11-10", "WF-101", "2", "189.99", "Direct Web"],          # Valid
        ["ORD-90001", "2026-11-10", "WF-101", "2", "189.99", "Direct Web"],          # Duplicate order_id+product_id
        ["ORD-90002", "not-a-date", "WF-102", "1", "114.99", "Amazon Marketplace"],  # Invalid date
        ["ORD-90003", "2026-11-11", "FC-201", "-4", "34.99", "Direct Web"],          # Negative quantity
        ["ORD-90004", "2026-11-12", "UNKNOWN-999", "2", "49.99", "Wholesale B2B"],   # Unknown product_id
        ["ORD-90005", "2026-11-13", "RC-301", "3", "abc", "Retail Partners"],        # Invalid numeric unit_price
        ["", "2026-11-14", "HA-401", "1", "22.99", "Direct Web"],                    # Missing order_id
        ["ORD-90006", "2026-11-15", "HA-402", "0", "28.99", ""],                     # Zero qty & missing channel
        ["ORD-90007", "2026-11-16", "WF-104", "3", "36.99", "Direct Web"],           # Valid
    ]
    with invalid_sales_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["order_id", "order_date", "product_id", "quantity", "unit_price", "sales_channel"])
        writer.writerows(invalid_rows)

    print(f"Generated sample datasets in {SAMPLE_DIR}:")
    print(f"  - products.csv      ({len(PRODUCTS)} rows)")
    print(f"  - inventory.csv     ({len(INVENTORY)} rows)")
    print(f"  - sales.csv         ({len(sales_rows)} rows)")
    print(f"  - invalid_sales.csv ({len(invalid_rows)} rows)")


if __name__ == "__main__":
    generate_datasets()
