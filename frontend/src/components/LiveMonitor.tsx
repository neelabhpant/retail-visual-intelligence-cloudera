import { useCallback, useEffect, useRef, useState } from "react";
import { useWebcamSocket } from "../hooks/useWebcamSocket";
import type { LiveZone } from "../types";

const ZONE_COLORS = ["#3B82F6", "#EF4444", "#10B981", "#F59E0B", "#8B5CF6", "#EC4899"];
const CAPTURE_WIDTH = 640;
const CAPTURE_HEIGHT = 480;

export default function LiveMonitor() {
  const ws = useWebcamSocket();
  const overlayRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);

  const [zones, setZones] = useState<LiveZone[]>([]);
  const [drawing, setDrawing] = useState(false);
  const [currentPoints, setCurrentPoints] = useState<number[][]>([]);
  const [showForm, setShowForm] = useState(false);
  const [formName, setFormName] = useState("");
  const [formThreshold, setFormThreshold] = useState("30");

  const getCanvasCoords = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = overlayRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return null;
    const rect = canvas.getBoundingClientRect();
    const imgRect = img.getBoundingClientRect();
    const x = (e.clientX - imgRect.left) / imgRect.width;
    const y = (e.clientY - imgRect.top) / imgRect.height;
    if (x < 0 || x > 1 || y < 0 || y > 1) return null;
    return [x, y];
  }, []);

  const drawOverlay = useCallback(() => {
    const canvas = overlayRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;
    const rect = img.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;
    canvas.style.left = `${rect.left - (containerRef.current?.getBoundingClientRect().left ?? 0)}px`;
    canvas.style.top = `${rect.top - (containerRef.current?.getBoundingClientRect().top ?? 0)}px`;
    const ctx = canvas.getContext("2d")!;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    for (const zone of zones) {
      const pts = zone.polygon.map(([nx, ny]) => [nx * canvas.width, ny * canvas.height]);
      if (pts.length < 3) continue;
      ctx.beginPath();
      ctx.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
      ctx.closePath();
      ctx.fillStyle = zone.color + "20";
      ctx.fill();
      ctx.strokeStyle = zone.color;
      ctx.lineWidth = 2;
      ctx.stroke();
      const cx = pts.reduce((s, p) => s + p[0], 0) / pts.length;
      const cy = pts.reduce((s, p) => s + p[1], 0) / pts.length;
      ctx.font = "12px system-ui";
      ctx.fillStyle = zone.color;
      ctx.textAlign = "center";
      ctx.fillText(zone.label, cx, cy);
    }

    if (currentPoints.length > 0) {
      const pts = currentPoints.map(([nx, ny]) => [nx * canvas.width, ny * canvas.height]);
      ctx.beginPath();
      ctx.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
      ctx.strokeStyle = "#FBBF24";
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 3]);
      ctx.stroke();
      ctx.setLineDash([]);

      for (const [px, py] of pts) {
        ctx.beginPath();
        ctx.arc(px, py, 4, 0, Math.PI * 2);
        ctx.fillStyle = "#FBBF24";
        ctx.fill();
        ctx.strokeStyle = "#000";
        ctx.lineWidth = 1;
        ctx.stroke();
      }

      if (pts.length > 0) {
        ctx.beginPath();
        ctx.arc(pts[0][0], pts[0][1], 10, 0, Math.PI * 2);
        ctx.strokeStyle = "#FBBF2480";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    }
  }, [zones, currentPoints]);

  useEffect(() => {
    drawOverlay();
  }, [drawOverlay, ws.frame]);

  useEffect(() => {
    const onResize = () => drawOverlay();
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [drawOverlay]);

  const handleCanvasClick = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!drawing || showForm) return;
    const coord = getCanvasCoords(e);
    if (!coord) return;

    if (currentPoints.length >= 3) {
      const first = currentPoints[0];
      const dist = Math.sqrt((coord[0] - first[0]) ** 2 + (coord[1] - first[1]) ** 2);
      if (dist < 0.03) {
        setShowForm(true);
        setFormName(`Zone ${zones.length + 1}`);
        return;
      }
    }

    setCurrentPoints((prev) => [...prev, coord]);
  }, [drawing, showForm, currentPoints, getCanvasCoords, zones.length]);

  const commitZone = useCallback(() => {
    if (currentPoints.length < 3) return;
    const newZone: LiveZone = {
      id: `zone_${Date.now()}`,
      label: formName || `Zone ${zones.length + 1}`,
      polygon: currentPoints,
      dwell_threshold_seconds: parseInt(formThreshold) || 30,
      color: ZONE_COLORS[zones.length % ZONE_COLORS.length],
    };
    const updated = [...zones, newZone];
    setZones(updated);
    setCurrentPoints([]);
    setShowForm(false);
    setDrawing(false);
    ws.setZones(updated, CAPTURE_WIDTH, CAPTURE_HEIGHT);
  }, [currentPoints, formName, formThreshold, zones, ws]);

  const clearAllZones = useCallback(() => {
    setZones([]);
    setCurrentPoints([]);
    setDrawing(false);
    setShowForm(false);
    ws.clearZones();
  }, [ws]);

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-4 py-2 border-b border-zinc-700/50">
        <h2 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
          Live Monitor
        </h2>
        <div className="flex items-center gap-3">
          {!ws.streaming ? (
            <button
              onClick={ws.startStream}
              disabled={!ws.connected}
              className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 disabled:bg-zinc-700 disabled:text-zinc-500 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition-colors"
            >
              <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
                <path d="M1 8a7 7 0 1114 0A7 7 0 011 8zm15.95-1.43a.75.75 0 01.021 1.06l-3 3.25a.75.75 0 01-1.085.007l-1.5-1.5a.75.75 0 111.06-1.06l.94.94 2.504-2.718a.75.75 0 011.06-.021z" />
              </svg>
              Start Webcam
            </button>
          ) : (
            <button
              onClick={ws.stopStream}
              className="flex items-center gap-2 bg-red-600 hover:bg-red-500 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition-colors"
            >
              <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 001 1h4a1 1 0 001-1V8a1 1 0 00-1-1H8z" clipRule="evenodd" />
              </svg>
              Stop
            </button>
          )}

          {ws.streaming && (
            <>
              <button
                onClick={() => { setDrawing(!drawing); setCurrentPoints([]); setShowForm(false); }}
                className={`text-xs font-medium px-3 py-1.5 rounded-lg transition-colors ${
                  drawing
                    ? "bg-amber-500/20 text-amber-300 border border-amber-500/30"
                    : "bg-zinc-700 text-zinc-300 hover:bg-zinc-600"
                }`}
              >
                {drawing ? "Cancel Draw" : "Draw Zone"}
              </button>
              {zones.length > 0 && (
                <button
                  onClick={clearAllZones}
                  className="text-xs font-medium px-3 py-1.5 rounded-lg bg-zinc-700 text-zinc-400 hover:bg-zinc-600 hover:text-zinc-200 transition-colors"
                >
                  Clear Zones
                </button>
              )}
            </>
          )}

          <div className="flex items-center gap-2 ml-2">
            <span className={`w-2 h-2 rounded-full ${ws.connected ? "bg-emerald-400" : "bg-red-500"}`} />
            <span className="text-[11px] text-zinc-500">
              {ws.streaming ? "Streaming" : ws.connected ? "Ready" : "Disconnected"}
            </span>
          </div>
        </div>
      </div>

      <div className="flex-1 flex flex-col min-h-0">
        <div ref={containerRef} className="flex-1 relative bg-black flex items-center justify-center overflow-hidden">
          {ws.frame ? (
            <>
              <img
                ref={imgRef}
                src={`data:image/jpeg;base64,${ws.frame}`}
                alt="Live feed"
                className="w-full h-full object-contain"
                onLoad={drawOverlay}
              />
              <canvas
                ref={overlayRef}
                onClick={handleCanvasClick}
                className={`absolute ${drawing ? "cursor-crosshair" : "pointer-events-none"}`}
                style={{ top: 0, left: 0 }}
              />

              {showForm && (
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-zinc-900/95 backdrop-blur-xl border border-zinc-700/50 rounded-2xl p-5 shadow-2xl w-72 z-20">
                  <h3 className="text-sm font-semibold text-zinc-200 mb-3">New Zone</h3>
                  <div className="space-y-3">
                    <div>
                      <label className="text-[11px] text-zinc-400 block mb-1">Name</label>
                      <input
                        type="text"
                        value={formName}
                        onChange={(e) => setFormName(e.target.value)}
                        autoFocus
                        className="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-zinc-200 focus:ring-blue-500 focus:border-blue-500 outline-none"
                      />
                    </div>
                    <div>
                      <label className="text-[11px] text-zinc-400 block mb-1">Dwell Threshold (seconds)</label>
                      <input
                        type="number"
                        value={formThreshold}
                        onChange={(e) => setFormThreshold(e.target.value)}
                        min="1"
                        className="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-1.5 text-sm text-zinc-200 focus:ring-blue-500 focus:border-blue-500 outline-none"
                      />
                    </div>
                    <div className="flex gap-2 pt-1">
                      <button
                        onClick={commitZone}
                        className="flex-1 bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium py-1.5 rounded-lg transition-colors"
                      >
                        Create
                      </button>
                      <button
                        onClick={() => { setShowForm(false); setCurrentPoints([]); setDrawing(false); }}
                        className="flex-1 bg-zinc-700 hover:bg-zinc-600 text-zinc-300 text-sm font-medium py-1.5 rounded-lg transition-colors"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {drawing && !showForm && (
                <div className="absolute bottom-3 left-1/2 -translate-x-1/2 bg-zinc-900/80 backdrop-blur-sm border border-amber-500/20 rounded-lg px-4 py-2 text-xs text-amber-300">
                  Click to add points. Click near first point to close polygon. ({currentPoints.length} points)
                </div>
              )}
            </>
          ) : (
            <div className="text-zinc-600 text-sm">
              {ws.connected ? "Click \"Start Webcam\" to begin" : "Connecting..."}
            </div>
          )}
        </div>

        {(zones.length > 0 || ws.streaming) && (
          <div className="border-t border-zinc-800 bg-zinc-900/50 px-4 py-3">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">Zone Counters</h3>
              <span className="text-[11px] text-zinc-500">{ws.detections.length} people detected</span>
            </div>
            {zones.length === 0 ? (
              <p className="text-xs text-zinc-600">No zones defined. Click &quot;Draw Zone&quot; to create one.</p>
            ) : (
              <div className="grid gap-3" style={{ gridTemplateColumns: `repeat(${Math.min(zones.length, 4)}, 1fr)` }}>
                {zones.map((zone) => {
                  const cnt = ws.zoneCounters[zone.id] || { entered: 0, inside: 0, exited: 0 };
                  return (
                    <div key={zone.id} className="bg-zinc-800/50 border border-zinc-700/40 rounded-xl p-3">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: zone.color }} />
                        <span className="text-xs font-semibold text-zinc-200">{zone.label}</span>
                        <span className="text-[10px] text-zinc-500 ml-auto">{zone.dwell_threshold_seconds}s threshold</span>
                      </div>
                      <div className="grid grid-cols-3 gap-2 text-center">
                        <div>
                          <div className="text-base font-bold text-emerald-400 tabular-nums">{cnt.entered}</div>
                          <div className="text-[9px] text-zinc-500 uppercase">Entered</div>
                        </div>
                        <div>
                          <div className="text-base font-bold text-blue-400 tabular-nums">{cnt.inside}</div>
                          <div className="text-[9px] text-zinc-500 uppercase">Inside</div>
                        </div>
                        <div>
                          <div className="text-base font-bold text-zinc-400 tabular-nums">{cnt.exited}</div>
                          <div className="text-[9px] text-zinc-500 uppercase">Exited</div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
