import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { api, formatNumber } from "../services/api";
import type { LowStockAlertsResponse } from "../types/api";

export const RestockAlertsPage: React.FC = () => {
  const [data, setData] = useState<LowStockAlertsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getLowStockAlerts()
      .then((res) => {
        setData(res);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load alerts."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="py-16 text-center text-sm text-slate-500">Loading restock alerts...</div>;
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
        No restock alert data yet. Upload and process datasets first.
      </div>
    );
  }

  const totalSuggestedUnits = data.alerts.reduce((acc, a) => acc + a.suggested_reorder_qty, 0);

  return (
    <div className="space-y-6">
      {/* Alert Priority Summary */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <p className="text-xs font-medium uppercase text-slate-500">Total Alerts</p>
          <p className="text-2xl font-semibold text-slate-900 mt-1">{data.total_alerts}</p>
        </div>
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4">
          <p className="text-xs font-medium uppercase text-rose-700">Critical (OOS / Oversold)</p>
          <p className="text-2xl font-semibold text-rose-800 mt-1">{data.critical_count}</p>
        </div>
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4">
          <p className="text-xs font-medium uppercase text-amber-800">High Priority</p>
          <p className="text-2xl font-semibold text-amber-900 mt-1">{data.high_count}</p>
        </div>
        <div className="bg-indigo-50 border border-indigo-200 rounded-xl p-4">
          <p className="text-xs font-medium uppercase text-indigo-700">Suggested Purchase Units</p>
          <p className="text-2xl font-semibold text-indigo-900 mt-1">
            {formatNumber(totalSuggestedUnits)}
          </p>
        </div>
      </div>

      {data.alerts.length === 0 ? (
        <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-8 text-center">
          <CheckCircle2 className="w-8 h-8 text-emerald-600 mx-auto" />
          <h3 className="mt-3 text-sm font-semibold text-emerald-900">All Stock Levels Healthy</h3>
          <p className="mt-1 text-xs text-emerald-700">
            Every SKU is currently above its configured reorder threshold.
          </p>
        </div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Actionable Restocking Recommendations
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">Priority</th>
                  <th className="py-3 px-4">Product</th>
                  <th className="py-3 px-4">Warehouse</th>
                  <th className="py-3 px-4 text-right">Available Stock</th>
                  <th className="py-3 px-4 text-right">Reorder Level</th>
                  <th className="py-3 px-4 text-right">Suggested Reorder Qty</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Action Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.alerts.map((alert) => (
                  <tr key={alert.product_id} className="hover:bg-slate-50">
                    <td className="py-3 px-4">
                      <StatusBadge status={alert.priority} />
                    </td>
                    <td className="py-3 px-4">
                      <p className="font-semibold text-slate-900">{alert.product_name}</p>
                      <p className="text-[11px] font-mono text-slate-500">
                        {alert.product_id} · {alert.category}
                      </p>
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-700">{alert.warehouse}</td>
                    <td className="py-3 px-4 text-right font-semibold text-slate-900">
                      {formatNumber(alert.available_stock)}
                    </td>
                    <td className="py-3 px-4 text-right text-slate-600">
                      {formatNumber(alert.reorder_level)}
                    </td>
                    <td className="py-3 px-4 text-right font-bold text-indigo-700">
                      +{formatNumber(alert.suggested_reorder_qty)}
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={alert.status} />
                    </td>
                    <td className="py-3 px-4 text-[11px] text-slate-600 max-w-xs">
                      {alert.discrepancy_note || "Place replenishment PO to restore safety buffer."}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
