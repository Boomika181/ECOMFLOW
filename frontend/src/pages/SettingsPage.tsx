import React from "react";
import type { HealthResponse } from "../types/api";

interface SettingsPageProps {
  reorderMultiplier: number;
  onChangeReorderMultiplier: (val: number) => void;
  health: HealthResponse | null;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({
  reorderMultiplier,
  onChangeReorderMultiplier,
  health,
}) => {
  return (
    <div className="space-y-6 max-w-3xl">
      <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">Inventory Reorder Policy</h3>
          <p className="text-xs text-slate-500 mt-1">
            Configure the target stock multiplier used when calculating suggested reorder quantities
            during data processing.
          </p>
        </div>

        <div className="flex items-center gap-4">
          <label className="text-xs font-medium text-slate-700 w-44">
            Target Stock Multiplier
          </label>
          <input
            type="number"
            min={1}
            max={10}
            step={0.5}
            value={reorderMultiplier}
            onChange={(e) => {
              const parsed = parseFloat(e.target.value);
              if (!Number.isNaN(parsed) && parsed >= 1 && parsed <= 10) {
                onChangeReorderMultiplier(parsed);
              }
            }}
            className="w-28 px-3 py-1.5 rounded-lg border border-slate-300 text-sm text-slate-900"
          />
          <span className="text-xs text-slate-500">
            × reorder threshold (default 2.0×)
          </span>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-3">
        <h3 className="text-sm font-semibold text-slate-900">System & Environment Status</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <p className="text-slate-500">Backend Service</p>
            <p className="font-semibold text-slate-900 mt-0.5">
              {health ? `${health.service} (v${health.version})` : "Disconnected"}
            </p>
          </div>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <p className="text-slate-500">Database Engine</p>
            <p className="font-semibold text-slate-900 mt-0.5 uppercase">
              {health ? health.database : "Unknown"}
            </p>
          </div>
        </div>
        <p className="text-xs text-slate-500">
          SQLAlchemy repository layer is configured for local SQLite and supports PostgreSQL by
          setting <code className="px-1 py-0.5 bg-slate-100 rounded">DATABASE_URL</code>.
        </p>
      </div>
    </div>
  );
};
