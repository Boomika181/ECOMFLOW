from typing import Any, Dict, List

import pandas as pd


def compute_sales_analytics(
    valid_sales_df: pd.DataFrame, valid_products_df: pd.DataFrame
) -> Dict[str, Any]:
    """
    Calculate deterministic sales analytics from validated sales and product DataFrames.
    Only valid, non-rejected sales records linked to valid products are counted.
    """
    if valid_sales_df.empty or valid_products_df.empty:
        return {
            "total_revenue": 0.0,
            "total_orders": 0,
            "units_sold": 0,
            "average_order_value": 0.0,
            "revenue_by_product": [],
            "revenue_by_category": [],
            "revenue_by_channel": [],
            "daily_sales_trends": [],
            "best_selling_products": [],
            "lowest_performing_products": [],
        }

    merged = valid_sales_df.merge(
        valid_products_df[["product_id", "product_name", "category", "unit_cost", "selling_price"]],
        on="product_id",
        how="inner",
    )

    if merged.empty:
        return {
            "total_revenue": 0.0,
            "total_orders": 0,
            "units_sold": 0,
            "average_order_value": 0.0,
            "revenue_by_product": [],
            "revenue_by_category": [],
            "revenue_by_channel": [],
            "daily_sales_trends": [],
            "best_selling_products": [],
            "lowest_performing_products": [],
        }

    merged["line_revenue"] = (merged["quantity"] * merged["unit_price"]).astype(float)
    merged["line_cost"] = (merged["quantity"] * merged["unit_cost"]).astype(float)
    merged["line_profit"] = merged["line_revenue"] - merged["line_cost"]

    total_revenue = round(float(merged["line_revenue"].sum()), 2)
    total_orders = int(merged["order_id"].nunique())
    units_sold = int(merged["quantity"].sum())
    average_order_value = round(total_revenue / total_orders, 2) if total_orders > 0 else 0.0

    # Revenue by product (include all valid catalog products so 0-sale products appear in lowest-performing)
    prod_agg = (
        merged.groupby("product_id", as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            orders_count=("order_id", "nunique"),
            revenue=("line_revenue", "sum"),
            estimated_profit=("line_profit", "sum"),
        )
    )
    all_products = valid_products_df[["product_id", "product_name", "category", "unit_cost"]].merge(
        prod_agg, on="product_id", how="left"
    )
    all_products["units_sold"] = all_products["units_sold"].fillna(0).astype(int)
    all_products["orders_count"] = all_products["orders_count"].fillna(0).astype(int)
    all_products["revenue"] = all_products["revenue"].fillna(0.0).astype(float)
    all_products["estimated_profit"] = all_products["estimated_profit"].fillna(0.0).astype(float)

    all_products = all_products.sort_values(
        by=["revenue", "units_sold", "product_id"], ascending=[False, False, True]
    )

    revenue_by_product: List[Dict[str, Any]] = []
    for _, row in all_products.iterrows():
        rev = round(float(row["revenue"]), 2)
        prof = round(float(row["estimated_profit"]), 2)
        margin = round((prof / rev) * 100.0, 2) if rev > 0 else 0.0
        revenue_by_product.append(
            {
                "product_id": str(row["product_id"]),
                "product_name": str(row["product_name"]),
                "category": str(row["category"]),
                "units_sold": int(row["units_sold"]),
                "orders_count": int(row["orders_count"]),
                "revenue": rev,
                "unit_cost": round(float(row["unit_cost"]), 2),
                "estimated_profit": prof,
                "profit_margin_pct": margin,
            }
        )

    # Revenue by category
    cat_agg = (
        merged.groupby("category", as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            orders_count=("order_id", "nunique"),
            revenue=("line_revenue", "sum"),
        )
        .sort_values(by=["revenue", "category"], ascending=[False, True])
    )
    revenue_by_category: List[Dict[str, Any]] = []
    for _, row in cat_agg.iterrows():
        rev = round(float(row["revenue"]), 2)
        share = round((rev / total_revenue) * 100.0, 2) if total_revenue > 0 else 0.0
        revenue_by_category.append(
            {
                "category": str(row["category"]),
                "units_sold": int(row["units_sold"]),
                "orders_count": int(row["orders_count"]),
                "revenue": rev,
                "revenue_share_pct": share,
            }
        )

    # Revenue by channel
    chan_agg = (
        merged.groupby("sales_channel", as_index=False)
        .agg(
            units_sold=("quantity", "sum"),
            orders_count=("order_id", "nunique"),
            revenue=("line_revenue", "sum"),
        )
        .sort_values(by=["revenue", "sales_channel"], ascending=[False, True])
    )
    revenue_by_channel: List[Dict[str, Any]] = []
    for _, row in chan_agg.iterrows():
        rev = round(float(row["revenue"]), 2)
        share = round((rev / total_revenue) * 100.0, 2) if total_revenue > 0 else 0.0
        revenue_by_channel.append(
            {
                "sales_channel": str(row["sales_channel"]),
                "units_sold": int(row["units_sold"]),
                "orders_count": int(row["orders_count"]),
                "revenue": rev,
                "revenue_share_pct": share,
            }
        )

    # Daily sales trends
    daily_agg = (
        merged.groupby("order_date", as_index=False)
        .agg(
            orders_count=("order_id", "nunique"),
            units_sold=("quantity", "sum"),
            revenue=("line_revenue", "sum"),
        )
        .sort_values(by="order_date", ascending=True)
    )
    daily_sales_trends: List[Dict[str, Any]] = [
        {
            "date": str(row["order_date"]),
            "orders_count": int(row["orders_count"]),
            "units_sold": int(row["units_sold"]),
            "revenue": round(float(row["revenue"]), 2),
        }
        for _, row in daily_agg.iterrows()
    ]

    best_selling = revenue_by_product[:5]
    lowest_performing = sorted(
        revenue_by_product, key=lambda x: (x["revenue"], x["units_sold"], x["product_id"])
    )[:5]

    return {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "units_sold": units_sold,
        "average_order_value": average_order_value,
        "revenue_by_product": revenue_by_product,
        "revenue_by_category": revenue_by_category,
        "revenue_by_channel": revenue_by_channel,
        "daily_sales_trends": daily_sales_trends,
        "best_selling_products": best_selling,
        "lowest_performing_products": lowest_performing,
    }
