import { useCallback, useEffect, useRef, useState } from "react";
import type { Detection, LiveZone, ZoneCounter } from "../types";

interface UseWebcamSocketReturn {
  connected: boolean;
  frame: string | null;
  detections: Detection[];
  zoneCounters: Record<string, ZoneCounter>;
  streaming: boolean;
  startStream: () => void;
  stopStream: () => void;
  setZones: (zones: LiveZone[], frameWidth: number, frameHeight: number) => void;
  clearZones: () => void;
}

const CAPTURE_WIDTH = 640;
const CAPTURE_HEIGHT = 480;
const CAPTURE_FPS = 10;

export function useWebcamSocket(): UseWebcamSocketReturn {
  const wsRef = useRef<WebSocket | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const waitingRef = useRef(false);

  const [connected, setConnected] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [frame, setFrame] = useState<string | null>(null);
  const [detections, setDetections] = useState<Detection[]>([]);
  const [zoneCounters, setZoneCounters] = useState<Record<string, ZoneCounter>>({});

  useEffect(() => {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${proto}//${window.location.host}/ws/live`);
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => {
      setConnected(false);
      setStreaming(false);
    };

    ws.onmessage = (evt) => {
      const msg = JSON.parse(evt.data);
      if (msg.type === "frame") {
        setFrame(msg.data);
        setDetections(msg.detections || []);
        setZoneCounters(msg.zone_counters || {});
        waitingRef.current = false;
      }
    };

    const video = document.createElement("video");
    video.setAttribute("playsinline", "true");
    video.setAttribute("autoplay", "true");
    video.muted = true;
    videoRef.current = video;

    const canvas = document.createElement("canvas");
    canvas.width = CAPTURE_WIDTH;
    canvas.height = CAPTURE_HEIGHT;
    canvasRef.current = canvas;

    return () => {
      ws.close();
      if (intervalRef.current) clearInterval(intervalRef.current);
      const stream = video.srcObject as MediaStream | null;
      stream?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  const startStream = useCallback(async () => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ws = wsRef.current;
    if (!video || !canvas || !ws) return;

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: CAPTURE_WIDTH }, height: { ideal: CAPTURE_HEIGHT }, facingMode: "user" },
        audio: false,
      });
      video.srcObject = stream;
      await video.play();

      const ctx = canvas.getContext("2d")!;
      setStreaming(true);

      intervalRef.current = setInterval(() => {
        if (ws.readyState !== WebSocket.OPEN || waitingRef.current) return;
        ctx.drawImage(video, 0, 0, CAPTURE_WIDTH, CAPTURE_HEIGHT);
        const dataUrl = canvas.toDataURL("image/jpeg", 0.7);
        const b64 = dataUrl.split(",")[1];
        waitingRef.current = true;
        ws.send(JSON.stringify({ action: "frame", data: b64 }));
      }, 1000 / CAPTURE_FPS);
    } catch {
      setStreaming(false);
    }
  }, []);

  const stopStream = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    const video = videoRef.current;
    if (video) {
      const stream = video.srcObject as MediaStream | null;
      stream?.getTracks().forEach((t) => t.stop());
      video.srcObject = null;
    }
    setStreaming(false);
    setFrame(null);
    setDetections([]);
  }, []);

  const setZones = useCallback((zones: LiveZone[], frameWidth: number, frameHeight: number) => {
    wsRef.current?.send(JSON.stringify({
      action: "set_zones",
      zones: zones.map((z) => ({
        id: z.id,
        label: z.label,
        polygon: z.polygon,
        dwell_threshold_seconds: z.dwell_threshold_seconds,
        color: z.color,
      })),
      frame_width: frameWidth,
      frame_height: frameHeight,
    }));
  }, []);

  const clearZones = useCallback(() => {
    wsRef.current?.send(JSON.stringify({ action: "clear_zones" }));
    setZoneCounters({});
  }, []);

  return {
    connected,
    frame,
    detections,
    zoneCounters,
    streaming,
    startStream,
    stopStream,
    setZones,
    clearZones,
  };
}
