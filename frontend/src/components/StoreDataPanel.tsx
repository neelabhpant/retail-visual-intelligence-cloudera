import { useEffect, useMemo, useRef, useState } from "react";
import type { ActivityItem, DetectionEvent, ZoneStat, ZoneData, InventoryItem, Associate } from "../types";

interface Props {
  zoneStats: Record<string, ZoneStat>;
  running: boolean;
  activity: ActivityItem[];
}

const ZONE_COLORS: Record<string, string> = {
  zone_a: "border-red-500/50 bg-red-500/5",
  zone_b: "border-blue-500/50 bg-blue-500/5",
  zone_c: "border-emerald-500/50 bg-emerald-500/5",
};

const ZONE_DOT: Record<string, string> = {
  zone_a: "bg-red-500",
  zone_b: "bg-blue-500",
  zone_c: "bg-emerald-500",
};

function LiveNumber({ value, suffix = "", running }: { value: number; suffix?: string; running: boolean }) {
  const [flash, setFlash] = useState(false);
  const prev = useRef(value);

  useEffect(() => {
    if (running && prev.current !== value && value > 0) {
      setFlash(true);
      const t = setTimeout(() => setFlash(false), 600);
      return () => clearTimeout(t);
    }
    prev.current = value;
  }, [value, running]);

  useEffect(() => {
    prev.current = value;
  }, [value]);

  if (!running) return <span>—</span>;

  return (
    <span
      className={`transition-colors duration-500 ${
        flash ? "text-white" : "text-zinc-200"
      }`}
    >
      {value}{suffix}
    </span>
  );
}

export default function StoreDataPanel({ zoneStats, running, activity }: Props) {
  const [zones, setZones] = useState<ZoneData[]>([]);
  const [inventory, setInventory] = useState<InventoryItem[]>([]);
  const [baseAssociates, setBaseAssociates] = useState<Associate[]>([]);

  useEffect(() => {
    fetch("/api/store-data/zones").then((r) => r.json()).then(setZones).catch(() => {});
    fetch("/api/store-data/inventory").then((r) => r.json()).then(setInventory).catch(() => {});
    fetch("/api/store-data/associates").then((r) => r.json()).then(setBaseAssociates).catch(() => {});
  }, []);

  const associates = useMemo(() => {
    const updated = baseAssociates.map((a) => ({ ...a }));
    const dispatches = activity
      .filter((item) => item.kind === "agent_complete" && item.agent === "staffing_coordinator")
      .reverse();

    for (const item of dispatches) {
      const d = item.data as Record<string, unknown> | null;
      if (!d) continue;
      const target = d.dispatch_target as { id: string; name: string } | null | undefined;
      const zoneId = d.zone_id as string | undefined;
      if (target && zoneId) {
        const assoc = updated.find((a) => a.associate_id === target.id);
        if (assoc) {
          assoc.current_task = "dispatched";
          assoc.current_zone = zoneId;
        }
      }
    }
    return updated;
  }, [baseAssociates, activity]);

  const zoneCounts = useMemo(() => {
    const counts: Record<string, { entered: number; exited: number }> = {};
    for (const item of activity) {
      if (item.kind !== "event") continue;
      const ev = item.data as DetectionEvent;
      if (!ev.zone_id) continue;
      if (!counts[ev.zone_id]) counts[ev.zone_id] = { entered: 0, exited: 0 };
      if (ev.type === "zone_enter") counts[ev.zone_id].entered++;
      if (ev.type === "zone_exit") counts[ev.zone_id].exited++;
    }
    return counts;
  }, [activity]);

  const oosCount = inventory.filter((i) => i.current_stock === 0).length;
  const lowCount = inventory.filter(
    (i) => i.current_stock > 0 && i.current_stock <= i.min_stock_threshold
  ).length;
  const totalAssoc = associates.length;
  const availAssoc = associates.filter((a) => a.current_task === "available").length;
  const dispatchedAssoc = associates.filter((a) => a.current_task === "dispatched").length;

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-4 py-2 border-b border-zinc-700/50">
        <h2 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
          Store Data
        </h2>
        <div className="flex items-center gap-4 text-xs text-zinc-400">
          <span className={oosCount > 0 ? "text-red-400" : ""}>
            {oosCount} OOS
          </span>
          <span className={lowCount > 0 ? "text-yellow-400" : ""}>
            {lowCount} Low
          </span>
          <span>
            {availAssoc}/{totalAssoc} Staff
            {dispatchedAssoc > 0 && (
              <span className="text-cyan-400 ml-1">({dispatchedAssoc} dispatched)</span>
            )}
          </span>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-3">
        <div className="grid grid-cols-3 gap-3 mb-4">
          {zones.map((zone) => {
            const live = zoneStats[zone.zone_id];
            const occ = live?.occupancy ?? 0;
            const avgDwell = live?.avg_dwell ?? 0;
            const zoneInv = inventory.filter((i) => i.zone_id === zone.zone_id);
            const zoneOos = zoneInv.filter((i) => i.current_stock === 0).length;
            const zoneLow = zoneInv.filter(
              (i) => i.current_stock > 0 && i.current_stock <= i.min_stock_threshold
            ).length;
            const zoneAssoc = associates.filter((a) => a.current_zone === zone.zone_id);
            const counts = zoneCounts[zone.zone_id] || { entered: 0, exited: 0 };

            return (
              <div
                key={zone.zone_id}
                className={`rounded-lg border p-3 ${ZONE_COLORS[zone.zone_id] || "border-zinc-700 bg-zinc-800/50"}`}
              >
                <div className="flex items-center gap-2 mb-3">
                  <span className={`w-2.5 h-2.5 rounded-full ${ZONE_DOT[zone.zone_id] || "bg-zinc-500"}`} />
                  <span className="text-sm font-semibold text-zinc-200">{zone.zone_label}</span>
                </div>

                <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-xs">
                  <div className="text-zinc-500">Occupancy</div>
                  <div className="font-medium text-right">
                    <LiveNumber value={occ} running={running} />
                  </div>

                  <div className="text-zinc-500">Avg Dwell</div>
                  <div className="font-medium text-right">
                    <LiveNumber value={avgDwell} suffix="s" running={running} />
                  </div>

                  <div className="text-zinc-500">Entered</div>
                  <div className="font-medium text-right">
                    <LiveNumber value={counts.entered} running={running} />
                  </div>

                  <div className="text-zinc-500">Exited</div>
                  <div className="font-medium text-right">
                    <LiveNumber value={counts.exited} running={running} />
                  </div>

                  <div className="text-zinc-500">Inventory</div>
                      <div className="text-right">
                        {zoneOos > 0 && <span className="text-red-400 font-medium">{zoneOos} OOS </span>}
                        {zoneLow > 0 && <span className="text-yellow-400">{zoneLow} Low</span>}
                        {zoneOos === 0 && zoneLow === 0 && <span className="text-emerald-400">OK</span>}
                      </div>

                  <div className="text-zinc-500">Staff</div>
                  <div className="text-right text-zinc-200">
                    {zoneAssoc.length}
                    {" ("}
                    {zoneAssoc.filter((a) => a.current_task === "available").length} avail
                    {zoneAssoc.filter((a) => a.current_task === "dispatched").length > 0 && (
                      <span className="text-cyan-400">
                        , {zoneAssoc.filter((a) => a.current_task === "dispatched").length} sent
                      </span>
                    )}
                    {")"}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div className="rounded-lg border border-zinc-700/50 bg-zinc-800/30 p-3">
            <h3 className="text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">
              Inventory Alerts
            </h3>
            <div className="space-y-1.5">
              {inventory
                .filter((i) => i.current_stock === 0)
                .map((item) => (
                  <div key={item.sku} className="flex items-center justify-between text-xs">
                    <span className="text-red-400">{item.product_name}</span>
                    <span className="text-zinc-500">{item.sku}</span>
                  </div>
                ))}
              {inventory
                .filter((i) => i.current_stock > 0 && i.current_stock <= i.min_stock_threshold)
                .map((item) => (
                  <div key={item.sku} className="flex items-center justify-between text-xs">
                    <span className="text-yellow-400">
                      {item.product_name}{" "}
                      <span className="text-zinc-500">
                        ({item.current_stock}/{item.min_stock_threshold})
                      </span>
                    </span>
                    <span className="text-zinc-500">{item.sku}</span>
                  </div>
                ))}
              {oosCount === 0 && lowCount === 0 && (
                <p className="text-emerald-400 text-xs">All inventory healthy</p>
              )}
            </div>
          </div>

          <div className="rounded-lg border border-zinc-700/50 bg-zinc-800/30 p-3">
            <h3 className="text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">
              Associates On Shift
            </h3>
            <div className="space-y-1.5">
              {associates.map((a) => (
                <div key={a.associate_id} className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        a.current_task === "available"
                          ? "bg-emerald-400"
                          : a.current_task === "break"
                          ? "bg-zinc-500"
                          : a.current_task === "dispatched"
                          ? "bg-cyan-400"
                          : "bg-yellow-400"
                      }`}
                    />
                    <span className="text-zinc-200">{a.name}</span>
                    <span className="text-zinc-500">{a.role}</span>
                  </div>
                  <span
                    className={`text-xs ${
                      a.current_task === "available"
                        ? "text-emerald-400"
                        : a.current_task === "break"
                        ? "text-zinc-500"
                        : a.current_task === "dispatched"
                        ? "text-cyan-400"
                        : "text-yellow-400"
                    }`}
                  >
                    {a.current_task}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
