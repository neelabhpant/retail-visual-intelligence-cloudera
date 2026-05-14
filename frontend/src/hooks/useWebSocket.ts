import { useCallback, useEffect, useRef, useState } from "react";
import type {
  WSMessage,
  FrameMessage,
  DetectionEvent,
  ActivityItem,
  ZoneConfig,
  ZoneStat,
  Recommendation,
  RunStats,
} from "../types";

interface UseWebSocketReturn {
  connected: boolean;
  running: boolean;
  finished: boolean;
  frame: string | null;
  frameNumber: number;
  totalFrames: number;
  detections: FrameMessage["detections"];
  zoneStats: Record<string, ZoneStat>;
  zones: ZoneConfig[];
  activity: ActivityItem[];
  scenarioName: string;
  scenarioType: string;
  lastScenarioId: string;
  heatmap: string | null;
  summary: string[] | null;
  stats: RunStats | null;
  start: (scenarioId: string) => void;
  stop: () => void;
  replay: () => void;
}

let activityCounter = 0;

export function useWebSocket(): UseWebSocketReturn {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [running, setRunning] = useState(false);
  const [finished, setFinished] = useState(false);
  const lastScenarioIdRef = useRef("");
  const [frame, setFrame] = useState<string | null>(null);
  const [frameNumber, setFrameNumber] = useState(0);
  const [totalFrames, setTotalFrames] = useState(0);
  const [detections, setDetections] = useState<FrameMessage["detections"]>([]);
  const [zoneStats, setZoneStats] = useState<Record<string, ZoneStat>>({});
  const [zones, setZones] = useState<ZoneConfig[]>([]);
  const [activity, setActivity] = useState<ActivityItem[]>([]);
  const [scenarioName, setScenarioName] = useState("");
  const [scenarioType, setScenarioType] = useState("dwell");
  const [heatmap, setHeatmap] = useState<string | null>(null);
  const [summary, setSummary] = useState<string[] | null>(null);
  const [stats, setStats] = useState<RunStats | null>(null);

  const addActivity = useCallback(
    (kind: ActivityItem["kind"], agent: string | undefined, data: ActivityItem["data"]) => {
      activityCounter++;
      setActivity((prev) => [
        { id: `act-${activityCounter}`, timestamp: Date.now(), kind, agent, data },
        ...prev,
      ].slice(0, 200));
    },
    []
  );

  useEffect(() => {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${proto}//${window.location.host}/ws/stream`);
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => {
      setConnected(false);
      setRunning(false);
    };

    ws.onmessage = (evt) => {
      const msg: WSMessage = JSON.parse(evt.data);

      switch (msg.type) {
        case "frame":
          setFrame(msg.data);
          setFrameNumber(msg.frame_number);
          setTotalFrames(msg.total_frames);
          setDetections(msg.detections);
          setZoneStats(msg.zone_stats);
          break;

        case "detection_event": {
          const de = msg.data as DetectionEvent;
          if (de.type === "zone_enter" || de.type === "zone_exit" || de.type === "dwell_threshold" || de.type === "suspicious_behavior" || de.type === "product_detected") {
            addActivity("event", undefined, de);
          }
          break;
        }

        case "agent_update": {
          const au = msg as { type: "agent_update"; agent: string; status: string; data?: unknown };
          if (au.status === "running") {
            addActivity("agent_running", au.agent, au.data as ActivityItem["data"]);
          } else if (au.status === "complete") {
            addActivity("agent_complete", au.agent, au.data as ActivityItem["data"]);
          }
          break;
        }

        case "recommendation": {
          const rec = msg as Recommendation;
          addActivity("recommendation", "recommendation_engine", rec.data);
          break;
        }

        case "scenario_started":
          setRunning(true);
          setFinished(false);
          setActivity([]);
          setScenarioName(msg.data.name);
          setScenarioType(msg.data.scenario_type || "dwell");
          setZones(msg.data.zones);
          setTotalFrames(msg.data.total_frames);
          break;

        case "scenario_ended":
          setRunning(false);
          setFinished(true);
          if (msg.data.heatmap) setHeatmap(msg.data.heatmap);
          if (msg.data.summary) setSummary(msg.data.summary);
          if (msg.data.stats) setStats(msg.data.stats);
          break;
      }
    };

    return () => ws.close();
  }, [addActivity]);

  const start = useCallback((scenarioId: string) => {
    lastScenarioIdRef.current = scenarioId;
    wsRef.current?.send(JSON.stringify({ action: "start", scenario_id: scenarioId }));
  }, []);

  const replay = useCallback(() => {
    if (lastScenarioIdRef.current) {
      setFrame(null);
      setFrameNumber(0);
      setDetections([]);
      setZoneStats({});
      setFinished(false);
      setHeatmap(null);
      setSummary(null);
      setStats(null);
      wsRef.current?.send(JSON.stringify({ action: "start", scenario_id: lastScenarioIdRef.current }));
    }
  }, []);

  const stop = useCallback(() => {
    wsRef.current?.send(JSON.stringify({ action: "stop" }));
  }, []);

  return {
    connected,
    running,
    finished,
    frame,
    frameNumber,
    totalFrames,
    detections,
    zoneStats,
    zones,
    activity,
    scenarioName,
    scenarioType,
    lastScenarioId: lastScenarioIdRef.current,
    heatmap,
    summary,
    stats,
    start,
    stop,
    replay,
  };
}
