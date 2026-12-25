import React from "react";

interface StatusBadgeProps {
  status: string;
}

const STYLE_MAP: Record<string, string> = {
  "In Stock": "bg-emerald-50 text-emerald-700 border-emerald-200",
  "Low Stock": "bg-amber-50 text-amber-800 border-amber-200",
  "Out of Stock": "bg-rose-50 text-rose-700 border-rose-200",
  "Oversold / Discrepancy": "bg-red-100 text-red-800 border-red-300",
  valid: "bg-emerald-50 text-emerald-700 border-emerald-200",
  valid_with_warnings: "bg-amber-50 text-amber-800 border-amber-200",
  invalid: "bg-rose-50 text-rose-700 border-rose-200",
  completed: "bg-emerald-50 text-emerald-700 border-emerald-200",
  failed: "bg-rose-50 text-rose-700 border-rose-200",
  Critical: "bg-rose-50 text-rose-700 border-rose-200",
  High: "bg-amber-50 text-amber-800 border-amber-200",
  Medium: "bg-blue-50 text-blue-700 border-blue-200",
};

const LABEL_MAP: Record<string, string> = {
  valid: "Valid",
  valid_with_warnings: "Valid with Warnings",
  invalid: "Invalid",
  completed: "Completed",
  failed: "Failed",
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const classes = STYLE_MAP[status] || "bg-slate-100 text-slate-700 border-slate-200";
  const label = LABEL_MAP[status] || status;
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${classes}`}
    >
      {label}
    </span>
  );
};
