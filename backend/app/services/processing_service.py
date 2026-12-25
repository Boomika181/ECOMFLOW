import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    build_stored_filename,
    safe_resolve_path,
    sanitize_filename,
    validate_upload_bytes,
)
from app.database.repository import DataRepository
from app.models.db_models import ProcessingRun, ReportRecord, UploadedDataset
from app.schemas.schemas import (
    DataQualitySummary,
    DatasetValidationSummary,
    ProcessExecutionResponse,
    ProcessingRunSummary,
    ReportMetadata,
    ValidationIssue,
)
from app.services.data_cleaning import load_csv_safely
from app.services.data_validation import (
    ValidationResult,
    validate_inventory_df,
    validate_products_df,
    validate_sales_df,
)
from app.services.excel_reports import generate_excel_report
from app.services.inventory_engine import reconcile_inventory
from app.services.sales_analytics import compute_sales_analytics


class ProcessingService:
    """Orchestrates dataset uploads, validation, analytics, inventory reconciliation, and Excel reporting."""

    def __init__(self, db: Session, upload_dir: Optional[Path] = None, reports_dir: Optional[Path] = None):
        self.repo = DataRepository(db)
        self.upload_dir = upload_dir or settings.upload_path
        self.reports_dir = reports_dir or settings.reports_path

    def handle_upload(
        self, dataset_type: str, original_filename: str, content: bytes
    ) -> DatasetValidationSummary:
        sanitized = sanitize_filename(original_filename)
        validate_upload_bytes(content, settings.max_upload_size_mb)

        df, parse_error = load_csv_safely(content)
        if parse_error or df is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=parse_error or "Could not parse uploaded CSV.",
            )

        # If products are already uploaded, use their IDs for cross-checking sales/inventory on upload
        known_product_ids = None
        if dataset_type in {"sales", "inventory"}:
            known_product_ids = self._load_known_product_ids()

        if dataset_type == "products":
            result = validate_products_df(df)
        elif dataset_type == "inventory":
            result = validate_inventory_df(df, known_product_ids=known_product_ids)
        elif dataset_type == "sales":
            result = validate_sales_df(df, known_product_ids=known_product_ids)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported dataset type: {dataset_type}",
            )

        stored_name = build_stored_filename(dataset_type, sanitized)
        target_path = safe_resolve_path(self.upload_dir, stored_name)
        target_path.write_bytes(content)

        upload_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        summary_payload = {
            "missing_columns": result.missing_columns,
            "errors": [e.model_dump() for e in result.errors],
        }

        record = UploadedDataset(
            id=upload_id,
            dataset_type=dataset_type,
            original_filename=sanitized,
            stored_filename=stored_name,
            file_size_bytes=len(content),
            total_rows=result.total_rows,
            valid_rows=result.valid_rows,
            invalid_rows=result.invalid_rows,
            duplicate_rows=result.duplicate_rows,
            validation_status=result.status,
            validation_summary_json=json.dumps(summary_payload),
            uploaded_at=now,
        )
        self.repo.save_uploaded_dataset(record)

        return DatasetValidationSummary(
            dataset_type=dataset_type,
            filename=sanitized,
            file_size_bytes=len(content),
            upload_id=upload_id,
            uploaded_at=now,
            status=result.status,
            total_rows=result.total_rows,
            valid_rows=result.valid_rows,
            invalid_rows=result.invalid_rows,
            duplicate_rows=result.duplicate_rows,
            missing_columns=result.missing_columns,
            errors=result.errors,
        )

    def _load_known_product_ids(self) -> Optional[set]:
        latest_products = self.repo.get_latest_upload("products")
        if not latest_products:
            return None
        try:
            path = safe_resolve_path(self.upload_dir, latest_products.stored_filename)
            df, err = load_csv_safely(path)
            if err or df is None:
                return None
            res = validate_products_df(df)
            if res.clean_df.empty:
                return None
            return set(res.clean_df["product_id"].astype(str).tolist())
        except Exception:
            return None

    def process_latest_datasets(
        self,
        reorder_multiplier: float = 2.0,
        reorder_level_overrides: Optional[Dict[str, int]] = None,
    ) -> ProcessExecutionResponse:
        uploads = self.repo.get_latest_uploads_map()
        missing = [k for k, v in uploads.items() if v is None]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required uploaded datasets before processing: {', '.join(missing)}.",
            )

        products_rec = uploads["products"]
        inventory_rec = uploads["inventory"]
        sales_rec = uploads["sales"]
        assert products_rec and inventory_rec and sales_rec

        run_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)

        try:
            products_df, err_p = load_csv_safely(
                safe_resolve_path(self.upload_dir, products_rec.stored_filename)
            )
            inventory_df, err_i = load_csv_safely(
                safe_resolve_path(self.upload_dir, inventory_rec.stored_filename)
            )
            sales_df, err_s = load_csv_safely(
                safe_resolve_path(self.upload_dir, sales_rec.stored_filename)
            )

            if err_p or products_df is None:
                raise ValueError(f"Products file error: {err_p}")
            if err_i or inventory_df is None:
                raise ValueError(f"Inventory file error: {err_i}")
            if err_s or sales_df is None:
                raise ValueError(f"Sales file error: {err_s}")

            prod_val = validate_products_df(products_df)
            if prod_val.valid_rows == 0:
                raise ValueError(
                    "Products dataset has 0 valid rows. Fix products.csv validation errors before processing."
                )

            known_ids = set(prod_val.clean_df["product_id"].astype(str).tolist())
            inv_val = validate_inventory_df(inventory_df, known_product_ids=known_ids)
            if inv_val.valid_rows == 0:
                raise ValueError(
                    "Inventory dataset has 0 valid rows matching the products catalog."
                )

            sales_val = validate_sales_df(sales_df, known_product_ids=known_ids)
            if sales_val.missing_columns:
                raise ValueError(
                    f"Sales dataset is missing required columns: {', '.join(sales_val.missing_columns)}"
                )

            sales_analytics = compute_sales_analytics(sales_val.clean_df, prod_val.clean_df)
            inventory_report = reconcile_inventory(
                valid_inventory_df=inv_val.clean_df,
                valid_sales_df=sales_val.clean_df,
                valid_products_df=prod_val.clean_df,
                reorder_multiplier=reorder_multiplier,
                reorder_level_overrides=reorder_level_overrides,
            )

            combined_errors = self._collect_errors(prod_val, inv_val, sales_val)
            total_rows = prod_val.total_rows + inv_val.total_rows + sales_val.total_rows
            valid_rows = prod_val.valid_rows + inv_val.valid_rows + sales_val.valid_rows
            invalid_rows = prod_val.invalid_rows + inv_val.invalid_rows + sales_val.invalid_rows
            duplicate_rows = (
                prod_val.duplicate_rows + inv_val.duplicate_rows + sales_val.duplicate_rows
            )

            data_quality = DataQualitySummary(
                total_rows_received=total_rows,
                valid_rows=valid_rows,
                invalid_rows=invalid_rows,
                duplicate_records=duplicate_rows,
                sales_total_rows=sales_val.total_rows,
                sales_valid_rows=sales_val.valid_rows,
                sales_invalid_rows=sales_val.invalid_rows,
                sales_duplicate_rows=sales_val.duplicate_rows,
                inventory_total_rows=inv_val.total_rows,
                inventory_valid_rows=inv_val.valid_rows,
                inventory_invalid_rows=inv_val.invalid_rows,
                products_total_rows=prod_val.total_rows,
                products_valid_rows=prod_val.valid_rows,
                products_invalid_rows=prod_val.invalid_rows,
                errors=combined_errors,
            )

            # Generate Excel workbook
            report_id = str(uuid.uuid4())
            ts_slug = now.strftime("%Y%m%d_%H%M%S")
            report_filename = f"ecomflow_report_{ts_slug}_{run_id[:8]}.xlsx"
            report_path = safe_resolve_path(self.reports_dir, report_filename)

            generate_excel_report(
                output_path=report_path,
                run_id=run_id,
                generated_at=now,
                sales_analytics=sales_analytics,
                inventory_report=inventory_report,
                data_quality=data_quality.model_dump(),
            )
            file_size = report_path.stat().st_size

            snapshot = {
                "sales_analytics": sales_analytics,
                "inventory_report": inventory_report,
                "data_quality": data_quality.model_dump(),
                "reorder_multiplier": reorder_multiplier,
            }

            run_record = ProcessingRun(
                id=run_id,
                created_at=now,
                status="completed",
                error_message=None,
                sales_filename=sales_rec.original_filename,
                inventory_filename=inventory_rec.original_filename,
                products_filename=products_rec.original_filename,
                total_records=total_rows,
                valid_records=valid_rows,
                invalid_records=invalid_rows,
                duplicate_records=duplicate_rows,
                total_revenue=sales_analytics["total_revenue"],
                total_orders=sales_analytics["total_orders"],
                units_sold=sales_analytics["units_sold"],
                average_order_value=sales_analytics["average_order_value"],
                low_stock_count=inventory_report["low_stock_count"],
                out_of_stock_count=inventory_report["out_of_stock_count"],
                report_id=report_id,
                report_filename=report_filename,
                analytics_json=json.dumps(snapshot),
            )

            report_record = ReportRecord(
                id=report_id,
                run_id=run_id,
                filename=report_filename,
                file_size_bytes=file_size,
                created_at=now,
                total_revenue=sales_analytics["total_revenue"],
                total_orders=sales_analytics["total_orders"],
                low_stock_count=inventory_report["low_stock_count"],
                out_of_stock_count=inventory_report["out_of_stock_count"],
            )

            self.repo.save_processing_run_and_report(run_record, report_record)

            warnings: List[str] = []
            if invalid_rows > 0:
                warnings.append(
                    f"{invalid_rows} invalid row(s) were excluded from calculations and logged in Data Quality."
                )
            if inventory_report["discrepancy_count"] > 0:
                warnings.append(
                    f"{inventory_report['discrepancy_count']} SKU(s) had valid orders exceeding opening stock and were flagged as oversold discrepancies."
                )

            return ProcessExecutionResponse(
                run=self._to_run_summary(run_record),
                data_quality=data_quality,
                report=ReportMetadata(
                    id=report_record.id,
                    run_id=report_record.run_id,
                    filename=report_record.filename,
                    file_size_bytes=report_record.file_size_bytes,
                    created_at=report_record.created_at,
                    total_revenue=report_record.total_revenue,
                    total_orders=report_record.total_orders,
                    low_stock_count=report_record.low_stock_count,
                    out_of_stock_count=report_record.out_of_stock_count,
                ),
                warnings=warnings,
            )

        except Exception as exc:
            # Record failed processing run while preserving previous successful runs & reports
            failed_run = ProcessingRun(
                id=run_id,
                created_at=now,
                status="failed",
                error_message=str(exc),
                sales_filename=sales_rec.original_filename,
                inventory_filename=inventory_rec.original_filename,
                products_filename=products_rec.original_filename,
                total_records=0,
                valid_records=0,
                invalid_records=0,
                duplicate_records=0,
            )
            self.repo.save_processing_run_and_report(failed_run, None)
            raise HTTPException(
                status_code=422,
                detail=f"Processing failed: {exc}",
            )

    @staticmethod
    def _collect_errors(
        prod_val: ValidationResult, inv_val: ValidationResult, sales_val: ValidationResult
    ) -> List[ValidationIssue]:
        tagged: List[ValidationIssue] = []
        for prefix, res in (("products", prod_val), ("inventory", inv_val), ("sales", sales_val)):
            for issue in res.errors:
                tagged.append(
                    ValidationIssue(
                        row_number=issue.row_number,
                        field=f"{prefix}.{issue.field}",
                        value=issue.value,
                        message=issue.message,
                        severity=issue.severity,
                    )
                )
        return tagged

    @staticmethod
    def _to_run_summary(run: ProcessingRun) -> ProcessingRunSummary:
        return ProcessingRunSummary(
            id=run.id,
            created_at=run.created_at,
            status=run.status,
            error_message=run.error_message,
            sales_filename=run.sales_filename,
            inventory_filename=run.inventory_filename,
            products_filename=run.products_filename,
            total_records=run.total_records,
            valid_records=run.valid_records,
            invalid_records=run.invalid_records,
            duplicate_records=run.duplicate_records,
            total_revenue=run.total_revenue,
            total_orders=run.total_orders,
            units_sold=run.units_sold,
            average_order_value=run.average_order_value,
            low_stock_count=run.low_stock_count,
            out_of_stock_count=run.out_of_stock_count,
            report_id=run.report_id,
            report_filename=run.report_filename,
        )
