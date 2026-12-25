import json
from typing import Dict, List, Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.db_models import ProcessingRun, ReportRecord, UploadedDataset


class DataRepository:
    """Data access layer abstracting SQLAlchemy queries for SQLite/PostgreSQL portability."""

    def __init__(self, db: Session):
        self.db = db

    def save_uploaded_dataset(self, dataset: UploadedDataset) -> UploadedDataset:
        try:
            self.db.add(dataset)
            self.db.commit()
            self.db.refresh(dataset)
            return dataset
        except Exception:
            self.db.rollback()
            raise

    def get_latest_upload(self, dataset_type: str) -> Optional[UploadedDataset]:
        stmt = (
            select(UploadedDataset)
            .where(UploadedDataset.dataset_type == dataset_type)
            .order_by(desc(UploadedDataset.uploaded_at))
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_latest_uploads_map(self) -> Dict[str, Optional[UploadedDataset]]:
        return {
            "sales": self.get_latest_upload("sales"),
            "inventory": self.get_latest_upload("inventory"),
            "products": self.get_latest_upload("products"),
        }

    def save_processing_run_and_report(
        self, run: ProcessingRun, report: Optional[ReportRecord] = None
    ) -> ProcessingRun:
        try:
            self.db.add(run)
            if report is not None:
                self.db.add(report)
            self.db.commit()
            self.db.refresh(run)
            if report is not None:
                self.db.refresh(report)
            return run
        except Exception:
            self.db.rollback()
            raise

    def get_latest_completed_run(self) -> Optional[ProcessingRun]:
        stmt = (
            select(ProcessingRun)
            .where(ProcessingRun.status == "completed")
            .order_by(desc(ProcessingRun.created_at))
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_processing_run(self, run_id: str) -> Optional[ProcessingRun]:
        return self.db.get(ProcessingRun, run_id)

    def list_processing_runs(self, limit: int = 50) -> List[ProcessingRun]:
        stmt = (
            select(ProcessingRun)
            .order_by(desc(ProcessingRun.created_at))
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_reports(self, limit: int = 50) -> List[ReportRecord]:
        stmt = (
            select(ReportRecord)
            .order_by(desc(ReportRecord.created_at))
            .limit(limit)
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_report(self, report_id: str) -> Optional[ReportRecord]:
        return self.db.get(ReportRecord, report_id)

    @staticmethod
    def parse_json_field(raw: Optional[str]) -> Optional[dict]:
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None
