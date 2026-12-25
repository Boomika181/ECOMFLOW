import React from "react";
import type { LucideIcon } from "lucide-react";

interface KpiCardProps {
  label: string;
  value: string;
  subtext?: string;
  icon: LucideIcon;
  tone?: "default" | "accent" | "warning" | "danger" | "success";
}

const ICON_TONE: Record<NonNullable<KpiCardProps["tone"]>, string> = {
  default: "bg-slate-100 text-slate-700",
  accent: "bg-indigo-50 text-indigo-600",
  warning: "bg-amber-50 text-amber-600",
  danger: "bg-rose-50 text-rose-600",
  success: "bg-emerald-50 text-emerald-600",
};

export const KpiCard: React.FC<KpiCardProps> = ({
  label,
  value,
  subtext,
  icon: Icon,
  tone = "default",
}) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{label}</p>
        <p className="mt-2 text-2xl font-semibold text-slate-900 tracking-tight truncate">{value}</p>
        {subtext && <p className="mt-1 text-xs text-slate-500 truncate">{subtext}</p>}
      </div>
      <div className={`p-2.5 rounded-lg shrink-0 ${ICON_TONE[tone]}`}>
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
};
