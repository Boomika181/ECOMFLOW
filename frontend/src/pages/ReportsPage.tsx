import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet } from "lucide-react";
import {
  api,
  formatBytes,
  formatCurrency,
  formatNumber,
  formatTimestamp,
} from "../services/api";
import type { ReportMetadata } from "../types/api";

export const ReportsPage: React.FC = () => {
  const [reports, setReports] = useState<ReportMetadata[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getReports()
      .then((res) => {
        setReports(res);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load reports."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="py-16 text-center text-sm text-slate-500">Loading reports...</div>;
  }

  if (error) {
    return (
      <div className="bg-rose-50 border border-rose-200 rounded-xl p-5 text-sm text-rose-800">
        {error}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-900">Generated Excel Workbooks</h3>
        <p className="text-xs text-slate-500 mt-1">
          Each workbook includes 5 formatted sheets: Executive Summary, Sales Analysis, Inventory
          Report, Restock Alerts, and Data Quality.
        </p>
      </div>

      {reports.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-10 text-center text-sm text-slate-500">
          No Excel reports have been generated yet. Process uploaded CSVs to create a report.
        </div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">Workbook</th>
                  <th className="py-3 px-4">Generated</th>
                  <th className="py-3 px-4 text-right">Revenue</th>
                  <th className="py-3 px-4 text-right">Orders</th>
                  <th className="py-3 px-4 text-right">Low / OOS</th>
                  <th className="py-3 px-4 text-right">Size</th>
                  <th className="py-3 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reports.map((rep) => (
                  <tr key={rep.id} className="hover:bg-slate-50">
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-2.5">
                        <FileSpreadsheet className="w-4 h-4 text-emerald-600 shrink-0" />
                        <div>
                          <p className="font-mono font-medium text-slate-900">{rep.filename}</p>
                          <p className="text-[11px] text-slate-500">
                            Run {rep.run_id.slice(0, 8)}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4 text-slate-600">
                      {formatTimestamp(rep.created_at)}
                    </td>
                    <td className="py-3.5 px-4 text-right font-semibold text-slate-900">
                      {formatCurrency(rep.total_revenue)}
                    </td>
                    <td className="py-3.5 px-4 text-right text-slate-700">
                      {formatNumber(rep.total_orders)}
                    </td>
                    <td className="py-3.5 px-4 text-right text-slate-700">
                      {rep.low_stock_count} / {rep.out_of_stock_count}
                    </td>
                    <td className="py-3.5 px-4 text-right text-slate-500">
                      {formatBytes(rep.file_size_bytes)}
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <a
                        href={api.getReportDownloadUrl(rep.id)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-medium hover:bg-indigo-700"
                      >
                        <Download className="w-3.5 h-3.5" />
                        Download
                      </a>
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
