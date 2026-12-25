import React from "react";
import {
  AlertTriangle,
  DollarSign,
  Download,
  Package,
  PackageX,
  ShoppingCart,
  TrendingUp,
  UploadCloud,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { KpiCard } from "../components/KpiCard";
import { api, formatCurrency, formatNumber, formatTimestamp } from "../services/api";
import type { DashboardSummaryResponse, NavSection } from "../types/api";

interface OverviewPageProps {
  summary: DashboardSummaryResponse | null;
  loading: boolean;
  error: string | null;
  onNavigate: (section: NavSection) => void;
}

const CHANNEL_COLORS = ["#4F46E5", "#2563EB", "#0EA5E9", "#64748B"];
const INV_COLORS: Record<string, string> = {
  "In Stock": "#10B981",
  "Low Stock": "#F59E0B",
  "Out of Stock": "#EF4444",
  "Oversold / Discrepancy": "#991B1B",
};

export const OverviewPage: React.FC<OverviewPageProps> = ({
  summary,
  loading,
  error,
  onNavigate,
}) => {
  if (loading) {
    return (
      <div className="py-16 text-center text-sm text-slate-500">
        Loading operational summary...
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-xl p-6 text-rose-800">
        <h3 className="font-semibold text-sm">Failed to load dashboard summary</h3>
        <p className="text-xs mt-1">{error}</p>
      </div>
    );
  }

  if (!summary || !summary.has_data) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-10 text-center max-w-2xl mx-auto mt-8 shadow-sm">
        <div className="w-12 h-12 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto">
          <UploadCloud className="w-6 h-6" />
        </div>
        <h3 className="mt-4 text-lg font-semibold text-slate-900">No Processed Data Yet</h3>
        <p className="mt-2 text-sm text-slate-600">
          Upload <code className="px-1.5 py-0.5 bg-slate-100 rounded text-xs">products.csv</code>,{" "}
          <code className="px-1.5 py-0.5 bg-slate-100 rounded text-xs">inventory.csv</code>, and{" "}
          <code className="px-1.5 py-0.5 bg-slate-100 rounded text-xs">sales.csv</code> to run
          automated validation, sales analytics, inventory reconciliation, and Excel reporting.
        </p>
        <button
          onClick={() => onNavigate("upload")}
          className="mt-6 inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 transition-colors"
        >
          <UploadCloud className="w-4 h-4" />
          Go to Data Upload
        </button>
      </div>
    );
  }

  const inventoryPieData = Object.entries(summary.inventory_status_breakdown)
    .filter(([, count]) => count > 0)
    .map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-6">
      {/* Run Context Bar */}
      <div className="bg-white border border-slate-200 rounded-xl px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 shadow-sm">
        <div className="text-xs text-slate-600">
          <span className="font-semibold text-slate-900">Latest Run:</span>{" "}
          <span className="font-mono text-slate-700">{summary.run_id?.slice(0, 8)}</span>
          <span className="mx-2 text-slate-300">|</span>
          <span>Processed {formatTimestamp(summary.last_processed_at)}</span>
        </div>
        {summary.latest_report_id && (
          <a
            href={api.getReportDownloadUrl(summary.latest_report_id)}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-600 hover:text-indigo-800"
          >
            <Download className="w-3.5 h-3.5" />
            Download {summary.latest_report_filename}
          </a>
        )}
      </div>

      {/* 6 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <KpiCard
          label="Total Revenue"
          value={formatCurrency(summary.total_revenue)}
          subtext="Validated orders only"
          icon={DollarSign}
          tone="accent"
        />
        <KpiCard
          label="Orders Processed"
          value={formatNumber(summary.total_orders)}
          subtext="Unique valid order IDs"
          icon={ShoppingCart}
          tone="default"
        />
        <KpiCard
          label="Units Sold"
          value={formatNumber(summary.units_sold)}
          subtext="Reconciled against inventory"
          icon={Package}
          tone="success"
        />
        <KpiCard
          label="Average Order Value"
          value={formatCurrency(summary.average_order_value)}
          subtext="Revenue per valid order"
          icon={TrendingUp}
          tone="accent"
        />
        <KpiCard
          label="Low-Stock Items"
          value={formatNumber(summary.low_stock_items)}
          subtext="At or below reorder threshold"
          icon={AlertTriangle}
          tone={summary.low_stock_items > 0 ? "warning" : "default"}
        />
        <KpiCard
          label="Out-of-Stock Items"
          value={formatNumber(summary.out_of_stock_items)}
          subtext={
            summary.discrepancy_items > 0
              ? `Includes ${summary.discrepancy_items} oversold discrepancy`
              : "Zero closing stock"
          }
          icon={PackageX}
          tone={summary.out_of_stock_items > 0 ? "danger" : "default"}
        />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Daily Revenue Trend */}
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <div className="mb-4">
            <h3 className="text-sm font-semibold text-slate-900">Daily Revenue Trend</h3>
            <p className="text-xs text-slate-500">Chronological validated order revenue</p>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary.daily_revenue_trend}>
                <defs>
                  <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#4F46E5" stopOpacity={0.18} />
                    <stop offset="95%" stopColor="#4F46E5" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748B" }} tickMargin={8} />
                <YAxis
                  tick={{ fontSize: 11, fill: "#64748B" }}
                  tickFormatter={(v) => `$${v}`}
                  width={65}
                />
                <Tooltip
                  formatter={(value: number) => [formatCurrency(value), "Revenue"]}
                  contentStyle={{
                    borderRadius: "8px",
                    borderColor: "#E2E8F0",
                    fontSize: "12px",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  stroke="#4F46E5"
                  strokeWidth={2}
                  fill="url(#revGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Inventory Status */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm flex flex-col">
          <div className="mb-4">
            <h3 className="text-sm font-semibold text-slate-900">Inventory Status</h3>
            <p className="text-xs text-slate-500">{summary.total_products} total SKUs monitored</p>
          </div>
          <div className="h-56 flex-1">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={inventoryPieData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={80}
                  paddingAngle={2}
                >
                  {inventoryPieData.map((entry) => (
                    <Cell
                      key={entry.name}
                      fill={INV_COLORS[entry.name] || "#64748B"}
                    />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
            {inventoryPieData.map((item) => (
              <div key={item.name} className="flex items-center justify-between px-2 py-1 bg-slate-50 rounded">
                <span className="flex items-center gap-1.5 text-slate-600 truncate">
                  <span
                    className="w-2.5 h-2.5 rounded-full shrink-0"
                    style={{ backgroundColor: INV_COLORS[item.name] || "#64748B" }}
                  />
                  <span className="truncate">{item.name}</span>
                </span>
                <span className="font-semibold text-slate-900 ml-1">{item.value}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Sales by Channel */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <div className="mb-4">
            <h3 className="text-sm font-semibold text-slate-900">Sales by Channel</h3>
            <p className="text-xs text-slate-500">Revenue contribution across sales channels</p>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.sales_by_channel}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="sales_channel" tick={{ fontSize: 11, fill: "#64748B" }} />
                <YAxis
                  tick={{ fontSize: 11, fill: "#64748B" }}
                  tickFormatter={(v) => `$${v}`}
                  width={65}
                />
                <Tooltip
                  formatter={(value: number) => [formatCurrency(value), "Revenue"]}
                  contentStyle={{ borderRadius: "8px", borderColor: "#E2E8F0", fontSize: "12px" }}
                />
                <Bar dataKey="revenue" radius={[6, 6, 0, 0]}>
                  {summary.sales_by_channel.map((entry, idx) => (
                    <Cell
                      key={entry.sales_channel}
                      fill={CHANNEL_COLORS[idx % CHANNEL_COLORS.length]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Top-Selling Products */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <div className="mb-4">
            <h3 className="text-sm font-semibold text-slate-900">Top-Selling Products</h3>
            <p className="text-xs text-slate-500">Highest revenue SKUs in the latest run</p>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={summary.top_selling_products}
                layout="vertical"
                margin={{ left: 10, right: 16 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis
                  type="number"
                  tick={{ fontSize: 11, fill: "#64748B" }}
                  tickFormatter={(v) => `$${v}`}
                />
                <YAxis
                  type="category"
                  dataKey="product_id"
                  tick={{ fontSize: 11, fill: "#334155" }}
                  width={64}
                />
                <Tooltip
                  formatter={(value: number) => [formatCurrency(value), "Revenue"]}
                  labelFormatter={(label) => {
                    const p = summary.top_selling_products.find((x) => x.product_id === label);
                    return p ? `${p.product_id} — ${p.product_name}` : String(label);
                  }}
                  contentStyle={{ borderRadius: "8px", borderColor: "#E2E8F0", fontSize: "12px" }}
                />
                <Bar dataKey="revenue" fill="#2563EB" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
