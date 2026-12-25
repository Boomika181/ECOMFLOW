# EcomFlow Architecture

## High-Level Overview

EcomFlow follows a clean layered architecture separating HTTP routing, business logic, data persistence, and presentation:

```text
React + TypeScript SPA (Vite / Tailwind / Recharts)
        │  HTTP JSON & Multipart CSV / XLSX Blob
        ▼
FastAPI API Layer (backend/app/api/routes.py)
        │  Pydantic v2 Validation & Security Guards
        ▼
Processing Orchestrator (backend/app/services/processing_service.py)
   ├── Data Cleaning & Validation (data_cleaning.py, data_validation.py)
   ├── Sales Analytics Engine (sales_analytics.py)
   ├── Inventory Reconciliation Engine (inventory_engine.py)
   └── Excel Workbook Generator (excel_reports.py)
        │
        ▼
Repository Layer (backend/app/database/repository.py)
        │  SQLAlchemy 2.0 ORM
        ▼
SQLite (default local) / PostgreSQL (via DATABASE_URL)
```

---

## Core Design Principles

### 1. Separation of Concerns
FastAPI route handlers in `api/routes.py` only parse requests, invoke services, and return Pydantic schemas. All Pandas/NumPy transformations, validation rules, inventory math, and OpenPyXL formatting live in pure, unit-testable service modules under `backend/app/services/`.

### 2. Strict Data Integrity
- **No silent row drops**: Every rejected row generates a structured `ValidationIssue(row_number, field, value, message, severity)` returned immediately on upload and persisted into the run's Data Quality report.
- **No silent negative inventory**: When `valid_units_sold > opening_stock`, the inventory engine clamps `closing_stock` to `0`, records `oversold_units`, marks the SKU as `Oversold / Discrepancy`, and attaches an audit explanation.
- **Failure isolation**: If a processing run fails (e.g., due to a structurally invalid file), the failure is logged in `processing_runs` with `status="failed"`, while previous `completed` runs, dashboard metrics, and generated Excel reports remain intact.

### 3. Security Controls
- Uploaded filenames are sanitized (`app/core/security.py`), rejecting path traversal (`..`, `/`, `\`) and enforcing `.csv` extensions.
- Upload payload sizes are bounded by `MAX_UPLOAD_SIZE_MB`.
- Files are stored in controlled directories (`uploads/` and `generated_reports/`) using collision-free generated names, and all downloads verify `resolved_path.is_relative_to(base_dir)`.
- Global exception handling prevents internal file paths or stack traces from leaking to clients.

### 4. Database Portability
All database access goes through `DataRepository` (`backend/app/database/repository.py`) using SQLAlchemy 2.0. Local setups run immediately with SQLite (`ecomflow.db`), and production deployments can switch to PostgreSQL by setting `DATABASE_URL=postgresql+psycopg://...` in `.env`.
