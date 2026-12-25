import pandas as pd

from app.services.data_cleaning import load_csv_safely
from app.services.data_validation import (
    validate_inventory_df,
    validate_products_df,
    validate_sales_df,
)


def test_valid_products_and_column_normalization():
    csv_bytes = (
        b"Product ID, Product Name ,Category,Unit-Cost,Selling Price\n"
        b"P-01,Water Filter,Water Filters,40.00,99.99\n"
        b"P-02,Carbon Cartridge,Filter Cartridges,10.00,29.99\n"
    )
    df, err = load_csv_safely(csv_bytes)
    assert err is None
    assert df is not None
    res = validate_products_df(df)
    assert res.status == "valid"
    assert res.valid_rows == 2
    assert res.invalid_rows == 0
    assert res.duplicate_rows == 0


def test_missing_required_columns():
    csv_bytes = b"order_id,order_date,product_id\nORD-1,2026-11-01,P-01\n"
    df, err = load_csv_safely(csv_bytes)
    assert err is None
    res = validate_sales_df(df)
    assert res.status == "invalid"
    assert set(res.missing_columns) == {"quantity", "unit_price", "sales_channel"}
    assert res.valid_rows == 0


def test_empty_csv_file():
    df, err = load_csv_safely(b"   \n")
    assert df is None
    assert err is not None


def test_headers_only_csv():
    csv_bytes = b"order_id,order_date,product_id,quantity,unit_price,sales_channel\n"
    df, err = load_csv_safely(csv_bytes)
    assert err is None
    res = validate_sales_df(df)
    assert res.status == "invalid"
    assert res.total_rows == 0


def test_sales_validation_catches_duplicates_negatives_dates_numeric_unknown_products():
    csv_bytes = (
        b"order_id,order_date,product_id,quantity,unit_price,sales_channel\n"
        b"ORD-1,2026-11-01,P-01,2,50.00,Direct Web\n"
        b"ORD-1,2026-11-01,P-01,2,50.00,Direct Web\n"       # duplicate
        b"ORD-2,invalid-date,P-01,1,50.00,Direct Web\n"    # invalid date
        b"ORD-3,2026-11-02,P-01,-3,50.00,Direct Web\n"     # negative qty
        b"ORD-4,2026-11-02,P-01,2,abc,Direct Web\n"        # invalid numeric
        b"ORD-5,2026-11-03,P-999,1,50.00,Direct Web\n"     # unknown product_id
        b"ORD-6,2026-11-03,P-02,3,20.00,Amazon\n"          # valid
    )
    df, err = load_csv_safely(csv_bytes)
    assert err is None
    res = validate_sales_df(df, known_product_ids={"P-01", "P-02"})

    assert res.status == "valid_with_warnings"
    assert res.total_rows == 7
    assert res.valid_rows == 2
    assert res.invalid_rows == 5
    assert res.duplicate_rows == 1

    messages = " | ".join(e.message for e in res.errors)
    assert "Duplicate order record" in messages
    assert "Invalid order_date" in messages
    assert "greater than zero" in messages
    assert "positive numeric value" in messages
    assert "Unknown product_id 'P-999'" in messages


def test_inventory_validation_rejects_negative_and_unknown_product():
    csv_bytes = (
        b"product_id,available_stock,reorder_level,warehouse\n"
        b"P-01,25,10,WH-1\n"
        b"P-01,-5,10,WH-2\n"
        b"P-UNKNOWN,15,5,WH-1\n"
    )
    df, err = load_csv_safely(csv_bytes)
    assert err is None
    res = validate_inventory_df(df, known_product_ids={"P-01"})
    assert res.valid_rows == 1
    assert res.invalid_rows == 2
