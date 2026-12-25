from typing import Any, Dict, List, Optional

import pandas as pd

STATUS_IN_STOCK = "In Stock"
STATUS_LOW_STOCK = "Low Stock"
STATUS_OUT_OF_STOCK = "Out of Stock"
STATUS_OVERSOLD = "Oversold / Discrepancy"


def reconcile_inventory(
    valid_inventory_df: pd.DataFrame,
    valid_sales_df: pd.DataFrame,
    valid_products_df: pd.DataFrame,
    reorder_multiplier: float = 2.0,
    reorder_level_overrides: Optional[Dict[str, int]] = None,
) -> Dict[str, Any]:
    """
    Reconcile opening inventory against valid units sold.
    Never silently allows negative closing stock: oversold SKUs are clamped to 0 and flagged.
    """
    overrides = reorder_level_overrides or {}

    if valid_inventory_df.empty:
        return {
            "total_skus": 0,
            "in_stock_count": 0,
            "low_stock_count": 0,
            "out_of_stock_count": 0,
            "discrepancy_count": 0,
            "status_breakdown": {
                STATUS_IN_STOCK: 0,
                STATUS_LOW_STOCK: 0,
                STATUS_OUT_OF_STOCK: 0,
                STATUS_OVERSOLD: 0,
            },
            "items": [],
            "restock_alerts": [],
        }

    # Aggregate opening stock per product_id (combine warehouses if product appears in multiple)
    inv_agg = (
        valid_inventory_df.groupby("product_id", as_index=False)
        .agg(
            opening_stock=("available_stock", "sum"),
            reorder_level=("reorder_level", "max"),
            warehouse=("warehouse", lambda s: ", ".join(sorted(set(str(v) for v in s)))),
        )
    )

    # Aggregate valid units sold per product_id
    if not valid_sales_df.empty:
        sales_agg = (
            valid_sales_df.groupby("product_id", as_index=False)
            .agg(units_sold=("quantity", "sum"))
        )
    else:
        sales_agg = pd.DataFrame(columns=["product_id", "units_sold"])

    merged = inv_agg.merge(sales_agg, on="product_id", how="left")
    merged["units_sold"] = merged["units_sold"].fillna(0).astype(int)

    if not valid_products_df.empty:
        merged = merged.merge(
            valid_products_df[["product_id", "product_name", "category"]],
            on="product_id",
            how="left",
        )
    else:
        merged["product_name"] = merged["product_id"]
        merged["category"] = "Uncategorized"

    merged["product_name"] = merged["product_name"].fillna(merged["product_id"])
    merged["category"] = merged["category"].fillna("Uncategorized")
    merged = merged.sort_values(by="product_id", ascending=True)

    items: List[Dict[str, Any]] = []
    restock_alerts: List[Dict[str, Any]] = []

    in_stock_count = 0
    low_stock_count = 0
    out_of_stock_count = 0
    discrepancy_count = 0

    for _, row in merged.iterrows():
        pid = str(row["product_id"])
        pname = str(row["product_name"])
        category = str(row["category"])
        warehouse = str(row["warehouse"])
        opening = int(row["opening_stock"])
        sold = int(row["units_sold"])
        reorder_level = int(overrides.get(pid, int(row["reorder_level"])))
        if reorder_level < 0:
            reorder_level = 0

        raw_closing = opening - sold
        has_discrepancy = raw_closing < 0
        oversold_units = abs(raw_closing) if has_discrepancy else 0
        closing = 0 if has_discrepancy else raw_closing
        discrepancy_note = None

        if has_discrepancy:
            status = STATUS_OVERSOLD
            discrepancy_count += 1
            out_of_stock_count += 1
            discrepancy_note = (
                f"Oversold by {oversold_units} unit(s): {sold} valid units ordered "
                f"against {opening} opening stock. Closing stock clamped to 0; audit inventory."
            )
        elif closing == 0:
            status = STATUS_OUT_OF_STOCK
            out_of_stock_count += 1
        elif closing <= reorder_level:
            status = STATUS_LOW_STOCK
            low_stock_count += 1
        else:
            status = STATUS_IN_STOCK
            in_stock_count += 1

        items.append(
            {
                "product_id": pid,
                "product_name": pname,
                "category": category,
                "warehouse": warehouse,
                "opening_stock": opening,
                "units_sold": sold,
                "closing_stock": closing,
                "reorder_level": reorder_level,
                "status": status,
                "has_discrepancy": has_discrepancy,
                "oversold_units": oversold_units,
                "discrepancy_note": discrepancy_note,
            }
        )

        if closing <= reorder_level or has_discrepancy:
            target_stock = max(int(round(reorder_level * reorder_multiplier)), reorder_level + 10)
            suggested_qty = max(target_stock - closing + oversold_units, 1)

            if has_discrepancy or closing == 0:
                priority = "Critical"
            elif reorder_level > 0 and closing <= reorder_level * 0.5:
                priority = "High"
            else:
                priority = "Medium"

            restock_alerts.append(
                {
                    "product_id": pid,
                    "product_name": pname,
                    "category": category,
                    "warehouse": warehouse,
                    "available_stock": closing,
                    "reorder_level": reorder_level,
                    "suggested_reorder_qty": suggested_qty,
                    "status": status,
                    "priority": priority,
                    "discrepancy_note": discrepancy_note,
                }
            )

    priority_rank = {"Critical": 0, "High": 1, "Medium": 2}
    restock_alerts.sort(
        key=lambda x: (priority_rank.get(x["priority"], 3), x["available_stock"], x["product_id"])
    )

    return {
        "total_skus": len(items),
        "in_stock_count": in_stock_count,
        "low_stock_count": low_stock_count,
        "out_of_stock_count": out_of_stock_count,
        "discrepancy_count": discrepancy_count,
        "status_breakdown": {
            STATUS_IN_STOCK: in_stock_count,
            STATUS_LOW_STOCK: low_stock_count,
            STATUS_OUT_OF_STOCK: out_of_stock_count,
            STATUS_OVERSOLD: discrepancy_count,
        },
        "items": items,
        "restock_alerts": restock_alerts,
    }
