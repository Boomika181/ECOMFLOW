from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ValidationIssue(BaseModel):
    row_number: Optional[int] = None
    field: str
    value: Optional[str] = None
    message: str
    severity: str = "error"  # "error" | "warning"


class DatasetValidationSummary(BaseModel):
    dataset_type: str
    filename: str
    file_size_bytes: int
    upload_id: str
    uploaded_at: datetime
    status: str  # "valid" | "valid_with_warnings" | "invalid"
    total_rows: int
    valid_rows: int
    invalid_rows: int
    duplicate_rows: int
    missing_columns: List[str] = Field(default_factory=list)
    errors: List[ValidationIssue] = Field(default_factory=list)


class ProcessRequest(BaseModel):
    reorder_multiplier: float = Field(default=2.0, ge=1.0, le=10.0)
    reorder_level_overrides: Dict[str, int] = Field(default_factory=dict)


class ProductSalesMetric(BaseModel):
    product_id: str
    product_name: str
    category: str
    units_sold: int
    orders_count: int
    revenue: float
    unit_cost: float
    estimated_profit: float
    profit_margin_pct: float


class CategorySalesMetric(BaseModel):
    category: str
    units_sold: int
    orders_count: int
    revenue: float
    revenue_share_pct: float


class ChannelSalesMetric(BaseModel):
    sales_channel: str
    units_sold: int
    orders_count: int
    revenue: float
    revenue_share_pct: float


class DailySalesPoint(BaseModel):
    date: str
    orders_count: int
    units_sold: int
    revenue: float


class InventoryItemReport(BaseModel):
    product_id: str
    product_name: str
    category: str
    warehouse: str
    opening_stock: int
    units_sold: int
    closing_stock: int
    reorder_level: int
    status: str  # "In Stock" | "Low Stock" | "Out of Stock" | "Oversold / Discrepancy"
    has_discrepancy: bool = False
    oversold_units: int = 0
    discrepancy_note: Optional[str] = None


class RestockAlertItem(BaseModel):
    product_id: str
    product_name: str
    category: str
    warehouse: str
    available_stock: int
    reorder_level: int
    suggested_reorder_qty: int
    status: str
    priority: str  # "Critical" | "High" | "Medium"
    discrepancy_note: Optional[str] = None


class DataQualitySummary(BaseModel):
    total_rows_received: int
    valid_rows: int
    invalid_rows: int
    duplicate_records: int
    sales_total_rows: int
    sales_valid_rows: int
    sales_invalid_rows: int
    sales_duplicate_rows: int
    inventory_total_rows: int
    inventory_valid_rows: int
    inventory_invalid_rows: int
    products_total_rows: int
    products_valid_rows: int
    products_invalid_rows: int
    errors: List[ValidationIssue] = Field(default_factory=list)


class DashboardSummaryResponse(BaseModel):
    has_data: bool
    run_id: Optional[str] = None
    last_processed_at: Optional[datetime] = None
    total_revenue: float = 0.0
    total_orders: int = 0
    units_sold: int = 0
    average_order_value: float = 0.0
    low_stock_items: int = 0
    out_of_stock_items: int = 0
    discrepancy_items: int = 0
    total_products: int = 0
    inventory_status_breakdown: Dict[str, int] = Field(default_factory=dict)
    daily_revenue_trend: List[DailySalesPoint] = Field(default_factory=list)
    sales_by_channel: List[ChannelSalesMetric] = Field(default_factory=list)
    top_selling_products: List[ProductSalesMetric] = Field(default_factory=list)
    latest_report_id: Optional[str] = None
    latest_report_filename: Optional[str] = None


class SalesAnalyticsResponse(BaseModel):
    has_data: bool
    run_id: Optional[str] = None
    total_revenue: float = 0.0
    total_orders: int = 0
    units_sold: int = 0
    average_order_value: float = 0.0
    revenue_by_product: List[ProductSalesMetric] = Field(default_factory=list)
    revenue_by_category: List[CategorySalesMetric] = Field(default_factory=list)
    revenue_by_channel: List[ChannelSalesMetric] = Field(default_factory=list)
    daily_sales_trends: List[DailySalesPoint] = Field(default_factory=list)
    best_selling_products: List[ProductSalesMetric] = Field(default_factory=list)
    lowest_performing_products: List[ProductSalesMetric] = Field(default_factory=list)


class InventoryDashboardResponse(BaseModel):
    has_data: bool
    run_id: Optional[str] = None
    total_skus: int = 0
    in_stock_count: int = 0
    low_stock_count: int = 0
    out_of_stock_count: int = 0
    discrepancy_count: int = 0
    items: List[InventoryItemReport] = Field(default_factory=list)


class LowStockAlertsResponse(BaseModel):
    has_data: bool
    run_id: Optional[str] = None
    total_alerts: int = 0
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    alerts: List[RestockAlertItem] = Field(default_factory=list)


class ReportMetadata(BaseModel):
    id: str
    run_id: str
    filename: str
    file_size_bytes: int
    created_at: datetime
    total_revenue: float
    total_orders: int
    low_stock_count: int
    out_of_stock_count: int


class ProcessingRunSummary(BaseModel):
    id: str
    created_at: datetime
    status: str
    error_message: Optional[str] = None
    sales_filename: Optional[str] = None
    inventory_filename: Optional[str] = None
    products_filename: Optional[str] = None
    total_records: int
    valid_records: int
    invalid_records: int
    duplicate_records: int
    total_revenue: float
    total_orders: int
    units_sold: int
    average_order_value: float
    low_stock_count: int
    out_of_stock_count: int
    report_id: Optional[str] = None
    report_filename: Optional[str] = None


class ProcessingRunDetail(ProcessingRunSummary):
    data_quality: Optional[DataQualitySummary] = None
    inventory_discrepancies: List[InventoryItemReport] = Field(default_factory=list)


class ProcessExecutionResponse(BaseModel):
    run: ProcessingRunSummary
    data_quality: DataQualitySummary
    report: Optional[ReportMetadata] = None
    warnings: List[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    database: str
    timestamp: datetime
    uploaded_datasets: Dict[str, Optional[Dict[str, Any]]]
