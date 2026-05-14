import { useState } from "react";
import type { Detection, ZoneStat, RunStats } from "../types";

interface Props {
  frame: string | null;
  frameNumber: number;
  totalFrames: number;
  detections: Detection[];
  zoneStats: Record<string, ZoneStat>;
  running: boolean;
  finished: boolean;
  heatmap: string | null;
  summary: string[] | null;
  stats: RunStats | null;
  onReplay: () => void;
}

function MetricPill({ label, value, accent }: { label: string; value: string | number; accent?: string }) {
  return (
    <div className="flex flex-col items-center gap-0.5 px-3 py-1.5">
      <span className={`text-base font-bold tabular-nums ${accent || "text-white"}`}>{value}</span>
      <span className="text-[9px] uppercase tracking-wider text-zinc-400 font-medium">{label}</span>
    </div>
  );
}

export default function VideoFeed({
  frame,
  frameNumber,
  totalFrames,
  detections,
  zoneStats,
  running,
  finished,
  heatmap,
  summary,
  stats,
  onReplay,
}: Props) {
  const progress = totalFrames > 0 ? (frameNumber / totalFrames) * 100 : 0;
  const personCount = detections.length;
  const totalOccupancy = Object.values(zoneStats).reduce((s, z) => s + z.occupancy, 0);
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [briefingOpen, setBriefingOpen] = useState(true);

  const isPostRun = finished && !running;

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-4 py-2 border-b border-zinc-700/50">
        <h2 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
          {isPostRun ? "Run Summary" : "Live Feed"}
        </h2>
        <div className="flex items-center gap-4 text-xs text-zinc-400">
          {running && (
            <>
              <span className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
                LIVE
              </span>
              <span>Frame {frameNumber}/{totalFrames}</span>
              <span>{personCount} detected</span>
              <span>{totalOccupancy} in zones</span>
            </>
          )}
          {isPostRun && (
            <span className="text-zinc-500">Processing complete — {totalFrames} frames</span>
          )}
        </div>
      </div>

      <div className="flex-1 relative bg-black flex items-center justify-center overflow-hidden">
        {frame ? (
          <>
            <img
              src={`data:image/jpeg;base64,${isPostRun && heatmap && showHeatmap ? heatmap : frame}`}
              alt="Video feed"
              className="w-full h-full object-contain"
            />
            {isPostRun && (
              <>
                {briefingOpen && (stats || summary) && (
                  <div className="absolute top-3 right-3 w-[300px]">
                    <div className="bg-zinc-950/85 backdrop-blur-xl border border-zinc-700/40 rounded-2xl shadow-2xl shadow-black/50 overflow-hidden">
                      <div className="flex items-center justify-between px-3.5 pt-3 pb-2">
                        <div className="flex items-center gap-1.5">
                          <div className="w-5 h-5 rounded-md bg-blue-500/20 flex items-center justify-center">
                            <svg className="w-3 h-3 text-blue-400" viewBox="0 0 20 20" fill="currentColor">
                              <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a.75.75 0 000 1.5h.253a.25.25 0 01.244.304l-.459 2.066A1.75 1.75 0 0010.747 15H11a.75.75 0 000-1.5h-.253a.25.25 0 01-.244-.304l.459-2.066A1.75 1.75 0 009.253 9H9z" clipRule="evenodd" />
                            </svg>
                          </div>
                          <span className="text-[10px] font-semibold text-blue-400 uppercase tracking-widest">
                            Run Intel
                          </span>
                        </div>
                        <button
                          onClick={() => setBriefingOpen(false)}
                          className="text-zinc-500 hover:text-zinc-300 transition-colors -mr-1"
                        >
                          <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor">
                            <path d="M6.28 5.22a.75.75 0 00-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 101.06 1.06L10 11.06l3.72 3.72a.75.75 0 101.06-1.06L11.06 10l3.72-3.72a.75.75 0 00-1.06-1.06L10 8.94 6.28 5.22z" />
                          </svg>
                        </button>
                      </div>

                      {summary && summary.length > 0 && (
                        <div className="px-3.5 pt-2.5 pb-3">
                          <ul className="space-y-1.5">
                            {summary.map((bullet, i) => (
                              <li key={i} className="flex items-start gap-2 text-[11px] leading-snug text-zinc-300/90">
                                <span className="mt-1.5 w-1 h-1 rounded-full bg-blue-400/70 shrink-0" />
                                {bullet}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {!summary && stats && (
                        <div className="px-3.5 pt-2.5 pb-3">
                          <p className="text-[11px] text-zinc-500 italic">Generating insights...</p>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {!briefingOpen && (
                  <button
                    onClick={() => setBriefingOpen(true)}
                    className="absolute top-3 right-3 bg-zinc-950/70 backdrop-blur-lg border border-zinc-700/40 rounded-xl px-3 py-2 shadow-lg flex items-center gap-2 text-[11px] text-blue-400 font-medium hover:bg-zinc-800/80 transition-colors"
                  >
                    <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
                      <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a.75.75 0 000 1.5h.253a.25.25 0 01.244.304l-.459 2.066A1.75 1.75 0 0010.747 15H11a.75.75 0 000-1.5h-.253a.25.25 0 01-.244-.304l.459-2.066A1.75 1.75 0 009.253 9H9z" clipRule="evenodd" />
                    </svg>
                    Show Intel
                  </button>
                )}

                <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/60 via-black/20 to-transparent pt-12 pb-3 px-4 flex items-end justify-between">
                  <div className="flex items-center gap-2">
                    {heatmap && (
                      <button
                        onClick={() => setShowHeatmap(!showHeatmap)}
                        className={`flex items-center gap-1.5 text-[11px] font-medium px-3 py-1.5 rounded-lg backdrop-blur-sm transition-all ${
                          showHeatmap
                            ? "bg-orange-500/30 text-orange-300 border border-orange-500/30"
                            : "bg-zinc-800/60 text-zinc-400 border border-zinc-700/30 hover:text-zinc-200"
                        }`}
                      >
                        <svg className="w-3 h-3" viewBox="0 0 20 20" fill="currentColor">
                          <path fillRule="evenodd" d="M12.395 2.553a1 1 0 00-1.45-.385c-.345.23-.614.558-.822.88-.214.33-.403.713-.57 1.116-.334.804-.614 1.768-.84 2.734a31.365 31.365 0 00-.613 3.58 2.64 2.64 0 01-.945-1.067c-.328-.68-.398-1.534-.398-2.654A1 1 0 005.05 6.05 6.981 6.981 0 003 11a7 7 0 1011.95-4.95c-.592-.591-.98-.985-1.348-1.467-.363-.476-.724-1.063-1.207-2.03zM12.12 15.12A3 3 0 017 13s.879.5 2.5.5c0-1 .5-4 1.25-4.5.5 1 .786 1.293 1.371 1.879A2.99 2.99 0 0113 13a2.99 2.99 0 01-.879 2.121z" clipRule="evenodd" />
                        </svg>
                        {showHeatmap ? "Heatmap" : "Last Frame"}
                      </button>
                    )}
                  </div>
                  <button
                    onClick={() => { setShowHeatmap(true); setBriefingOpen(true); onReplay(); }}
                    className="flex items-center gap-1.5 bg-blue-600/90 hover:bg-blue-500 backdrop-blur-sm text-white text-[12px] font-semibold px-4 py-2 rounded-lg transition-all shadow-lg shadow-blue-900/40"
                  >
                    <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
                      <path fillRule="evenodd" d="M15.312 11.424a5.5 5.5 0 01-9.201 2.466l-.312-.311h2.433a.75.75 0 000-1.5H4.598a.75.75 0 00-.75.75v3.634a.75.75 0 001.5 0v-2.033l.312.311a7 7 0 0011.712-3.138.75.75 0 00-1.449-.39zm-9.624-2.848a.75.75 0 00-1.06 0l-.312.311V6.854a.75.75 0 00-1.5 0v3.634a.75.75 0 00.75.75h3.634a.75.75 0 000-1.5H4.768l.312-.311a5.5 5.5 0 019.201-2.466.75.75 0 101.449-.39A7 7 0 004.018 9.71l-.33-.33z" clipRule="evenodd" />
                    </svg>
                    Replay
                  </button>
                </div>
              </>
            )}
          </>
        ) : (
          <div className="text-zinc-600 text-sm">
            {running ? "Waiting for frames..." : "Select a scenario and press Start"}
          </div>
        )}
      </div>

      {(running || finished) && (
        <div className="h-1 bg-zinc-800">
          <div
            className={`h-full transition-all duration-300 ${isPostRun ? "bg-emerald-500" : "bg-blue-500"}`}
            style={{ width: `${progress}%` }}
          />
        </div>
      )}
    </div>
  );
}
