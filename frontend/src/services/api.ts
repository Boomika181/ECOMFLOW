import type {
  DashboardSummaryResponse,
  DatasetValidationSummary,
  HealthResponse,
  InventoryDashboardResponse,
  LowStockAlertsResponse,
  ProcessExecutionResponse,
  ProcessingRunDetail,
  ProcessingRunSummary,
  ReportMetadata,
  SalesAnalyticsResponse,
} from "../types/api";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body && typeof body.detail === "string") {
        message = body.detail;
      }
    } catch {
      // Ignore non-JSON error body
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => request<HealthResponse>("/api/health"),

  getLatestUploads: () =>
    request<Record<string, DatasetValidationSummary | null>>("/api/uploads/latest"),

  uploadDataset: async (
    datasetType: "sales" | "inventory" | "products",
    file: File
  ): Promise<DatasetValidationSummary> => {
    const formData = new FormData();
    formData.append("file", file);
    return request<DatasetValidationSummary>(`/api/upload/${datasetType}`, {
      method: "POST",
      body: formData,
    });
  },

  processDatasets: (reorderMultiplier = 2.0) =>
    request<ProcessExecutionResponse>("/api/process", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reorder_multiplier: reorderMultiplier }),
    }),

  getDashboardSummary: () => request<DashboardSummaryResponse>("/api/dashboard/summary"),

  getSalesAnalytics: (params?: { start_date?: string; end_date?: string }) => {
    const query = new URLSearchParams();
    if (params?.start_date) query.set("start_date", params.start_date);
    if (params?.end_date) query.set("end_date", params.end_date);
    const qs = query.toString();
    return request<SalesAnalyticsResponse>(`/api/dashboard/sales${qs ? `?${qs}` : ""}`);
  },

  getInventory: (params?: { status?: string; search?: string }) => {
    const query = new URLSearchParams();
    if (params?.status && params.status !== "All") query.set("status", params.status);
    if (params?.search) query.set("search", params.search);
    const qs = query.toString();
    return request<InventoryDashboardResponse>(`/api/dashboard/inventory${qs ? `?${qs}` : ""}`);
  },

  getLowStockAlerts: () => request<LowStockAlertsResponse>("/api/alerts/low-stock"),

  getReports: () => request<ReportMetadata[]>("/api/reports"),

  getReportDownloadUrl: (reportId: string) =>
    `${API_BASE}/api/reports/${encodeURIComponent(reportId)}/download`,

  getHistory: () => request<ProcessingRunSummary[]>("/api/history"),

  getHistoryDetail: (runId: string) =>
    request<ProcessingRunDetail>(`/api/history/${encodeURIComponent(runId)}`),
};

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat("en-US").format(value);
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatTimestamp(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
