import React, { useCallback, useEffect, useState } from "react";
import { Layout } from "./components/Layout";
import { DataUploadPage } from "./pages/DataUploadPage";
import { HistoryPage } from "./pages/HistoryPage";
import { InventoryPage } from "./pages/InventoryPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ReportsPage } from "./pages/ReportsPage";
import { RestockAlertsPage } from "./pages/RestockAlertsPage";
import { SalesAnalyticsPage } from "./pages/SalesAnalyticsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { api } from "./services/api";
import type { DashboardSummaryResponse, HealthResponse, NavSection } from "./types/api";

export const App: React.FC = () => {
  const [activeSection, setActiveSection] = useState<NavSection>("overview");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null);
  const [summary, setSummary] = useState<DashboardSummaryResponse | null>(null);
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [summaryError, setSummaryError] = useState<string | null>(null);
  const [reorderMultiplier, setReorderMultiplier] = useState<number>(() => {
    const saved = localStorage.getItem("ecomflow_reorder_multiplier");
    const parsed = saved ? parseFloat(saved) : 2.0;
    return !Number.isNaN(parsed) && parsed >= 1 && parsed <= 10 ? parsed : 2.0;
  });

  const refreshGlobalData = useCallback(async () => {
    setSummaryLoading(true);
    try {
      const [h, s] = await Promise.all([api.getHealth(), api.getDashboardSummary()]);
      setHealth(h);
      setApiHealthy(h.status === "healthy");
      setSummary(s);
      setSummaryError(null);
    } catch (err) {
      setApiHealthy(false);
      setSummaryError(err instanceof Error ? err.message : "Could not connect to backend API.");
    } finally {
      setSummaryLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshGlobalData();
  }, [refreshGlobalData]);

  const handleMultiplierChange = (val: number) => {
    setReorderMultiplier(val);
    localStorage.setItem("ecomflow_reorder_multiplier", String(val));
  };

  const alertCount = summary ? summary.low_stock_items + summary.out_of_stock_items : 0;

  return (
    <Layout
      activeSection={activeSection}
      onNavigate={setActiveSection}
      apiHealthy={apiHealthy}
      alertCount={alertCount}
      latestReportId={summary?.latest_report_id ?? null}
    >
      {activeSection === "overview" && (
        <OverviewPage
          summary={summary}
          loading={summaryLoading}
          error={summaryError}
          onNavigate={setActiveSection}
        />
      )}
      {activeSection === "upload" && (
        <DataUploadPage
          reorderMultiplier={reorderMultiplier}
          onDataProcessed={refreshGlobalData}
          onNavigate={setActiveSection}
        />
      )}
      {activeSection === "sales" && <SalesAnalyticsPage />}
      {activeSection === "inventory" && <InventoryPage />}
      {activeSection === "alerts" && <RestockAlertsPage />}
      {activeSection === "reports" && <ReportsPage />}
      {activeSection === "history" && <HistoryPage />}
      {activeSection === "settings" && (
        <SettingsPage
          reorderMultiplier={reorderMultiplier}
          onChangeReorderMultiplier={handleMultiplierChange}
          health={health}
        />
      )}
    </Layout>
  );
};

export default App;
