import { useState } from "react";
import type { FleetStore } from "../data/fleetData";
import { useWebSocket } from "../hooks/useWebSocket";
import VideoFeed from "./VideoFeed";
import AgentActivityFeed from "./AgentActivityFeed";
import StoreDataPanel from "./StoreDataPanel";
import ScenarioSelector from "./ScenarioSelector";
import LiveMonitor from "./LiveMonitor";

interface StoreViewProps {
  store: FleetStore;
  onBack: () => void;
}

type StoreMode = "scenarios" | "live";

const statusConfig = {
  normal: { dot: "bg-emerald-500", label: "Normal", color: "text-emerald-400" },
  alert: { dot: "bg-amber-500 animate-pulse", label: "Alert", color: "text-amber-400" },
  critical: { dot: "bg-red-500 animate-pulse", label: "Critical", color: "text-red-400" },
};

export default function StoreView({ store, onBack }: StoreViewProps) {
  const [mode, setMode] = useState<StoreMode>("scenarios");
  const ws = useWebSocket();
  const config = statusConfig[store.status];

  if (!store.hasLiveDemo) {
    return (
      <div className="h-screen flex flex-col bg-zinc-950 text-zinc-100">
        <StoreHeader store={store} config={config} onBack={onBack} />
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center max-w-md">
            <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-zinc-800 border border-zinc-700 flex items-center justify-center">
              <svg className="w-8 h-8 text-zinc-500" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" d="M7.5 14.25v2.25m3-4.5v4.5m3-6.75v6.75m3-9v9M6 20.25h12A2.25 2.25 0 0020.25 18V6A2.25 2.25 0 0018 3.75H6A2.25 2.25 0 003.75 6v12A2.25 2.25 0 006 20.25z" />
              </svg>
            </div>
            <h2 className="text-lg font-semibold text-zinc-200 mb-2">Simulated Store Data</h2>
            <p className="text-sm text-zinc-500 mb-6">
              Store #{store.storeNumber} ({store.name}) is showing aggregated metrics.
              Live CV demo is available for Store #142 — Chicago Flagship.
            </p>
            <button
              onClick={onBack}
              className="text-sm font-medium px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white transition-colors"
            >
              Back to Fleet Dashboard
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen w-screen bg-zinc-950 text-zinc-100 flex flex-col overflow-hidden">
      <header className="flex items-center justify-between px-5 py-3 bg-zinc-900 border-b border-zinc-800">
        <div className="flex items-center gap-3">
          {/* Back button */}
          <button
            onClick={onBack}
            className="flex items-center gap-1.5 text-zinc-400 hover:text-zinc-200 transition-colors mr-2"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" d="M10.5 19.5L3 12m0 0l7.5-7.5M3 12h18" />
            </svg>
            <span className="text-xs font-medium">Fleet</span>
          </button>

          <div className="w-px h-6 bg-zinc-700" />

          {/* Store identity */}
          <div className="flex items-center gap-2">
            <div className={`w-2 h-2 rounded-full ${config.dot}`} />
            <div>
              <h1 className="text-sm font-bold tracking-wide">
                #{store.storeNumber} {store.name}
              </h1>
              <p className="text-[11px] text-zinc-500">
                {store.location} &middot; {store.region}
              </p>
            </div>
          </div>

          {/* Mode toggle */}
          <div className="flex items-center ml-6 bg-zinc-800 rounded-lg p-0.5">
            <button
              onClick={() => setMode("scenarios")}
              className={`text-xs font-medium px-3 py-1 rounded-md transition-colors ${
                mode === "scenarios"
                  ? "bg-zinc-700 text-white"
                  : "text-zinc-400 hover:text-zinc-200"
              }`}
            >
              Scenarios
            </button>
            <button
              onClick={() => setMode("live")}
              className={`text-xs font-medium px-3 py-1 rounded-md transition-colors ${
                mode === "live"
                  ? "bg-zinc-700 text-white"
                  : "text-zinc-400 hover:text-zinc-200"
              }`}
            >
              Live Monitor
            </button>
          </div>
        </div>

        {mode === "scenarios" && (
          <ScenarioSelector
            connected={ws.connected}
            running={ws.running}
            onStart={ws.start}
            onStop={ws.stop}
            scenarioName={ws.scenarioName}
          />
        )}
      </header>

      {mode === "scenarios" ? (
        <div className="flex-1 flex overflow-hidden">
          <div className="flex-1 flex flex-col min-w-0">
            <div className="flex-1 min-h-0">
              <VideoFeed
                frame={ws.frame}
                frameNumber={ws.frameNumber}
                totalFrames={ws.totalFrames}
                detections={ws.detections}
                zoneStats={ws.zoneStats}
                running={ws.running}
                finished={ws.finished}
                heatmap={ws.heatmap}
                summary={ws.summary}
                stats={ws.stats}
                onReplay={ws.replay}
              />
            </div>
            <div className="h-[280px] border-t border-zinc-800 bg-zinc-900/50">
              <StoreDataPanel
                zoneStats={ws.zoneStats}
                running={ws.running}
                activity={ws.activity}
              />
            </div>
          </div>
          <div className="w-[420px] border-l border-zinc-800 bg-zinc-900/50">
            <AgentActivityFeed activity={ws.activity} scenarioType={ws.scenarioType} />
          </div>
        </div>
      ) : (
        <div className="flex-1 overflow-hidden">
          <LiveMonitor />
        </div>
      )}
    </div>
  );
}

function StoreHeader({
  store,
  config,
  onBack,
}: {
  store: FleetStore;
  config: { dot: string; label: string; color: string };
  onBack: () => void;
}) {
  return (
    <header className="flex items-center px-5 py-3 bg-zinc-900 border-b border-zinc-800">
      <button
        onClick={onBack}
        className="flex items-center gap-1.5 text-zinc-400 hover:text-zinc-200 transition-colors mr-4"
      >
        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" d="M10.5 19.5L3 12m0 0l7.5-7.5M3 12h18" />
        </svg>
        <span className="text-xs font-medium">Fleet</span>
      </button>
      <div className="w-px h-6 bg-zinc-700 mr-3" />
      <div className={`w-2 h-2 rounded-full ${config.dot} mr-2`} />
      <div>
        <h1 className="text-sm font-bold">#{store.storeNumber} {store.name}</h1>
        <p className="text-[11px] text-zinc-500">{store.location}</p>
      </div>
    </header>
  );
}
