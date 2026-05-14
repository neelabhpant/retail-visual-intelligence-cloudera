export interface Scenario {
  id: string;
  name: string;
  description: string;
  file: string;
}

export interface ZoneConfig {
  id: string;
  label: string;
  department: string;
  polygon: number[][];
  dwell_threshold_seconds: number;
  color: string;
}

export interface ProductMatch {
  sku: string;
  product_name: string;
  confidence: number;
  category?: string;
  brand?: string;
  price?: number;
  mock?: boolean;
}

export interface HeldProduct {
  coco_class: number;
  coco_label: string;
  matches: ProductMatch[];
}

export interface Detection {
  person_id: number;
  bbox: number[];
  zone?: string;
  dwell_seconds?: number;
  flagged?: boolean;
  held_products?: HeldProduct[];
}

export interface ZoneStat {
  occupancy: number;
  avg_dwell: number;
}

export interface FrameMessage {
  type: "frame";
  data: string;
  frame_number: number;
  total_frames: number;
  detections: Detection[];
  zone_stats: Record<string, ZoneStat>;
}

export interface DetectionEvent {
  type: "zone_enter" | "zone_exit" | "dwell_update" | "dwell_threshold" | "suspicious_behavior" | "product_detected";
  person_id: number;
  zone_id: string;
  zone_label: string;
  timestamp: string;
  frame_number: number;
  dwell_seconds?: number;
  total_dwell_seconds?: number;
  signals?: string[];
  posture_ratio_range?: number[];
  zone_path?: string[];
  coco_class?: number;
  coco_label?: string;
  matches?: ProductMatch[];
}

export interface AgentFinding {
  [key: string]: unknown;
}

export interface AgentUpdate {
  type: "agent_update";
  agent: string;
  status: "running" | "complete";
  data?: {
    agent: string;
    zone_id: string;
    findings?: AgentFinding;
    hypothesis?: string;
    action?: string;
    insight?: string;
    dispatch_target?: { id: string; name: string } | null;
    patterns?: string[];
  };
}

export interface RecommendationAction {
  priority: "immediate" | "urgent" | "soon" | "monitor" | "alert" | "investigate" | "prevent" | "log";
  action: string;
  reason: string;
  expected_impact: string;
}

export interface Recommendation {
  type: "recommendation";
  data: {
    agent: string;
    zone_id: string;
    actions: RecommendationAction[];
    summary: string;
  };
}

export interface ScenarioStarted {
  type: "scenario_started";
  data: {
    scenario_id: string;
    name: string;
    fps: number;
    total_frames: number;
    zones: ZoneConfig[];
    scenario_type?: string;
  };
}

export interface RunStats {
  total_people: number;
  total_entries: number;
  dwell_alerts: number;
  avg_dwell: number;
  zones_active: number;
  duration_seconds: number;
  dispatches: number;
  restocks: number;
  zone_entries: Record<string, number>;
  zone_dwells: Record<string, number>;
}

export interface ScenarioEnded {
  type: "scenario_ended";
  data: {
    frames_processed: number;
    heatmap?: string | null;
    summary?: string[] | null;
    stats?: RunStats | null;
    scenario_type?: string;
  };
}

export type WSMessage =
  | FrameMessage
  | { type: "detection_event"; data: DetectionEvent }
  | AgentUpdate
  | Recommendation
  | ScenarioStarted
  | ScenarioEnded
  | { type: "error"; data: string };

export interface ActivityItem {
  id: string;
  timestamp: number;
  kind: "event" | "agent_running" | "agent_complete" | "recommendation";
  agent?: string;
  data: DetectionEvent | AgentUpdate["data"] | Recommendation["data"];
}

export interface ZoneData {
  zone_id: string;
  zone_label: string;
  department: string;
  avg_daily_traffic: number;
  avg_dwell_seconds: number;
  conversion_rate: number;
  revenue_per_sqft: number;
}

export interface InventoryItem {
  sku: string;
  product_name: string;
  zone_id: string;
  shelf_position: string;
  current_stock: number;
  min_stock_threshold: number;
  backroom_stock: number;
  price: number;
  margin_pct: number;
  units_sold_7d: number;
  last_restocked: string;
}

export interface Associate {
  associate_id: string;
  name: string;
  current_zone: string;
  role: string;
  shift_start: string;
  shift_end: string;
  specialty_department: string;
  current_task: string;
  avg_customer_rating: number;
}

export interface LiveZone {
  id: string;
  label: string;
  polygon: number[][];
  dwell_threshold_seconds: number;
  color: string;
}

export interface ZoneCounter {
  entered: number;
  inside: number;
  exited: number;
}
