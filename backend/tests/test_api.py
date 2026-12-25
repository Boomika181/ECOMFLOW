from io import BytesIO

from openpyxl import load_workbook

PRODUCTS_CSV = (
    b"product_id,product_name,category,unit_cost,selling_price\n"
    b"WF-101,Under-Sink Filter,Water Filters,80.00,190.00\n"
    b"FC-201,Carbon Cartridge,Filter Cartridges,12.00,35.00\n"
    b"RC-301,Brass Valve,Replacement Components,10.00,25.00\n"
)

INVENTORY_CSV = (
    b"product_id,available_stock,reorder_level,warehouse\n"
    b"WF-101,50,15,WH-NORTH\n"
    b"FC-201,10,12,WH-CENTRAL\n"
    b"RC-301,4,5,WH-WEST\n"
)

SALES_CSV = (
    b"order_id,order_date,product_id,quantity,unit_price,sales_channel\n"
    b"ORD-1,2026-11-01,WF-101,2,190.00,Direct Web\n"
    b"ORD-2,2026-11-02,FC-201,5,35.00,Amazon Marketplace\n"
    b"ORD-3,2026-11-03,RC-301,6,25.00,Wholesale B2B\n"
)


def test_health_endpoint(test_env):
    client, _, _ = test_env
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["database"] == "sqlite"


def test_upload_rejects_non_csv_and_path_traversal(test_env):
    client, _, _ = test_env
    resp_ext = client.post(
        "/api/upload/sales",
        files={"file": ("malware.exe", b"hello", "application/octet-stream")},
    )
    assert resp_ext.status_code == 400
    assert "Only .csv files" in resp_ext.json()["detail"]

    resp_trav = client.post(
        "/api/upload/sales",
        files={"file": ("../../etc/passwd.csv", SALES_CSV, "text/csv")},
    )
    assert resp_trav.status_code == 400
    assert "path traversal" in resp_trav.json()["detail"].lower()


def test_process_requires_all_three_datasets(test_env):
    client, _, _ = test_env
    resp = client.post("/api/process")
    assert resp.status_code == 400
    assert "Missing required uploaded datasets" in resp.json()["detail"]


def test_full_end_to_end_workflow_and_report_download(test_env):
    client, _, _ = test_env

    # 1. Upload products, inventory, sales
    r_p = client.post("/api/upload/products", files={"file": ("products.csv", PRODUCTS_CSV, "text/csv")})
    assert r_p.status_code == 200
    assert r_p.json()["status"] == "valid"

    r_i = client.post("/api/upload/inventory", files={"file": ("inventory.csv", INVENTORY_CSV, "text/csv")})
    assert r_i.status_code == 200
    assert r_i.json()["status"] == "valid"

    r_s = client.post("/api/upload/sales", files={"file": ("sales.csv", SALES_CSV, "text/csv")})
    assert r_s.status_code == 200
    assert r_s.json()["status"] == "valid"

    # 2. Process datasets
    r_proc = client.post("/api/process", json={"reorder_multiplier": 2.0})
    assert r_proc.status_code == 200
    proc_data = r_proc.json()
    assert proc_data["run"]["status"] == "completed"
    # Revenue: (2*190) + (5*35) + (6*25) = 380 + 175 + 150 = 705.00
    assert proc_data["run"]["total_revenue"] == 705.0
    assert proc_data["run"]["total_orders"] == 3
    assert proc_data["run"]["units_sold"] == 13
    assert proc_data["run"]["average_order_value"] == 235.0
    assert proc_data["report"] is not None
    report_id = proc_data["report"]["id"]
    run_id = proc_data["run"]["id"]

    # 3. Dashboard summary
    r_sum = client.get("/api/dashboard/summary")
    assert r_sum.status_code == 200
    summary = r_sum.json()
    assert summary["has_data"] is True
    assert summary["total_revenue"] == 705.0
    assert summary["low_stock_items"] == 1       # FC-201 (5 left <= 12)
    assert summary["out_of_stock_items"] == 1    # RC-301 (oversold -> 0)
    assert summary["discrepancy_items"] == 1

    # 4. Sales analytics with date filter
    r_sales = client.get("/api/dashboard/sales", params={"start_date": "2026-11-02"})
    assert r_sales.status_code == 200
    assert len(r_sales.json()["daily_sales_trends"]) == 2

    # 5. Inventory & Low-stock alerts
    r_inv = client.get("/api/dashboard/inventory")
    assert r_inv.status_code == 200
    assert r_inv.json()["discrepancy_count"] == 1

    r_alerts = client.get("/api/alerts/low-stock")
    assert r_alerts.status_code == 200
    assert r_alerts.json()["total_alerts"] == 2

    # 6. List reports & download Excel workbook
    r_reps = client.get("/api/reports")
    assert r_reps.status_code == 200
    assert len(r_reps.json()) == 1

    r_dl = client.get(f"/api/reports/{report_id}/download")
    assert r_dl.status_code == 200
    assert "spreadsheetml" in r_dl.headers["content-type"]
    wb = load_workbook(BytesIO(r_dl.content))
    assert len(wb.sheetnames) == 5

    # 7. History endpoints
    r_hist = client.get("/api/history")
    assert r_hist.status_code == 200
    assert len(r_hist.json()) == 1

    r_detail = client.get(f"/api/history/{run_id}")
    assert r_detail.status_code == 200
    assert len(r_detail.json()["inventory_discrepancies"]) == 1

    # 8. Failed run preserves previous successful dashboard & reports
    bad_products = b"wrong_col\n123\n"
    client.post("/api/upload/products", files={"file": ("bad_products.csv", bad_products, "text/csv")})
    r_fail = client.post("/api/process")
    assert r_fail.status_code == 422

    # Previous completed run is still returned by dashboard summary!
    r_sum_after = client.get("/api/dashboard/summary")
    assert r_sum_after.status_code == 200
    assert r_sum_after.json()["run_id"] == run_id
    assert len(client.get("/api/history").json()) == 2
