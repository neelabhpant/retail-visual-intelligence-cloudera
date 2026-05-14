import { useState } from "react";
import { FLEET_STORES, FLEET_SUMMARY } from "../data/fleetData";
import FleetHeader from "./FleetHeader";
import FleetKPIBar from "./FleetKPIBar";
import StoreCard from "./StoreCard";
import ArchitectureView from "./ArchitectureView";

interface FleetDashboardProps {
  onEnterStore: (storeId: string) => void;
}

type FleetTab = "stores" | "architecture";

const statusOrder = { critical: 0, alert: 1, normal: 2 };

export default function FleetDashboard({ onEnterStore }: FleetDashboardProps) {
  const [tab, setTab] = useState<FleetTab>("stores");

  const sorted = [...FLEET_STORES].sort(
    (a, b) => statusOrder[a.status] - statusOrder[b.status]
  );

  return (
    <div className="h-screen flex flex-col bg-zinc-950 text-zinc-100">
      <FleetHeader summary={FLEET_SUMMARY} />
      <FleetKPIBar summary={FLEET_SUMMARY} />

      {/* Tab switcher */}
      <div className="px-6 pt-4 pb-2 flex items-center gap-1 bg-zinc-950">
        <button
          onClick={() => setTab("stores")}
          className={`text-xs font-medium px-4 py-1.5 rounded-md transition-colors ${
            tab === "stores"
              ? "bg-zinc-800 text-white"
              : "text-zinc-500 hover:text-zinc-300"
          }`}
        >
          Stores
        </button>
        <button
          onClick={() => setTab("architecture")}
          className={`text-xs font-medium px-4 py-1.5 rounded-md transition-colors ${
            tab === "architecture"
              ? "bg-zinc-800 text-white"
              : "text-zinc-500 hover:text-zinc-300"
          }`}
        >
          Architecture
        </button>
      </div>

      <div className="flex-1 overflow-y-auto">
        {tab === "stores" ? (
          <div className="px-6 py-3">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-base font-semibold text-zinc-100">Monitored Stores</h2>
                <p className="text-[11px] text-zinc-500 mt-0.5">
                  Showing 12 of {FLEET_SUMMARY.totalStores} stores &middot; Sorted by alert severity
                </p>
              </div>
              <div className="flex items-center gap-4">
                <div className="flex items-center gap-3 text-[11px] text-zinc-500">
                  <span className="flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-red-500" /> {FLEET_SUMMARY.criticalStores} Critical
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-amber-500" /> {FLEET_SUMMARY.activeAlerts} Alerts
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-emerald-500" /> {FLEET_SUMMARY.totalStores - FLEET_SUMMARY.criticalStores - FLEET_SUMMARY.activeAlerts} Normal
                  </span>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {sorted.map((store, i) => (
                <StoreCard
                  key={store.id}
                  store={store}
                  onEnterStore={onEnterStore}
                  index={i}
                />
              ))}
            </div>
          </div>
        ) : (
          <ArchitectureView />
        )}

        {/* Footer */}
        <div className="mx-6 mt-4 pb-4 flex items-center justify-between border-t border-zinc-800 pt-4">
          <div className="text-[11px] text-zinc-600">
            Cloudera Retail Visual Intelligence Platform v1.0 &middot; {FLEET_SUMMARY.eventsProcessedToday.toLocaleString()} events processed today
          </div>
          <div className="text-[11px] text-zinc-600">
            {FLEET_SUMMARY.aiAgentsActive.toLocaleString()} AI agents active across fleet
          </div>
        </div>
      </div>
    </div>
  );
}
