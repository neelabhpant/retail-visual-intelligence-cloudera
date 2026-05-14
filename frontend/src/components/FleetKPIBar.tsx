import type { FleetSummary } from "../data/fleetData";

interface FleetKPIBarProps {
  summary: FleetSummary;
}

interface KPIItem {
  label: string;
  value: string;
  color: string;
  subValue?: string;
}

export default function FleetKPIBar({ summary }: FleetKPIBarProps) {
  const kpis: KPIItem[] = [
    {
      label: "Stores Monitored",
      value: summary.totalStores.toLocaleString(),
      color: "text-blue-400",
    },
    {
      label: "Cameras Online",
      value: summary.camerasOnline.toLocaleString(),
      color: "text-emerald-400",
      subValue: `/ ${summary.totalCameras.toLocaleString()}`,
    },
    {
      label: "Active Alerts",
      value: summary.activeAlerts.toString(),
      color: summary.activeAlerts > 20 ? "text-amber-400" : "text-zinc-200",
    },
    {
      label: "Critical Stores",
      value: summary.criticalStores.toString(),
      color: summary.criticalStores > 0 ? "text-red-400" : "text-emerald-400",
    },
    {
      label: "Fleet Occupancy",
      value: summary.fleetOccupancy.toLocaleString(),
      color: "text-blue-400",
    },
    {
      label: "Dwell Alerts Today",
      value: summary.dwellAlertsToday.toLocaleString(),
      color: "text-amber-400",
    },
    {
      label: "Conversion Rate",
      value: `${(summary.conversionRate * 100).toFixed(1)}%`,
      color: "text-emerald-400",
    },
    {
      label: "Platform Uptime",
      value: `${summary.uptimePercent}%`,
      color: "text-emerald-400",
    },
  ];

  return (
    <div className="bg-zinc-900/80 border-b border-zinc-800 px-6 py-3">
      <div className="grid grid-cols-4 lg:grid-cols-8 gap-4">
        {kpis.map((kpi) => (
          <div key={kpi.label} className="flex flex-col">
            <div className="flex items-baseline gap-1">
              <span className={`text-lg font-bold tabular-nums ${kpi.color}`}>
                {kpi.value}
              </span>
              {kpi.subValue && (
                <span className="text-xs text-zinc-600">{kpi.subValue}</span>
              )}
            </div>
            <span className="text-[10px] text-zinc-500 mt-0.5">{kpi.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
