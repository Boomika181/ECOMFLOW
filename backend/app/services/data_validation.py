from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

import numpy as np
import pandas as pd

from app.schemas.schemas import ValidationIssue
from app.services.data_cleaning import (
    clean_string_series,
    parse_date_series,
    parse_numeric_series,
)

REQUIRED_COLUMNS: Dict[str, List[str]] = {
    "sales": [
        "order_id",
        "order_date",
        "product_id",
        "quantity",
        "unit_price",
        "sales_channel",
    ],
    "inventory": [
        "product_id",
        "available_stock",
        "reorder_level",
        "warehouse",
    ],
    "products": [
        "product_id",
        "product_name",
        "category",
        "unit_cost",
        "selling_price",
    ],
}


@dataclass
class ValidationResult:
    dataset_type: str
    status: str  # "valid" | "valid_with_warnings" | "invalid"
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    missing_columns: List[str] = field(default_factory=list)
    errors: List[ValidationIssue] = field(default_factory=list)
    clean_df: pd.DataFrame = field(default_factory=pd.DataFrame)


def _check_required_columns(df: pd.DataFrame, dataset_type: str) -> List[str]:
    expected = REQUIRED_COLUMNS[dataset_type]
    present = set(df.columns)
    return [col for col in expected if col not in present]


def _is_whole_number(val: float) -> bool:
    if pd.isna(val) or not np.isfinite(val):
        return False
    return float(val).is_integer()


def validate_products_df(df: pd.DataFrame) -> ValidationResult:
    missing_cols = _check_required_columns(df, "products")
    if missing_cols:
        return ValidationResult(
            dataset_type="products",
            status="invalid",
            total_rows=len(df),
            valid_rows=0,
            invalid_rows=len(df),
            duplicate_rows=0,
            missing_columns=missing_cols,
            errors=[
                ValidationIssue(
                    row_number=None,
                    field="columns",
                    message=f"Missing required columns: {', '.join(missing_cols)}",
                )
            ],
            clean_df=pd.DataFrame(columns=REQUIRED_COLUMNS["products"]),
        )

    if len(df) == 0:
        return ValidationResult(
            dataset_type="products",
            status="invalid",
            total_rows=0,
            valid_rows=0,
            invalid_rows=0,
            duplicate_rows=0,
            errors=[
                ValidationIssue(
                    row_number=None,
                    field="file",
                    message="Products CSV contains headers but no data rows.",
                )
            ],
            clean_df=pd.DataFrame(columns=REQUIRED_COLUMNS["products"]),
        )

    work = df[REQUIRED_COLUMNS["products"]].copy()
    work["product_id"] = clean_string_series(work["product_id"])
    work["product_name"] = clean_string_series(work["product_name"])
    work["category"] = clean_string_series(work["category"])
    unit_cost_num = parse_numeric_series(work["unit_cost"])
    selling_price_num = parse_numeric_series(work["selling_price"])

    errors: List[ValidationIssue] = []
    seen_ids: Set[str] = set()
    valid_indices: List[int] = []
    duplicate_rows = 0
    invalid_rows = 0

    for idx in work.index:
        row_num = int(idx) + 2  # 1-based header + 1-based row
        row_valid = True

        pid = work.at[idx, "product_id"]
        pname = work.at[idx, "product_name"]
        cat = work.at[idx, "category"]
        raw_cost = df.at[idx, "unit_cost"]
        raw_price = df.at[idx, "selling_price"]
        cost = unit_cost_num.at[idx]
        price = selling_price_num.at[idx]

        if pd.isna(pid):
            errors.append(
                ValidationIssue(row_number=row_num, field="product_id", message="Missing product_id.")
            )
            row_valid = False
        elif str(pid) in seen_ids:
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="product_id",
                    value=str(pid),
                    message=f"Duplicate product_id '{pid}'.",
                )
            )
            duplicate_rows += 1
            row_valid = False

        if pd.isna(pname):
            errors.append(
                ValidationIssue(row_number=row_num, field="product_name", message="Missing product_name.")
            )
            row_valid = False

        if pd.isna(cat):
            errors.append(
                ValidationIssue(row_number=row_num, field="category", message="Missing category.")
            )
            row_valid = False

        if pd.isna(cost) or cost < 0:
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="unit_cost",
                    value=str(raw_cost),
                    message="unit_cost must be a non-negative numeric value.",
                )
            )
            row_valid = False

        if pd.isna(price) or price <= 0:
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="selling_price",
                    value=str(raw_price),
                    message="selling_price must be a positive numeric value.",
                )
            )
            row_valid = False

        if row_valid:
            seen_ids.add(str(pid))
            valid_indices.append(idx)
            if float(price) < float(cost):
                errors.append(
                    ValidationIssue(
                        row_number=row_num,
                        field="selling_price",
                        value=str(raw_price),
                        message=f"selling_price ({price:.2f}) is lower than unit_cost ({cost:.2f}).",
                        severity="warning",
                    )
                )
        else:
            invalid_rows += 1

    clean_df = work.loc[valid_indices].copy()
    if not clean_df.empty:
        clean_df["unit_cost"] = unit_cost_num.loc[valid_indices].astype(float)
        clean_df["selling_price"] = selling_price_num.loc[valid_indices].astype(float)
    else:
        clean_df = pd.DataFrame(columns=REQUIRED_COLUMNS["products"])

    status = _compute_status(len(clean_df), invalid_rows, errors)
    return ValidationResult(
        dataset_type="products",
        status=status,
        total_rows=len(df),
        valid_rows=len(clean_df),
        invalid_rows=invalid_rows,
        duplicate_rows=duplicate_rows,
        errors=errors,
        clean_df=clean_df.reset_index(drop=True),
    )


def validate_inventory_df(
    df: pd.DataFrame, known_product_ids: Optional[Set[str]] = None
) -> ValidationResult:
    missing_cols = _check_required_columns(df, "inventory")
    if missing_cols:
        return ValidationResult(
            dataset_type="inventory",
            status="invalid",
            total_rows=len(df),
            valid_rows=0,
            invalid_rows=len(df),
            duplicate_rows=0,
            missing_columns=missing_cols,
            errors=[
                ValidationIssue(
                    row_number=None,
                    field="columns",
                    message=f"Missing required columns: {', '.join(missing_cols)}",
                )
            ],
            clean_df=pd.DataFrame(columns=REQUIRED_COLUMNS["inventory"]),
        )

    if len(df) == 0:
        return ValidationResult(
            dataset_type="inventory",
            status="invalid",
            total_rows=0,
            valid_rows=0,
            invalid_rows=0,
            duplicate_rows=0,
            errors=[
                ValidationIssue(
                    row_number=None,
                    field="file",
                    message="Inventory CSV contains headers but no data rows.",
                )
            ],
            clean_df=pd.DataFrame(columns=REQUIRED_COLUMNS["inventory"]),
        )

    work = df[REQUIRED_COLUMNS["inventory"]].copy()
    work["product_id"] = clean_string_series(work["product_id"])
    work["warehouse"] = clean_string_series(work["warehouse"])
    stock_num = parse_numeric_series(work["available_stock"])
    reorder_num = parse_numeric_series(work["reorder_level"])

    errors: List[ValidationIssue] = []
    seen_keys: Set[tuple] = set()
    valid_indices: List[int] = []
    duplicate_rows = 0
    invalid_rows = 0

    for idx in work.index:
        row_num = int(idx) + 2
        row_valid = True

        pid = work.at[idx, "product_id"]
        wh = work.at[idx, "warehouse"]
        raw_stock = df.at[idx, "available_stock"]
        raw_reorder = df.at[idx, "reorder_level"]
        stock = stock_num.at[idx]
        reorder = reorder_num.at[idx]

        if pd.isna(pid):
            errors.append(
                ValidationIssue(row_number=row_num, field="product_id", message="Missing product_id.")
            )
            row_valid = False
        elif known_product_ids is not None and str(pid) not in known_product_ids:
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="product_id",
                    value=str(pid),
                    message=f"Unknown product_id '{pid}' not found in products catalog.",
                )
            )
            row_valid = False

        if pd.isna(wh):
            errors.append(
                ValidationIssue(row_number=row_num, field="warehouse", message="Missing warehouse.")
            )
            row_valid = False

        if not pd.isna(pid) and not pd.isna(wh):
            key = (str(pid), str(wh))
            if key in seen_keys:
                errors.append(
                    ValidationIssue(
                        row_number=row_num,
                        field="product_id",
                        value=str(pid),
                        message=f"Duplicate inventory record for product_id '{pid}' in warehouse '{wh}'.",
                    )
                )
                duplicate_rows += 1
                row_valid = False

        if pd.isna(stock) or stock < 0 or not _is_whole_number(stock):
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="available_stock",
                    value=str(raw_stock),
                    message="available_stock must be a non-negative integer.",
                )
            )
            row_valid = False

        if pd.isna(reorder) or reorder < 0 or not _is_whole_number(reorder):
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="reorder_level",
                    value=str(raw_reorder),
                    message="reorder_level must be a non-negative integer.",
                )
            )
            row_valid = False

        if row_valid:
            seen_keys.add((str(pid), str(wh)))
            valid_indices.append(idx)
        else:
            invalid_rows += 1

    clean_df = work.loc[valid_indices].copy()
    if not clean_df.empty:
        clean_df["available_stock"] = stock_num.loc[valid_indices].astype(int)
        clean_df["reorder_level"] = reorder_num.loc[valid_indices].astype(int)
    else:
        clean_df = pd.DataFrame(columns=REQUIRED_COLUMNS["inventory"])

    status = _compute_status(len(clean_df), invalid_rows, errors)
    return ValidationResult(
        dataset_type="inventory",
        status=status,
        total_rows=len(df),
        valid_rows=len(clean_df),
        invalid_rows=invalid_rows,
        duplicate_rows=duplicate_rows,
        errors=errors,
        clean_df=clean_df.reset_index(drop=True),
    )


def validate_sales_df(
    df: pd.DataFrame, known_product_ids: Optional[Set[str]] = None
) -> ValidationResult:
    missing_cols = _check_required_columns(df, "sales")
    if missing_cols:
        return ValidationResult(
            dataset_type="sales",
            status="invalid",
            total_rows=len(df),
            valid_rows=0,
            invalid_rows=len(df),
            duplicate_rows=0,
            missing_columns=missing_cols,
            errors=[
                ValidationIssue(
                    row_number=None,
                    field="columns",
                    message=f"Missing required columns: {', '.join(missing_cols)}",
                )
            ],
            clean_df=pd.DataFrame(columns=REQUIRED_COLUMNS["sales"]),
        )

    if len(df) == 0:
        return ValidationResult(
            dataset_type="sales",
            status="invalid",
            total_rows=0,
            valid_rows=0,
            invalid_rows=0,
            duplicate_rows=0,
            errors=[
                ValidationIssue(
                    row_number=None,
                    field="file",
                    message="Sales CSV contains headers but no data rows.",
                )
            ],
            clean_df=pd.DataFrame(columns=REQUIRED_COLUMNS["sales"]),
        )

    work = df[REQUIRED_COLUMNS["sales"]].copy()
    work["order_id"] = clean_string_series(work["order_id"])
    work["product_id"] = clean_string_series(work["product_id"])
    work["sales_channel"] = clean_string_series(work["sales_channel"])
    parsed_dates = parse_date_series(work["order_date"])
    qty_num = parse_numeric_series(work["quantity"])
    price_num = parse_numeric_series(work["unit_price"])

    errors: List[ValidationIssue] = []
    seen_order_product: Set[tuple] = set()
    valid_indices: List[int] = []
    duplicate_rows = 0
    invalid_rows = 0

    for idx in work.index:
        row_num = int(idx) + 2
        row_valid = True

        oid = work.at[idx, "order_id"]
        pid = work.at[idx, "product_id"]
        channel = work.at[idx, "sales_channel"]
        raw_date = df.at[idx, "order_date"]
        raw_qty = df.at[idx, "quantity"]
        raw_price = df.at[idx, "unit_price"]
        dt = parsed_dates.at[idx]
        qty = qty_num.at[idx]
        price = price_num.at[idx]

        if pd.isna(oid):
            errors.append(
                ValidationIssue(row_number=row_num, field="order_id", message="Missing order_id.")
            )
            row_valid = False

        if pd.isna(dt):
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="order_date",
                    value=str(raw_date),
                    message=f"Invalid order_date '{raw_date}'. Expected a valid date (e.g. YYYY-MM-DD).",
                )
            )
            row_valid = False

        if pd.isna(pid):
            errors.append(
                ValidationIssue(row_number=row_num, field="product_id", message="Missing product_id.")
            )
            row_valid = False
        elif known_product_ids is not None and str(pid) not in known_product_ids:
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="product_id",
                    value=str(pid),
                    message=f"Unknown product_id '{pid}' not found in products catalog.",
                )
            )
            row_valid = False

        if pd.isna(qty) or not _is_whole_number(qty):
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="quantity",
                    value=str(raw_qty),
                    message="quantity must be a valid integer.",
                )
            )
            row_valid = False
        elif qty <= 0:
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="quantity",
                    value=str(raw_qty),
                    message="quantity must be greater than zero (negative or zero quantities are invalid).",
                )
            )
            row_valid = False

        if pd.isna(price) or price <= 0:
            errors.append(
                ValidationIssue(
                    row_number=row_num,
                    field="unit_price",
                    value=str(raw_price),
                    message="unit_price must be a positive numeric value.",
                )
            )
            row_valid = False

        if pd.isna(channel):
            errors.append(
                ValidationIssue(
                    row_number=row_num, field="sales_channel", message="Missing sales_channel."
                )
            )
            row_valid = False

        if not pd.isna(oid) and not pd.isna(pid):
            dup_key = (str(oid), str(pid))
            if dup_key in seen_order_product:
                errors.append(
                    ValidationIssue(
                        row_number=row_num,
                        field="order_id",
                        value=str(oid),
                        message=f"Duplicate order record for order_id '{oid}' and product_id '{pid}'.",
                    )
                )
                duplicate_rows += 1
                row_valid = False

        if row_valid:
            seen_order_product.add((str(oid), str(pid)))
            valid_indices.append(idx)
        else:
            invalid_rows += 1

    clean_df = work.loc[valid_indices].copy()
    if not clean_df.empty:
        clean_df["order_date"] = parsed_dates.loc[valid_indices].dt.strftime("%Y-%m-%d")
        clean_df["quantity"] = qty_num.loc[valid_indices].astype(int)
        clean_df["unit_price"] = price_num.loc[valid_indices].astype(float)
    else:
        clean_df = pd.DataFrame(columns=REQUIRED_COLUMNS["sales"])

    status = _compute_status(len(clean_df), invalid_rows, errors)
    return ValidationResult(
        dataset_type="sales",
        status=status,
        total_rows=len(df),
        valid_rows=len(clean_df),
        invalid_rows=invalid_rows,
        duplicate_rows=duplicate_rows,
        errors=errors,
        clean_df=clean_df.reset_index(drop=True),
    )


def _compute_status(valid_rows: int, invalid_rows: int, errors: List[ValidationIssue]) -> str:
    if valid_rows == 0:
        return "invalid"
    if invalid_rows > 0 or len(errors) > 0:
        return "valid_with_warnings"
    return "valid"
