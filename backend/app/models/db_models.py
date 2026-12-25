from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UploadedDataset(Base):
    __tablename__ = "uploaded_datasets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    dataset_type: Mapped[str] = mapped_column(String(32), index=True)  # sales, inventory, products
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer)
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0)
    invalid_rows: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0)
    validation_status: Mapped[str] = mapped_column(String(32))  # valid, valid_with_warnings, invalid
    validation_summary_json: Mapped[str] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class ProcessingRun(Base):
    __tablename__ = "processing_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    status: Mapped[str] = mapped_column(String(32), index=True)  # completed, failed
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    sales_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    inventory_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    products_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)

    total_records: Mapped[int] = mapped_column(Integer, default=0)
    valid_records: Mapped[int] = mapped_column(Integer, default=0)
    invalid_records: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_records: Mapped[int] = mapped_column(Integer, default=0)

    total_revenue: Mapped[float] = mapped_column(Float, default=0.0)
    total_orders: Mapped[int] = mapped_column(Integer, default=0)
    units_sold: Mapped[int] = mapped_column(Integer, default=0)
    average_order_value: Mapped[float] = mapped_column(Float, default=0.0)
    low_stock_count: Mapped[int] = mapped_column(Integer, default=0)
    out_of_stock_count: Mapped[int] = mapped_column(Integer, default=0)

    report_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    report_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    analytics_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class ReportRecord(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(36), index=True)
    filename: Mapped[str] = mapped_column(String(255), unique=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    total_revenue: Mapped[float] = mapped_column(Float, default=0.0)
    total_orders: Mapped[int] = mapped_column(Integer, default=0)
    low_stock_count: Mapped[int] = mapped_column(Integer, default=0)
    out_of_stock_count: Mapped[int] = mapped_column(Integer, default=0)
