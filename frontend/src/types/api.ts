export interface ValidationIssue {
  row_number: number | null;
  field: string;
  value: string | null;
  message: string;
  severity: "error" | "warning" | string;
}

export interface DatasetValidationSummary {
  dataset_type: "sales" | "inventory" | "products" | string;
  filename: string;
  file_size_bytes: number;
  upload_id: string;
  uploaded_at: string;
  status: "valid" | "valid_with_warnings" | "invalid" | string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  duplicate_rows: number;
  missing_columns: string[];
  errors: ValidationIssue[];
}

export interface ProductSalesMetric {
  product_id: string;
  product_name: string;
  category: string;
  units_sold: number;
  orders_count: number;
  revenue: number;
  unit_cost: number;
  estimated_profit: number;
  profit_margin_pct: number;
}

export interface CategorySalesMetric {
  category: string;
  units_sold: number;
  orders_count: number;
  revenue: number;
  revenue_share_pct: number;
}

export interface ChannelSalesMetric {
  sales_channel: string;
  units_sold: number;
  orders_count: number;
  revenue: number;
  revenue_share_pct: number;
}

export interface DailySalesPoint {
  date: string;
  orders_count: number;
  units_sold: number;
  revenue: number;
}

export interface InventoryItemReport {
  product_id: string;
  product_name: string;
  category: string;
  warehouse: string;
  opening_stock: number;
  units_sold: number;
  closing_stock: number;
  reorder_level: number;
  status: "In Stock" | "Low Stock" | "Out of Stock" | "Oversold / Discrepancy" | string;
  has_discrepancy: boolean;
  oversold_units: number;
  discrepancy_note: string | null;
}

export interface RestockAlertItem {
  product_id: string;
  product_name: string;
  category: string;
  warehouse: string;
  available_stock: number;
  reorder_level: number;
  suggested_reorder_qty: number;
  status: string;
  priority: "Critical" | "High" | "Medium" | string;
  discrepancy_note: string | null;
}

export interface DataQualitySummary {
  total_rows_received: number;
  valid_rows: number;
  invalid_rows: number;
  duplicate_records: number;
  sales_total_rows: number;
  sales_valid_rows: number;
  sales_invalid_rows: number;
  sales_duplicate_rows: number;
  inventory_total_rows: number;
  inventory_valid_rows: number;
  inventory_invalid_rows: number;
  products_total_rows: number;
  products_valid_rows: number;
  products_invalid_rows: number;
  errors: ValidationIssue[];
}

export interface DashboardSummaryResponse {
  has_data: boolean;
  run_id: string | null;
  last_processed_at: string | null;
  total_revenue: number;
  total_orders: number;
  units_sold: number;
  average_order_value: number;
  low_stock_items: number;
  out_of_stock_items: number;
  discrepancy_items: number;
  total_products: number;
  inventory_status_breakdown: Record<string, number>;
  daily_revenue_trend: DailySalesPoint[];
  sales_by_channel: ChannelSalesMetric[];
  top_selling_products: ProductSalesMetric[];
  latest_report_id: string | null;
  latest_report_filename: string | null;
}

export interface SalesAnalyticsResponse {
  has_data: boolean;
  run_id: string | null;
  total_revenue: number;
  total_orders: number;
  units_sold: number;
  average_order_value: number;
  revenue_by_product: ProductSalesMetric[];
  revenue_by_category: CategorySalesMetric[];
  revenue_by_channel: ChannelSalesMetric[];
  daily_sales_trends: DailySalesPoint[];
  best_selling_products: ProductSalesMetric[];
  lowest_performing_products: ProductSalesMetric[];
}

export interface InventoryDashboardResponse {
  has_data: boolean;
  run_id: string | null;
  total_skus: number;
  in_stock_count: number;
  low_stock_count: number;
  out_of_stock_count: number;
  discrepancy_count: number;
  items: InventoryItemReport[];
}

export interface LowStockAlertsResponse {
  has_data: boolean;
  run_id: string | null;
  total_alerts: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  alerts: RestockAlertItem[];
}

export interface ReportMetadata {
  id: string;
  run_id: string;
  filename: string;
  file_size_bytes: number;
  created_at: string;
  total_revenue: number;
  total_orders: number;
  low_stock_count: number;
  out_of_stock_count: number;
}

export interface ProcessingRunSummary {
  id: string;
  created_at: string;
  status: "completed" | "failed" | string;
  error_message: string | null;
  sales_filename: string | null;
  inventory_filename: string | null;
  products_filename: string | null;
  total_records: number;
  valid_records: number;
  invalid_records: number;
  duplicate_records: number;
  total_revenue: number;
  total_orders: number;
  units_sold: number;
  average_order_value: number;
  low_stock_count: number;
  out_of_stock_count: number;
  report_id: string | null;
  report_filename: string | null;
}

export interface ProcessingRunDetail extends ProcessingRunSummary {
  data_quality: DataQualitySummary | null;
  inventory_discrepancies: InventoryItemReport[];
}

export interface ProcessExecutionResponse {
  run: ProcessingRunSummary;
  data_quality: DataQualitySummary;
  report: ReportMetadata | null;
  warnings: string[];
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  database: string;
  timestamp: string;
  uploaded_datasets: Record<string, Record<string, unknown> | null>;
}

export type NavSection =
  | "overview"
  | "upload"
  | "sales"
  | "inventory"
  | "alerts"
  | "reports"
  | "history"
  | "settings";
