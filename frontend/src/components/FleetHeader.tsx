import type { FleetSummary } from "../data/fleetData";

interface FleetHeaderProps {
  summary: FleetSummary;
}

export default function FleetHeader({ summary }: FleetHeaderProps) {
  const now = new Date();
  const timeStr = now.toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });

  return (
    <header className="flex items-center justify-between px-6 py-3 bg-zinc-900 border-b border-zinc-800">
      <div className="flex items-center gap-4">
        {/* Cloudera logo mark */}
        <div className="flex items-center gap-2">
          <div className="w-9 h-9 rounded-lg bg-orange-500/15 border border-orange-500/30 flex items-center justify-center">
            <svg className="w-5 h-5 text-orange-500" viewBox="0 0 20 20" fill="currentColor">
              <path
                fillRule="evenodd"
                d="M9.674 2.075a.75.75 0 01.652 0l7.25 3.5A.75.75 0 0118 6.327V17a.75.75 0 01-.75.75h-3.5a.75.75 0 01-.75-.75v-5.25h-6V17a.75.75 0 01-.75.75h-3.5A.75.75 0 012 17V6.327a.75.75 0 01.424-.752l7.25-3.5z"
                clipRule="evenodd"
              />
            </svg>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-bold tracking-widest text-orange-500 uppercase">
                Cloudera
              </span>
              <span className="text-[11px] text-zinc-600">|</span>
              <h1 className="text-sm font-semibold text-zinc-100 tracking-tight">
                Retail Visual Intelligence
              </h1>
            </div>
            <p className="text-[11px] text-zinc-500">
              Fleet Operations Center
            </p>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-5">
        {/* Notification bell */}
        <div className="relative">
          <svg className="w-5 h-5 text-zinc-500" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" d="M14.857 17.082a23.848 23.848 0 005.454-1.31A8.967 8.967 0 0118 9.75v-.7V9A6 6 0 006 9v.75a8.967 8.967 0 01-2.312 6.022c1.733.64 3.56 1.085 5.455 1.31m5.714 0a24.255 24.255 0 01-5.714 0m5.714 0a3 3 0 11-5.714 0" />
          </svg>
          <span className="absolute -top-1 -right-1 w-4 h-4 bg-red-500 rounded-full text-[9px] font-bold text-white flex items-center justify-center">
            {summary.activeAlerts}
          </span>
        </div>

        {/* Timestamp */}
        <div className="text-[11px] text-zinc-500">
          Last updated: {timeStr}
        </div>

        {/* Status indicator */}
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
          <span className="text-[11px] font-medium text-emerald-400">Live</span>
        </div>
      </div>
    </header>
  );
}
