import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Play,
  UploadCloud,
} from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { api, formatBytes, formatCurrency, formatNumber } from "../services/api";
import type {
  DatasetValidationSummary,
  NavSection,
  ProcessExecutionResponse,
} from "../types/api";

interface DataUploadPageProps {
  reorderMultiplier: number;
  onDataProcessed: () => Promise<void>;
  onNavigate: (section: NavSection) => void;
}

type DatasetKey = "products" | "inventory" | "sales";

const DATASET_META: {
  key: DatasetKey;
  title: string;
  filenameHint: string;
  columns: string[];
}[] = [
  {
    key: "products",
    title: "Products Catalog",
    filenameHint: "products.csv",
    columns: ["product_id", "product_name", "category", "unit_cost", "selling_price"],
  },
  {
    key: "inventory",
    title: "Inventory Snapshot",
    filenameHint: "inventory.csv",
    columns: ["product_id", "available_stock", "reorder_level", "warehouse"],
  },
  {
    key: "sales",
    title: "Sales Orders",
    filenameHint: "sales.csv",
    columns: ["order_id", "order_date", "product_id", "quantity", "unit_price", "sales_channel"],
  },
];

export const DataUploadPage: React.FC<DataUploadPageProps> = ({
  reorderMultiplier,
  onDataProcessed,
  onNavigate,
}) => {
  const [uploads, setUploads] = useState<Record<DatasetKey, DatasetValidationSummary | null>>({
    products: null,
    inventory: null,
    sales: null,
  });
  const [uploadingKey, setUploadingKey] = useState<DatasetKey | null>(null);
  const [uploadErrors, setUploadErrors] = useState<Record<DatasetKey, string | null>>({
    products: null,
    inventory: null,
    sales: null,
  });
  const [dragKey, setDragKey] = useState<DatasetKey | null>(null);

  const [processing, setProcessing] = useState(false);
  const [processError, setProcessError] = useState<string | null>(null);
  const [processResult, setProcessResult] = useState<ProcessExecutionResponse | null>(null);

  useEffect(() => {
    api
      .getLatestUploads()
      .then((data) => {
        setUploads({
          products: data.products || null,
          inventory: data.inventory || null,
          sales: data.sales || null,
        });
      })
      .catch(() => {
        // Ignore initial load error; health banner handles offline API
      });
  }, []);

  const handleFile = async (key: DatasetKey, file: File) => {
    setUploadingKey(key);
    setUploadErrors((prev) => ({ ...prev, [key]: null }));
    setProcessError(null);
    try {
      const summary = await api.uploadDataset(key, file);
      setUploads((prev) => ({ ...prev, [key]: summary }));
    } catch (err) {
      setUploadErrors((prev) => ({
        ...prev,
        [key]: err instanceof Error ? err.message : "Upload failed.",
      }));
    } finally {
      setUploadingKey(null);
    }
  };

  const handleProcess = async () => {
    setProcessing(true);
    setProcessError(null);
    setProcessResult(null);
    try {
      const res = await api.processDatasets(reorderMultiplier);
      setProcessResult(res);
      await onDataProcessed();
    } catch (err) {
      setProcessError(err instanceof Error ? err.message : "Processing failed.");
    } finally {
      setProcessing(false);
    }
  };

  const allUploaded = Boolean(uploads.products && uploads.inventory && uploads.sales);

  return (
    <div className="space-y-6">
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            CSV Dataset Ingestion & Validation
          </h3>
          <p className="text-xs text-slate-500 mt-1">
            Upload all three CSV files in any order (uploading Products first enables immediate
            Product ID cross-checks on Inventory and Sales). Invalid rows are flagged and never
            silently discarded.
          </p>
        </div>
        <button
          onClick={handleProcess}
          disabled={!allUploaded || processing}
          className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-colors ${
            allUploaded && !processing
              ? "bg-indigo-600 text-white hover:bg-indigo-700"
              : "bg-slate-200 text-slate-500 cursor-not-allowed"
          }`}
        >
          <Play className="w-4 h-4" />
          {processing ? "Processing Data..." : "Process Data & Generate Report"}
        </button>
      </div>

      {/* Three Upload Dropzones */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {DATASET_META.map((meta) => {
          const item = uploads[meta.key];
          const isUploading = uploadingKey === meta.key;
          const errMsg = uploadErrors[meta.key];
          const isDragging = dragKey === meta.key;

          return (
            <div
              key={meta.key}
              className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm flex flex-col"
            >
              <div className="flex items-center justify-between gap-2 mb-3">
                <div>
                  <h4 className="text-sm font-semibold text-slate-900">{meta.title}</h4>
                  <p className="text-xs text-slate-500 font-mono">{meta.filenameHint}</p>
                </div>
                {item && <StatusBadge status={item.status} />}
              </div>

              <label
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragKey(meta.key);
                }}
                onDragLeave={() => setDragKey(null)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragKey(null);
                  const file = e.dataTransfer.files?.[0];
                  if (file) void handleFile(meta.key, file);
                }}
                className={`border-2 border-dashed rounded-lg p-5 text-center cursor-pointer transition-colors ${
                  isDragging
                    ? "border-indigo-500 bg-indigo-50/60"
                    : "border-slate-300 hover:border-indigo-400 hover:bg-slate-50"
                }`}
              >
                <input
                  type="file"
                  accept=".csv,text/csv"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) void handleFile(meta.key, file);
                    e.target.value = "";
                  }}
                />
                <UploadCloud className="w-6 h-6 text-slate-400 mx-auto" />
                <p className="mt-2 text-xs font-medium text-slate-700">
                  {isUploading ? "Validating CSV..." : "Drop CSV here or click to browse"}
                </p>
                <p className="mt-1 text-[11px] text-slate-400">
                  Required: {meta.columns.join(", ")}
                </p>
              </label>

              {errMsg && (
                <div className="mt-3 p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-800 flex items-start gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{errMsg}</span>
                </div>
              )}

              {item && (
                <div className="mt-4 pt-3 border-t border-slate-100 space-y-2 text-xs">
                  <div className="flex justify-between text-slate-600">
                    <span>File</span>
                    <span className="font-medium text-slate-900 truncate max-w-[160px]">
                      {item.filename} ({formatBytes(item.file_size_bytes)})
                    </span>
                  </div>
                  <div className="grid grid-cols-3 gap-2 pt-1">
                    <div className="bg-slate-50 rounded p-2 text-center">
                      <p className="text-[10px] uppercase text-slate-500">Total</p>
                      <p className="font-semibold text-slate-900">{item.total_rows}</p>
                    </div>
                    <div className="bg-emerald-50 rounded p-2 text-center">
                      <p className="text-[10px] uppercase text-emerald-700">Valid</p>
                      <p className="font-semibold text-emerald-800">{item.valid_rows}</p>
                    </div>
                    <div className="bg-rose-50 rounded p-2 text-center">
                      <p className="text-[10px] uppercase text-rose-700">Invalid</p>
                      <p className="font-semibold text-rose-800">{item.invalid_rows}</p>
                    </div>
                  </div>

                  {item.duplicate_rows > 0 && (
                    <p className="text-[11px] text-amber-700">
                      Duplicate records detected: <strong>{item.duplicate_rows}</strong>
                    </p>
                  )}

                  {item.errors.length > 0 && (
                    <div className="mt-2 max-h-40 overflow-y-auto border border-slate-200 rounded-lg divide-y divide-slate-100">
                      {item.errors.slice(0, 15).map((err, idx) => (
                        <div key={idx} className="p-2 text-[11px] bg-white">
                          <span className="font-semibold text-rose-700">
                            {err.row_number ? `Row ${err.row_number}` : "Schema"} ({err.field}):
                          </span>{" "}
                          <span className="text-slate-700">{err.message}</span>
                        </div>
                      ))}
                      {item.errors.length > 15 && (
                        <div className="p-2 text-[11px] text-slate-500 bg-slate-50">
                          + {item.errors.length - 15} more issue(s) logged in full report
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Processing Error Banner */}
      {processError && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-sm text-rose-800 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">Processing Run Failed</p>
            <p className="text-xs mt-1">{processError}</p>
            <p className="text-xs mt-1 text-rose-700">
              Previous successful dashboard analytics and Excel reports have been preserved.
            </p>
          </div>
        </div>
      )}

      {/* Processing Success Summary */}
      {processResult && (
        <div className="bg-white border border-emerald-200 rounded-xl p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <CheckCircle2 className="w-6 h-6 text-emerald-600" />
              <div>
                <h4 className="text-sm font-semibold text-slate-900">
                  Processing Completed Successfully
                </h4>
                <p className="text-xs text-slate-500">
                  Run ID: <span className="font-mono">{processResult.run.id}</span>
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {processResult.report && (
                <a
                  href={api.getReportDownloadUrl(processResult.report.id)}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 text-white text-xs font-medium hover:bg-emerald-700"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download Excel Report
                </a>
              )}
              <button
                onClick={() => onNavigate("overview")}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 text-slate-700 text-xs font-medium hover:bg-slate-50"
              >
                <FileSpreadsheet className="w-3.5 h-3.5" />
                View Dashboard
              </button>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="bg-slate-50 rounded-lg p-3">
              <p className="text-slate-500">Total Revenue</p>
              <p className="text-base font-semibold text-slate-900 mt-0.5">
                {formatCurrency(processResult.run.total_revenue)}
              </p>
            </div>
            <div className="bg-slate-50 rounded-lg p-3">
              <p className="text-slate-500">Valid / Total Rows</p>
              <p className="text-base font-semibold text-slate-900 mt-0.5">
                {formatNumber(processResult.data_quality.valid_rows)} /{" "}
                {formatNumber(processResult.data_quality.total_rows_received)}
              </p>
            </div>
            <div className="bg-slate-50 rounded-lg p-3">
              <p className="text-slate-500">Invalid Rows Excluded</p>
              <p className="text-base font-semibold text-rose-700 mt-0.5">
                {formatNumber(processResult.data_quality.invalid_rows)}
              </p>
            </div>
            <div className="bg-slate-50 rounded-lg p-3">
              <p className="text-slate-500">Low / Out-of-Stock</p>
              <p className="text-base font-semibold text-amber-700 mt-0.5">
                {processResult.run.low_stock_count} / {processResult.run.out_of_stock_count}
              </p>
            </div>
          </div>

          {processResult.warnings.length > 0 && (
            <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 space-y-1">
              {processResult.warnings.map((w, idx) => (
                <p key={idx} className="text-xs text-amber-900">
                  • {w}
                </p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
