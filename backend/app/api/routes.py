from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import safe_resolve_path
from app.database.repository import DataRepository
from app.database.session import get_db
from app.schemas.schemas import (
    DashboardSummaryResponse,
    DataQualitySummary,
    DatasetValidationSummary,
    HealthResponse,
    InventoryDashboardResponse,
    InventoryItemReport,
    LowStockAlertsResponse,
    ProcessExecutionResponse,
    ProcessingRunDetail,
    ProcessingRunSummary,
    ProcessRequest,
    ReportMetadata,
    SalesAnalyticsResponse,
    ValidationIssue,
)
from app.services.processing_service import ProcessingService

router = APIRouter(prefix="/api", tags=["EcomFlow API"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    repo = DataRepository(db)
    uploads = repo.get_latest_uploads_map()
    upload_info: Dict[str, Optional[dict]] = {}
    for key, rec in uploads.items():
        if rec is None:
            upload_info[key] = None
        else:
            upload_info[key] = {
                "filename": rec.original_filename,
                "status": rec.validation_status,
                "valid_rows": rec.valid_rows,
                "invalid_rows": rec.invalid_rows,
                "uploaded_at": rec.uploaded_at.isoformat(),
            }
    return HealthResponse(
        status="healthy",
        service="EcomFlow Operations & Inventory API",
        version="1.0.0",
        database="sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
        timestamp=datetime.now(timezone.utc),
        uploaded_datasets=upload_info,
    )


@router.get("/uploads/latest", response_model=Dict[str, Optional[DatasetValidationSummary]])
def get_latest_uploads(db: Session = Depends(get_db)):
    repo = DataRepository(db)
    uploads = repo.get_latest_uploads_map()
    response: Dict[str, Optional[DatasetValidationSummary]] = {}
    for key, rec in uploads.items():
        if rec is None:
            response[key] = None
            continue
        parsed = repo.parse_json_field(rec.validation_summary_json) or {}
        errors = [ValidationIssue(**e) for e in parsed.get("errors", [])]
        response[key] = DatasetValidationSummary(
            dataset_type=rec.dataset_type,
            filename=rec.original_filename,
            file_size_bytes=rec.file_size_bytes,
            upload_id=rec.id,
            uploaded_at=rec.uploaded_at,
            status=rec.validation_status,
            total_rows=rec.total_rows,
            valid_rows=rec.valid_rows,
            invalid_rows=rec.invalid_rows,
            duplicate_rows=rec.duplicate_rows,
            missing_columns=parsed.get("missing_columns", []),
            errors=errors,
        )
    return response


@router.post("/upload/sales", response_model=DatasetValidationSummary)
async def upload_sales_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await file.read()
    service = ProcessingService(db)
    return service.handle_upload("sales", file.filename or "", content)


@router.post("/upload/inventory", response_model=DatasetValidationSummary)
async def upload_inventory_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await file.read()
    service = ProcessingService(db)
    return service.handle_upload("inventory", file.filename or "", content)


@router.post("/upload/products", response_model=DatasetValidationSummary)
async def upload_products_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await file.read()
    service = ProcessingService(db)
    return service.handle_upload("products", file.filename or "", content)


@router.post("/process", response_model=ProcessExecutionResponse)
def process_datasets(
    payload: Optional[ProcessRequest] = None,
    db: Session = Depends(get_db),
):
    req = payload or ProcessRequest()
    service = ProcessingService(db)
    return service.process_latest_datasets(
        reorder_multiplier=req.reorder_multiplier,
        reorder_level_overrides=req.reorder_level_overrides,
    )


@router.get("/dashboard/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(db: Session = Depends(get_db)):
    repo = DataRepository(db)
    run = repo.get_latest_completed_run()
    if run is None:
        return DashboardSummaryResponse(has_data=False)

    snapshot = repo.parse_json_field(run.analytics_json) or {}
    sales = snapshot.get("sales_analytics", {})
    inv = snapshot.get("inventory_report", {})

    return DashboardSummaryResponse(
        has_data=True,
        run_id=run.id,
        last_processed_at=run.created_at,
        total_revenue=run.total_revenue,
        total_orders=run.total_orders,
        units_sold=run.units_sold,
        average_order_value=run.average_order_value,
        low_stock_items=run.low_stock_count,
        out_of_stock_items=run.out_of_stock_count,
        discrepancy_items=inv.get("discrepancy_count", 0),
        total_products=inv.get("total_skus", 0),
        inventory_status_breakdown=inv.get("status_breakdown", {}),
        daily_revenue_trend=sales.get("daily_sales_trends", []),
        sales_by_channel=sales.get("revenue_by_channel", []),
        top_selling_products=sales.get("best_selling_products", []),
        latest_report_id=run.report_id,
        latest_report_filename=run.report_filename,
    )


@router.get("/dashboard/sales", response_model=SalesAnalyticsResponse)
def get_dashboard_sales(
    start_date: Optional[str] = Query(default=None, description="Filter daily trends from YYYY-MM-DD"),
    end_date: Optional[str] = Query(default=None, description="Filter daily trends to YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    repo = DataRepository(db)
    run = repo.get_latest_completed_run()
    if run is None:
        return SalesAnalyticsResponse(has_data=False)

    snapshot = repo.parse_json_field(run.analytics_json) or {}
    sales = snapshot.get("sales_analytics", {})
    daily = sales.get("daily_sales_trends", [])

    if start_date:
        daily = [pt for pt in daily if pt["date"] >= start_date]
    if end_date:
        daily = [pt for pt in daily if pt["date"] <= end_date]

    return SalesAnalyticsResponse(
        has_data=True,
        run_id=run.id,
        total_revenue=sales.get("total_revenue", 0.0),
        total_orders=sales.get("total_orders", 0),
        units_sold=sales.get("units_sold", 0),
        average_order_value=sales.get("average_order_value", 0.0),
        revenue_by_product=sales.get("revenue_by_product", []),
        revenue_by_category=sales.get("revenue_by_category", []),
        revenue_by_channel=sales.get("revenue_by_channel", []),
        daily_sales_trends=daily,
        best_selling_products=sales.get("best_selling_products", []),
        lowest_performing_products=sales.get("lowest_performing_products", []),
    )


@router.get("/dashboard/inventory", response_model=InventoryDashboardResponse)
def get_dashboard_inventory(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    repo = DataRepository(db)
    run = repo.get_latest_completed_run()
    if run is None:
        return InventoryDashboardResponse(has_data=False)

    snapshot = repo.parse_json_field(run.analytics_json) or {}
    inv = snapshot.get("inventory_report", {})
    items = inv.get("items", [])

    if status_filter and status_filter != "All":
        items = [i for i in items if i["status"] == status_filter]
    if search:
        q = search.strip().lower()
        items = [
            i
            for i in items
            if q in i["product_id"].lower()
            or q in i["product_name"].lower()
            or q in i["category"].lower()
            or q in i["warehouse"].lower()
        ]

    return InventoryDashboardResponse(
        has_data=True,
        run_id=run.id,
        total_skus=inv.get("total_skus", 0),
        in_stock_count=inv.get("in_stock_count", 0),
        low_stock_count=inv.get("low_stock_count", 0),
        out_of_stock_count=inv.get("out_of_stock_count", 0),
        discrepancy_count=inv.get("discrepancy_count", 0),
        items=items,
    )


@router.get("/alerts/low-stock", response_model=LowStockAlertsResponse)
def get_low_stock_alerts(db: Session = Depends(get_db)):
    repo = DataRepository(db)
    run = repo.get_latest_completed_run()
    if run is None:
        return LowStockAlertsResponse(has_data=False)

    snapshot = repo.parse_json_field(run.analytics_json) or {}
    inv = snapshot.get("inventory_report", {})
    alerts = inv.get("restock_alerts", [])

    critical = sum(1 for a in alerts if a["priority"] == "Critical")
    high = sum(1 for a in alerts if a["priority"] == "High")
    medium = sum(1 for a in alerts if a["priority"] == "Medium")

    return LowStockAlertsResponse(
        has_data=True,
        run_id=run.id,
        total_alerts=len(alerts),
        critical_count=critical,
        high_count=high,
        medium_count=medium,
        alerts=alerts,
    )


@router.get("/reports", response_model=List[ReportMetadata])
def list_reports(db: Session = Depends(get_db)):
    repo = DataRepository(db)
    records = repo.list_reports()
    return [
        ReportMetadata(
            id=r.id,
            run_id=r.run_id,
            filename=r.filename,
            file_size_bytes=r.file_size_bytes,
            created_at=r.created_at,
            total_revenue=r.total_revenue,
            total_orders=r.total_orders,
            low_stock_count=r.low_stock_count,
            out_of_stock_count=r.out_of_stock_count,
        )
        for r in records
    ]


@router.get("/reports/{report_id}/download")
def download_report(report_id: str, db: Session = Depends(get_db)):
    repo = DataRepository(db)
    record = repo.get_report(report_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested report was not found.",
        )

    file_path = safe_resolve_path(settings.reports_path, record.filename)
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report file is no longer available on disk.",
        )

    return FileResponse(
        path=str(file_path),
        filename=record.filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/history", response_model=List[ProcessingRunSummary])
def get_processing_history(db: Session = Depends(get_db)):
    repo = DataRepository(db)
    runs = repo.list_processing_runs()
    return [ProcessingService._to_run_summary(r) for r in runs]


@router.get("/history/{run_id}", response_model=ProcessingRunDetail)
def get_processing_run_detail(run_id: str, db: Session = Depends(get_db)):
    repo = DataRepository(db)
    run = repo.get_processing_run(run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Processing run not found.",
        )

    snapshot = repo.parse_json_field(run.analytics_json) or {}
    dq_raw = snapshot.get("data_quality")
    inv_raw = snapshot.get("inventory_report", {})
    discrepancies = [
        InventoryItemReport(**item)
        for item in inv_raw.get("items", [])
        if item.get("has_discrepancy")
    ]

    summary = ProcessingService._to_run_summary(run)
    return ProcessingRunDetail(
        **summary.model_dump(),
        data_quality=DataQualitySummary(**dq_raw) if dq_raw else None,
        inventory_discrepancies=discrepancies,
    )
