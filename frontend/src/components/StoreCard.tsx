import type { FleetStore } from "../data/fleetData";
import { formatRelativeTime } from "../data/fleetData";

interface StoreCardProps {
  store: FleetStore;
  onEnterStore: (id: string) => void;
  index: number;
}

const statusConfig = {
  normal: {
    dot: "bg-emerald-500",
    label: "Normal",
    labelColor: "text-emerald-400",
    border: "border-zinc-800 hover:border-zinc-600",
  },
  alert: {
    dot: "bg-amber-500 animate-pulse",
    label: "Alert",
    labelColor: "text-amber-400",
    border: "border-amber-500/20 hover:border-amber-500/40",
  },
  critical: {
    dot: "bg-red-500 animate-pulse",
    label: "Critical",
    labelColor: "text-red-400",
    border: "border-red-500/20 hover:border-red-500/40",
  },
};

const severityColors = {
  low: "text-zinc-400",
  medium: "text-amber-400",
  high: "text-red-400",
};

export default function StoreCard({ store, onEnterStore, index }: StoreCardProps) {
  const config = statusConfig[store.status];

  return (
    <div
      onClick={() => onEnterStore(store.id)}
      className={`bg-zinc-900 border ${config.border} rounded-xl p-4 cursor-pointer transition-all hover:bg-zinc-800/80 fleet-card-enter`}
      style={{ animationDelay: `${index * 50}ms` }}
    >
      {/* Header: store name + status */}
      <div className="flex items-start justify-between mb-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-zinc-100 truncate">
              #{store.storeNumber} {store.name}
            </h3>
            {store.hasLiveDemo && (
              <span className="shrink-0 text-[9px] font-bold px-1.5 py-0.5 rounded bg-blue-500/20 text-blue-400 border border-blue-500/30">
                LIVE
              </span>
            )}
          </div>
          <p className="text-[11px] text-zinc-500 mt-0.5">{store.location} &middot; {store.region}</p>
        </div>
        <div className="flex items-center gap-1.5 shrink-0 ml-2">
          <div className={`w-2 h-2 rounded-full ${config.dot}`} />
          <span className={`text-[10px] font-medium ${config.labelColor}`}>{config.label}</span>
        </div>
      </div>

      {/* Metrics grid */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-2 mb-3">
        <MetricCell
          label="Cameras"
          value={`${store.metrics.camerasOnline}/${store.metrics.camerasTotal}`}
          warn={store.metrics.camerasOnline < store.metrics.camerasTotal}
        />
        <MetricCell
          label="Occupancy"
          value={store.metrics.currentOccupancy.toString()}
          subValue={`/ ${store.metrics.maxOccupancy}`}
        />
        <MetricCell
          label="Dwell Alerts"
          value={store.metrics.dwellAlertsToday.toString()}
          warn={store.metrics.dwellAlertsToday > 8}
        />
        <MetricCell
          label="Conversion"
          value={`${(store.metrics.conversionRate * 100).toFixed(1)}%`}
          warn={store.metrics.conversionRate < 0.3}
        />
      </div>

      {/* Last alert strip */}
      {store.lastAlert && (
        <div className="border-t border-zinc-800 pt-2 mt-1">
          <div className="flex items-start gap-1.5">
            <svg className={`w-3 h-3 mt-0.5 shrink-0 ${severityColors[store.lastAlert.severity]}`} viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 6a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 6zm0 9a1 1 0 100-2 1 1 0 000 2z" clipRule="evenodd" />
            </svg>
            <div className="min-w-0 flex-1">
              <p className="text-[11px] text-zinc-400 truncate">{store.lastAlert.message}</p>
              <p className="text-[10px] text-zinc-600">{formatRelativeTime(store.lastAlert.minutesAgo)}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function MetricCell({
  label,
  value,
  subValue,
  warn,
}: {
  label: string;
  value: string;
  subValue?: string;
  warn?: boolean;
}) {
  return (
    <div>
      <div className="flex items-baseline gap-0.5">
        <span className={`text-sm font-semibold tabular-nums ${warn ? "text-amber-400" : "text-zinc-200"}`}>
          {value}
        </span>
        {subValue && <span className="text-[10px] text-zinc-600">{subValue}</span>}
      </div>
      <span className="text-[10px] text-zinc-500">{label}</span>
    </div>
  );
}
