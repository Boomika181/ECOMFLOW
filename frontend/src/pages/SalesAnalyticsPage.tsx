import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, formatCurrency, formatNumber } from "../services/api";
import type { SalesAnalyticsResponse } from "../types/api";

export const SalesAnalyticsPage: React.FC = () => {
  const [data, setData] = useState<SalesAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const fetchSales = async (s?: string, e?: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getSalesAnalytics({
        start_date: s || undefined,
        end_date: e || undefined,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load sales analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchSales();
  }, []);

  if (loading && !data) {
    return <div className="py-16 text-center text-sm text-slate-500">Loading sales analytics...</div>;
  }

  if (error) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-xl p-5 text-sm text-rose-800">
        {error}
      </div>
    );
  }

  if (!data || !data.has_data) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-sm text-slate-500">
        No sales analytics available yet. Upload and process datasets first.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Date Filter Bar */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Start Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs text-slate-900"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">End Date</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs text-slate-900"
            />
          </div>
          <button
            onClick={() => void fetchSales(startDate, endDate)}
            className="px-3.5 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-medium hover:bg-indigo-700"
          >
            Apply Filter
          </button>
          {(startDate || endDate) && (
            <button
              onClick={() => {
                setStartDate("");
                setEndDate("");
                void fetchSales("", "");
              }}
              className="px-3 py-1.5 rounded-lg border border-slate-200 text-slate-600 text-xs font-medium hover:bg-slate-50"
            >
              Reset
            </button>
          )}
        </div>
        <div className="flex items-center gap-6 text-xs">
          <div>
            <span className="text-slate-500">Total Revenue:</span>{" "}
            <strong className="text-slate-900">{formatCurrency(data.total_revenue)}</strong>
          </div>
          <div>
            <span className="text-slate-500">AOV:</span>{" "}
            <strong className="text-slate-900">{formatCurrency(data.average_order_value)}</strong>
          </div>
        </div>
      </div>

      {/* Daily Trend */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-900">Daily Revenue & Units Trend</h3>
        <p className="text-xs text-slate-500 mb-4">
          Showing {data.daily_sales_trends.length} active sales day(s)
        </p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data.daily_sales_trends}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748B" }} />
              <YAxis tick={{ fontSize: 11, fill: "#64748B" }} tickFormatter={(v) => `$${v}`} width={65} />
              <Tooltip
                formatter={(value: number, name: string) => [
                  name === "revenue" ? formatCurrency(value) : formatNumber(value),
                  name === "revenue" ? "Revenue" : "Units Sold",
                ]}
              />
              <Line type="monotone" dataKey="revenue" stroke="#4F46E5" strokeWidth={2} dot={{ r: 2.5 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Category & Channel Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900 mb-4">Category Performance</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.revenue_by_category}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="category" tick={{ fontSize: 11, fill: "#64748B" }} />
                <YAxis tick={{ fontSize: 11, fill: "#64748B" }} tickFormatter={(v) => `$${v}`} width={65} />
                <Tooltip formatter={(v: number) => [formatCurrency(v), "Revenue"]} />
                <Bar dataKey="revenue" fill="#2563EB" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900 mb-4">Channel Performance</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase border-y border-slate-200">
                <tr>
                  <th className="py-2.5 px-3">Channel</th>
                  <th className="py-2.5 px-3 text-right">Orders</th>
                  <th className="py-2.5 px-3 text-right">Units</th>
                  <th className="py-2.5 px-3 text-right">Revenue</th>
                  <th className="py-2.5 px-3 text-right">Share</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.revenue_by_channel.map((ch) => (
                  <tr key={ch.sales_channel} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-medium text-slate-900">{ch.sales_channel}</td>
                    <td className="py-2.5 px-3 text-right text-slate-700">{formatNumber(ch.orders_count)}</td>
                    <td className="py-2.5 px-3 text-right text-slate-700">{formatNumber(ch.units_sold)}</td>
                    <td className="py-2.5 px-3 text-right font-medium text-slate-900">
                      {formatCurrency(ch.revenue)}
                    </td>
                    <td className="py-2.5 px-3 text-right text-slate-600">
                      {ch.revenue_share_pct.toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Product Performance Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">Product-Wise Sales Performance</h3>
            <p className="text-xs text-slate-500">Ranked by validated revenue</p>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Product ID</th>
                <th className="py-3 px-4">Product Name</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4 text-right">Orders</th>
                <th className="py-3 px-4 text-right">Units Sold</th>
                <th className="py-3 px-4 text-right">Revenue</th>
                <th className="py-3 px-4 text-right">Est. Profit</th>
                <th className="py-3 px-4 text-right">Margin</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.revenue_by_product.map((p) => (
                <tr key={p.product_id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-mono font-medium text-slate-900">{p.product_id}</td>
                  <td className="py-3 px-4 text-slate-800 font-medium">{p.product_name}</td>
                  <td className="py-3 px-4 text-slate-600">{p.category}</td>
                  <td className="py-3 px-4 text-right text-slate-700">{formatNumber(p.orders_count)}</td>
                  <td className="py-3 px-4 text-right text-slate-700">{formatNumber(p.units_sold)}</td>
                  <td className="py-3 px-4 text-right font-semibold text-slate-900">
                    {formatCurrency(p.revenue)}
                  </td>
                  <td className="py-3 px-4 text-right text-emerald-700">
                    {formatCurrency(p.estimated_profit)}
                  </td>
                  <td className="py-3 px-4 text-right text-slate-600">
                    {p.profit_margin_pct.toFixed(1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
