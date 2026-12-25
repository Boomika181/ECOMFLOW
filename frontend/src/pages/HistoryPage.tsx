import React, { useEffect, useState } from "react";
import { Download, Eye } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { api, formatCurrency, formatNumber, formatTimestamp } from "../services/api";
import type { ProcessingRunDetail, ProcessingRunSummary } from "../types/api";

export const HistoryPage: React.FC = () => {
  const [runs, setRuns] = useState<ProcessingRunSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDetail, setSelectedDetail] = useState<ProcessingRunDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  useEffect(() => {
    api
      .getHistory()
      .then((res) => {
        setRuns(res);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load history."))
      .finally(() => setLoading(false));
  }, []);

  const inspectRun = async (runId: string) => {
    setDetailLoading(true);
    try {
      const detail = await api.getHistoryDetail(runId);
      setSelectedDetail(detail);
    } catch {
      setSelectedDetail(null);
    } finally {
      setDetailLoading(false);
    }
  };

  if (loading) {
    return <div className="py-16 text-center text-sm text-slate-500">Loading processing history...</div>;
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
      <div className="bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">Processing Runs Audit Log</h3>
          <p className="text-xs text-slate-500">
            Select any run to inspect validation errors, rejected rows, and inventory discrepancies.
          </p>
        </div>

        {runs.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No processing runs recorded yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4">Run ID / Time</th>
                  <th className="py-3 px-4">Input Files</th>
                  <th className="py-3 px-4 text-right">Valid / Total</th>
                  <th className="py-3 px-4 text-right">Invalid</th>
                  <th className="py-3 px-4 text-right">Revenue</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {runs.map((run) => (
                  <tr key={run.id} className="hover:bg-slate-50">
                    <td className="py-3 px-4">
                      <p className="font-mono font-medium text-slate-900">{run.id.slice(0, 8)}</p>
                      <p className="text-[11px] text-slate-500">
                        {formatTimestamp(run.created_at)}
                      </p>
                    </td>
                    <td className="py-3 px-4 text-[11px] text-slate-600 font-mono">
                      <div>P: {run.products_filename || "—"}</div>
                      <div>I: {run.inventory_filename || "—"}</div>
                      <div>S: {run.sales_filename || "—"}</div>
                    </td>
                    <td className="py-3 px-4 text-right text-slate-800 font-medium">
                      {formatNumber(run.valid_records)} / {formatNumber(run.total_records)}
                    </td>
                    <td className="py-3 px-4 text-right text-rose-700 font-medium">
                      {formatNumber(run.invalid_records)}
                    </td>
                    <td className="py-3 px-4 text-right font-semibold text-slate-900">
                      {formatCurrency(run.total_revenue)}
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={run.status} />
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="inline-flex items-center gap-2">
                        <button
                          onClick={() => void inspectRun(run.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          Logs
                        </button>
                        {run.report_id && (
                          <a
                            href={api.getReportDownloadUrl(run.report_id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 hover:bg-indigo-100"
                          >
                            <Download className="w-3.5 h-3.5" />
                            XLSX
                          </a>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Selected Run Logs & Validation Detail */}
      {detailLoading && (
        <div className="bg-white border border-slate-200 rounded-xl p-6 text-xs text-slate-500">
          Loading run logs...
        </div>
      )}

      {selectedDetail && !detailLoading && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h4 className="text-sm font-semibold text-slate-900">
                Run Detail — <span className="font-mono">{selectedDetail.id}</span>
              </h4>
              <p className="text-xs text-slate-500">
                Executed {formatTimestamp(selectedDetail.created_at)}
              </p>
            </div>
            <StatusBadge status={selectedDetail.status} />
          </div>

          {selectedDetail.error_message && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800">
              <strong>Failure Reason:</strong> {selectedDetail.error_message}
            </div>
          )}

          {selectedDetail.inventory_discrepancies.length > 0 && (
            <div className="space-y-2">
              <h5 className="text-xs font-semibold uppercase text-slate-600">
                Inventory Discrepancies ({selectedDetail.inventory_discrepancies.length})
              </h5>
              {selectedDetail.inventory_discrepancies.map((item) => (
                <div
                  key={item.product_id}
                  className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-900"
                >
                  <strong>
                    {item.product_id} ({item.product_name}):
                  </strong>{" "}
                  {item.discrepancy_note}
                </div>
              ))}
            </div>
          )}

          {selectedDetail.data_quality && (
            <div className="space-y-2">
              <h5 className="text-xs font-semibold uppercase text-slate-600">
                Validation Errors & Warnings ({selectedDetail.data_quality.errors.length})
              </h5>
              {selectedDetail.data_quality.errors.length === 0 ? (
                <p className="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg p-3">
                  Zero validation errors detected in this run.
                </p>
              ) : (
                <div className="max-h-64 overflow-y-auto border border-slate-200 rounded-lg">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="py-2 px-3">Row</th>
                        <th className="py-2 px-3">Field</th>
                        <th className="py-2 px-3">Value</th>
                        <th className="py-2 px-3">Message</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {selectedDetail.data_quality.errors.map((err, i) => (
                        <tr key={i}>
                          <td className="py-2 px-3 font-mono">{err.row_number ?? "—"}</td>
                          <td className="py-2 px-3 font-mono text-slate-700">{err.field}</td>
                          <td className="py-2 px-3 font-mono text-rose-700">{err.value || "—"}</td>
                          <td className="py-2 px-3 text-slate-700">{err.message}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
