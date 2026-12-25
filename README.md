# EcomFlow — Python-Powered E-commerce Operations & Inventory Automation System

> **From Raw Data to Operational Clarity.**

EcomFlow is a full-stack e-commerce operations automation application built with **Python (FastAPI, Pandas, NumPy, OpenPyXL, SQLAlchemy)** and **React + TypeScript (Vite, Tailwind CSS, Recharts)**. It automates CSV ingestion, row-level data quality validation, sales analytics, deterministic inventory reconciliation, restock alerting, and formatted multi-sheet Excel reporting.

---

## Key Features

- **CSV Upload & Strict Validation**: Drag-and-drop upload for `products.csv`, `inventory.csv`, and `sales.csv`. Detects missing required columns, empty or malformed files, invalid numeric values, negative/zero quantities, invalid dates, duplicate order records, and unknown `product_id`s without silently discarding invalid rows.
- **Deterministic Sales Analytics**: Calculates total revenue, unique orders, units sold, Average Order Value (AOV), product/category/channel breakdowns, estimated profit margins, and daily sales trends strictly from validated records.
- **Inventory Reconciliation & Oversell Protection**: Computes `Closing Stock = Opening Stock - Valid Units Sold`. Never allows silent negative stock—when valid orders exceed opening stock, closing stock is clamped to `0` and flagged as an **Oversold / Discrepancy** alert with an audit note.
- **Automated 5-Sheet Excel Reports**: Generates downloadable `.xlsx` workbooks via OpenPyXL containing:
  1. `Executive Summary` (KPIs with live Excel formulas)
  2. `Sales Analysis` (Product, Category, Channel, and Daily trends)
  3. `Inventory Report` (Conditional formatting, frozen headers, auto-filters, totals)
  4. `Restock Alerts` (Prioritized purchase recommendations)
  5. `Data Quality` (Row counts and granular validation error log)
- **Operational Dashboard & Audit History**: Interactive React dashboard with 8 sections (`Overview`, `Data Upload`, `Sales Analytics`, `Inventory Management`, `Restock Alerts`, `Reports`, `Processing History`, `Settings`) backed by local SQLite persistence.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, Pandas, NumPy, OpenPyXL, Pydantic v2, SQLAlchemy 2.0 |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React |
| **Database** | SQLite (`ecomflow.db`, local file-based storage via SQLAlchemy repository layer) |
| **Testing** | Pytest, FastAPI TestClient (`httpx`), TypeScript compiler (`tsc`) |

---

## Architecture Overview

```text
React + TypeScript SPA (Vite / Tailwind / Recharts)
        │  HTTP JSON, Multipart CSV Uploads, XLSX Downloads
        ▼
FastAPI API Layer (backend/app/api/routes.py)
        │  Pydantic v2 Validation & Upload Security Guards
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
SQLite Database (ecomflow.db)
```

For deeper architectural details, see [docs/architecture.md](docs/architecture.md).

---

## Project Structure

```text
Ecomflow/
├── backend/
│   ├── app/
│   │   ├── main.py                   # FastAPI app, CORS, global error handling
│   │   ├── api/routes.py             # REST API endpoints
│   │   ├── core/                     # Environment settings & upload security
│   │   ├── database/                 # SQLAlchemy session & repository layer
│   │   ├── models/                   # ORM models (UploadedDataset, ProcessingRun, ReportRecord)
│   │   ├── schemas/                  # Pydantic v2 request/response schemas
│   │   └── services/                 # Cleaning, validation, analytics, inventory, Excel services
│   ├── tests/                        # Pytest unit & API integration tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/               # Layout, KpiCard, StatusBadge
│   │   ├── pages/                    # 8 dashboard pages
│   │   ├── services/api.ts           # Typed API client
│   │   └── types/api.ts              # TypeScript interfaces
│   └── package.json
├── sample_data/                      # Synthetic household e-commerce CSV datasets
├── generated_reports/                # Runtime Excel workbook output directory
├── uploads/                          # Controlled CSV upload storage directory
├── scripts/generate_sample_data.py   # Deterministic synthetic data generator
├── docs/
│   ├── architecture.md
│   └── api_documentation.md
├── .env.example
└── README.md
```

---

## Installation & Setup

### Prerequisites
- **Python 3.11+**
- **Node.js 20+** and **npm**

### 1. Environment Configuration

```bash
cp .env.example .env
```

### 2. Backend Setup

```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt
```

### 3. Frontend Setup

```bash
cd frontend
npm install
cd ..
```

---

## Running the Application

Run the backend and frontend in two separate terminals from the project root:

### Backend (FastAPI on port 8000)

```bash
PYTHONPATH=backend backend/.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/health`

### Frontend (React + Vite on port 5173)

```bash
cd frontend && npm run dev
```

- Dashboard UI: `http://localhost:5173`

---

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service health, database status, and latest upload summary |
| `POST` | `/api/upload/products` | Upload and validate `products.csv` |
| `POST` | `/api/upload/inventory` | Upload and validate `inventory.csv` |
| `POST` | `/api/upload/sales` | Upload and validate `sales.csv` |
| `GET` | `/api/uploads/latest` | Retrieve latest validation summaries for all 3 datasets |
| `POST` | `/api/process` | Run cleaning, analytics, inventory reconciliation, and Excel generation |
| `GET` | `/api/dashboard/summary` | Overview KPIs, trends, channel split, top products, inventory status |
| `GET` | `/api/dashboard/sales` | Detailed sales analytics with optional `start_date` and `end_date` filters |
| `GET` | `/api/dashboard/inventory` | Reconciled inventory table with optional `status` and `search` filters |
| `GET` | `/api/alerts/low-stock` | Prioritized low-stock, out-of-stock, and oversold restock alerts |
| `GET` | `/api/reports` | List all generated Excel workbooks |
| `GET` | `/api/reports/{report_id}/download` | Download a generated `.xlsx` workbook |
| `GET` | `/api/history` | List all processing runs (`completed` and `failed`) |
| `GET` | `/api/history/{run_id}` | Detailed logs, validation errors, and discrepancies for a run |

Full API reference: [docs/api_documentation.md](docs/api_documentation.md).

---

## Synthetic Sample Datasets

All files in `sample_data/` are **100% synthetic** datasets created for a fictional household water-filtration e-commerce store. No real company or customer data is used.

- `sample_data/products.csv` — 18 synthetic SKUs across Water Filters, Filter Cartridges, Replacement Components, and Household Accessories.
- `sample_data/inventory.csv` — Opening stock and reorder thresholds across 3 synthetic warehouses (`WH-NORTH`, `WH-CENTRAL`, `WH-WEST`), calibrated to demonstrate In Stock, Low Stock, Out of Stock, and Oversold / Discrepancy scenarios.
- `sample_data/sales.csv` — 145 valid synthetic sales orders across 30 days.
- `sample_data/invalid_sales.csv` — Intentionally malformed dataset containing duplicate orders, invalid dates, negative/zero quantities, non-numeric prices, missing fields, and unknown product IDs to test validation error reporting.

To regenerate the synthetic datasets deterministically:

```bash
backend/.venv/bin/python scripts/generate_sample_data.py
```

---

## Running Tests & Builds

### Backend Tests (Pytest)

```bash
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests -v
```

### Frontend TypeScript Check & Production Build

```bash
cd frontend && npm run build
```
