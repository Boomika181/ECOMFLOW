import React, { useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  Boxes,
  Clock,
  Download,
  FileSpreadsheet,
  LayoutDashboard,
  Menu,
  Settings,
  UploadCloud,
  X,
} from "lucide-react";
import type { NavSection } from "../types/api";
import { api } from "../services/api";

interface LayoutProps {
  activeSection: NavSection;
  onNavigate: (section: NavSection) => void;
  apiHealthy: boolean | null;
  alertCount: number;
  latestReportId: string | null;
  children: React.ReactNode;
}

const NAV_ITEMS: { id: NavSection; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "upload", label: "Data Upload", icon: UploadCloud },
  { id: "sales", label: "Sales Analytics", icon: BarChart3 },
  { id: "inventory", label: "Inventory Management", icon: Boxes },
  { id: "alerts", label: "Restock Alerts", icon: AlertTriangle },
  { id: "reports", label: "Reports", icon: FileSpreadsheet },
  { id: "history", label: "Processing History", icon: Clock },
  { id: "settings", label: "Settings", icon: Settings },
];

export const Layout: React.FC<LayoutProps> = ({
  activeSection,
  onNavigate,
  apiHealthy,
  alertCount,
  latestReportId,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  const currentItem = NAV_ITEMS.find((item) => item.id === activeSection) || NAV_ITEMS[0];

  const handleNav = (id: NavSection) => {
    onNavigate(id);
    setMobileOpen(false);
  };

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Mobile backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-slate-900/40 z-30 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-white border-r border-slate-200 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="h-16 px-5 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-600 text-white font-bold text-sm flex items-center justify-center">
              EF
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-900 leading-none">EcomFlow</h1>
              <p className="text-[11px] text-slate-500 mt-0.5">Operations Automation</p>
            </div>
          </div>
          <button
            className="lg:hidden p-1 text-slate-500 hover:text-slate-900"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeSection === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleNav(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon className={`w-4 h-4 ${active ? "text-indigo-600" : "text-slate-400"}`} />
                  {item.label}
                </span>
                {item.id === "alerts" && alertCount > 0 && (
                  <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-rose-100 text-rose-700">
                    {alertCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-200">
          <p className="text-[11px] font-medium text-slate-500 leading-relaxed">
            From Raw Data to Operational Clarity.
          </p>
          <div className="mt-2 flex items-center gap-2 text-xs">
            <span
              className={`w-2 h-2 rounded-full ${
                apiHealthy === true
                  ? "bg-emerald-500"
                  : apiHealthy === false
                  ? "bg-rose-500"
                  : "bg-slate-300"
              }`}
            />
            <span className="text-slate-600">
              {apiHealthy === true
                ? "API Connected"
                : apiHealthy === false
                ? "API Unreachable"
                : "Checking API..."}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <button
              className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h2 className="text-lg font-semibold text-slate-900 truncate">{currentItem.label}</h2>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {latestReportId && (
              <a
                href={api.getReportDownloadUrl(latestReportId)}
                className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-slate-700 text-xs font-medium hover:bg-slate-50 transition-colors"
              >
                <Download className="w-3.5 h-3.5" />
                Latest Excel
              </a>
            )}
            <button
              onClick={() => onNavigate("upload")}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-medium hover:bg-indigo-700 transition-colors"
            >
              <UploadCloud className="w-3.5 h-3.5" />
              Upload CSVs
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
