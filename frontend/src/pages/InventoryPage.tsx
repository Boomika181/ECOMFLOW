import React, { useEffect, useState } from "react";
import { AlertTriangle, Search } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { api, formatNumber } from "../services/api";
import type { InventoryDashboardResponse } from "../types/api";

const STATUS_TABS = ["All", "In Stock", "Low Stock", "Out of Stock", "Oversold / Discrepancy"];

export const InventoryPage: React.FC = () => {
  const [data, setData] = useState<InventoryDashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState("All");
  const [search, setSearch] = useState("");

  useEffect(() => {
    setLoading(true);
    api
      .getInventory({ status: statusFilter, search: search.trim() || undefined })
      .then((res) => {
        setData(res);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load inventory."))
      .finally(() => setLoading(false));
  }, [statusFilter, search]);

  if (error) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-xl p-5 text-sm text-rose-800">
        {error}
      </div>
    );
  }

  if (!loading && (!data || !data.has_data)) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-sm text-slate-500">
        No inventory reconciliation data available yet. Upload and process datasets first.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {data && data.discrepancy_count > 0 && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
          <div className="text-xs text-rose-900">
            <p className="font-semibold">
              {data.discrepancy_count} Inventory Discrepancy Detected (Oversold SKU)
            </p>
            <p className="mt-1">
              Valid orders exceeded opening stock for {data.discrepancy_count} SKU(s). Closing
              stock is clamped to 0 (never silently negative) and flagged below for immediate audit.
            </p>
          </div>
        </div>
      )}

      {/* Filter Controls */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-1.5">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab}
              onClick={() => setStatusFilter(tab)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                statusFilter === tab
                  ? "bg-indigo-600 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-64">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search SKU, product, warehouse..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 rounded-lg border border-slate-300 text-xs text-slate-900 focus:outline-none focus:border-indigo-500"
          />
        </div>
      </div>

      {/* Inventory Table */}
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Product</th>
                <th className="py-3 px-4">Warehouse</th>
                <th className="py-3 px-4 text-right">Opening Stock</th>
                <th className="py-3 px-4 text-right">Units Sold</th>
                <th className="py-3 px-4 text-right">Closing Stock</th>
                <th className="py-3 px-4 text-right">Reorder Level</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && (
                <tr>
                  <td colSpan={8} className="py-10 text-center text-slate-500">
                    Loading inventory...
                  </td>
                </tr>
              )}
              {!loading && data && data.items.length === 0 && (
                <tr>
                  <td colSpan={8} className="py-10 text-center text-slate-500">
                    No inventory items match the selected filters.
                  </td>
                </tr>
              )}
              {!loading &&
                data?.items.map((item) => (
                  <tr
                    key={item.product_id}
                    className={`hover:bg-slate-50 ${item.has_discrepancy ? "bg-rose-50/40" : ""}`}
                  >
                    <td className="py-3 px-4">
                      <p className="font-semibold text-slate-900">{item.product_name}</p>
                      <p className="text-[11px] text-slate-500 font-mono">
                        {item.product_id} · {item.category}
                      </p>
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-700">{item.warehouse}</td>
                    <td className="py-3 px-4 text-right text-slate-700">
                      {formatNumber(item.opening_stock)}
                    </td>
                    <td className="py-3 px-4 text-right text-slate-700">
                      {formatNumber(item.units_sold)}
                    </td>
                    <td className="py-3 px-4 text-right font-semibold text-slate-900">
                      {formatNumber(item.closing_stock)}
                    </td>
                    <td className="py-3 px-4 text-right text-slate-600">
                      {formatNumber(item.reorder_level)}
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={item.status} />
                    </td>
                    <td className="py-3 px-4 text-[11px] text-rose-700 max-w-xs">
                      {item.discrepancy_note || "—"}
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
