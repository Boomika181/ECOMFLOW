# EcomFlow REST API Documentation

Base URL (local development): `http://127.0.0.1:8000`
Interactive Swagger UI: `http://127.0.0.1:8000/docs`

---

## Endpoints

### 1. System Health

- **`GET /api/health`**
  - Returns API health status, database engine (`sqlite` or `postgresql`), server timestamp, and metadata for the latest uploaded datasets.

### 2. Dataset Uploads & Validation

All upload endpoints accept `multipart/form-data` with field `file` (`.csv` only, max size configured via `MAX_UPLOAD_SIZE_MB`).

- **`POST /api/upload/products`**
  - Required columns: `product_id`, `product_name`, `category`, `unit_cost`, `selling_price`
- **`POST /api/upload/inventory`**
  - Required columns: `product_id`, `available_stock`, `reorder_level`, `warehouse`
- **`POST /api/upload/sales`**
  - Required columns: `order_id`, `order_date`, `product_id`, `quantity`, `unit_price`, `sales_channel`
- **`GET /api/uploads/latest`**
  - Returns the latest validation summary for each of `products`, `inventory`, and `sales`.

**Validation Response Fields:**
`status` (`valid` | `valid_with_warnings` | `invalid`), `total_rows`, `valid_rows`, `invalid_rows`, `duplicate_rows`, `missing_columns`, `errors[]`.

### 3. Processing Engine

- **`POST /api/process`**
  - Optional JSON body:
    ```json
    {
      "reorder_multiplier": 2.0,
      "reorder_level_overrides": {}
    }
    ```
  - Validates and merges the latest uploaded `products`, `inventory`, and `sales` CSVs, computes sales analytics and inventory reconciliation, generates a 5-sheet `.xlsx` report, and records the run in SQLite.
  - Returns `400` if any of the 3 datasets has not been uploaded yet; returns `422` if processing fails (while preserving previous successful runs).

### 4. Dashboard & Analytics

- **`GET /api/dashboard/summary`**
  - Returns KPI cards (revenue, orders, units sold, AOV, low-stock count, out-of-stock count, discrepancy count), daily revenue trend, channel breakdown, top-selling products, and inventory status breakdown.
- **`GET /api/dashboard/sales`**
  - Optional query params: `start_date=YYYY-MM-DD`, `end_date=YYYY-MM-DD`.
  - Returns full product-wise, category-wise, channel-wise, daily trend, best-selling, and lowest-performing product analytics.
- **`GET /api/dashboard/inventory`**
  - Optional query params: `status` (`All`, `In Stock`, `Low Stock`, `Out of Stock`, `Oversold / Discrepancy`), `search` (SKU, product name, category, warehouse).
  - Returns reconciled opening stock, units sold, closing stock, reorder thresholds, status, and discrepancy notes.
- **`GET /api/alerts/low-stock`**
  - Returns prioritized restocking recommendations (`Critical`, `High`, `Medium`) with suggested reorder quantities.

### 5. Reports

- **`GET /api/reports`**
  - Lists all generated Excel workbooks with metadata (filename, size, timestamp, KPIs).
- **`GET /api/reports/{report_id}/download`**
  - Downloads the `.xlsx` workbook with `Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.

### 6. Processing History

- **`GET /api/history`**
  - Lists all past processing runs (`completed` and `failed`) ordered by newest first.
- **`GET /api/history/{run_id}`**
  - Returns full run metadata, Data Quality summary with row-level validation errors, and any oversold inventory discrepancies.
