export interface FleetStore {
  id: string;
  storeNumber: number;
  name: string;
  location: string;
  region: string;
  status: "normal" | "alert" | "critical";
  hasLiveDemo: boolean;
  metrics: {
    camerasOnline: number;
    camerasTotal: number;
    currentOccupancy: number;
    maxOccupancy: number;
    dwellAlertsToday: number;
    conversionRate: number;
    avgDwellSeconds: number;
    shrinkIncidentsWeek: number;
  };
  lastAlert: {
    message: string;
    minutesAgo: number;
    severity: "low" | "medium" | "high";
  } | null;
}

export interface FleetSummary {
  totalStores: number;
  totalCameras: number;
  camerasOnline: number;
  activeAlerts: number;
  criticalStores: number;
  fleetOccupancy: number;
  dwellAlertsToday: number;
  conversionRate: number;
  aiAgentsActive: number;
  eventsProcessedToday: number;
  uptimePercent: number;
}

export const FLEET_SUMMARY: FleetSummary = {
  totalStores: 247,
  totalCameras: 2964,
  camerasOnline: 2891,
  activeAlerts: 23,
  criticalStores: 3,
  fleetOccupancy: 12847,
  dwellAlertsToday: 342,
  conversionRate: 0.342,
  aiAgentsActive: 1482,
  eventsProcessedToday: 47283,
  uptimePercent: 99.7,
};

export const FLEET_STORES: FleetStore[] = [
  {
    id: "store-142",
    storeNumber: 142,
    name: "Chicago Flagship",
    location: "Chicago, IL",
    region: "Midwest",
    status: "alert",
    hasLiveDemo: true,
    metrics: {
      camerasOnline: 12,
      camerasTotal: 12,
      currentOccupancy: 47,
      maxOccupancy: 200,
      dwellAlertsToday: 8,
      conversionRate: 0.342,
      avgDwellSeconds: 34,
      shrinkIncidentsWeek: 2,
    },
    lastAlert: {
      message: "Dwell threshold exceeded — Electronics Display zone",
      minutesAgo: 3,
      severity: "medium",
    },
  },
  {
    id: "store-089",
    storeNumber: 89,
    name: "Brooklyn Heights",
    location: "Brooklyn, NY",
    region: "Northeast",
    status: "critical",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 14,
      camerasTotal: 16,
      currentOccupancy: 112,
      maxOccupancy: 180,
      dwellAlertsToday: 14,
      conversionRate: 0.281,
      avgDwellSeconds: 52,
      shrinkIncidentsWeek: 7,
    },
    lastAlert: {
      message: "Shrink incident — self-checkout bypass detected",
      minutesAgo: 1,
      severity: "high",
    },
  },
  {
    id: "store-215",
    storeNumber: 215,
    name: "Austin Tech District",
    location: "Austin, TX",
    region: "South",
    status: "normal",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 10,
      camerasTotal: 10,
      currentOccupancy: 38,
      maxOccupancy: 150,
      dwellAlertsToday: 2,
      conversionRate: 0.412,
      avgDwellSeconds: 28,
      shrinkIncidentsWeek: 0,
    },
    lastAlert: null,
  },
  {
    id: "store-067",
    storeNumber: 67,
    name: "Miami Beach",
    location: "Miami, FL",
    region: "South",
    status: "alert",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 8,
      camerasTotal: 8,
      currentOccupancy: 63,
      maxOccupancy: 120,
      dwellAlertsToday: 11,
      conversionRate: 0.298,
      avgDwellSeconds: 41,
      shrinkIncidentsWeek: 3,
    },
    lastAlert: {
      message: "Queue buildup — checkout zone exceeds 5min avg wait",
      minutesAgo: 12,
      severity: "medium",
    },
  },
  {
    id: "store-301",
    storeNumber: 301,
    name: "San Francisco Union Square",
    location: "San Francisco, CA",
    region: "West",
    status: "normal",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 18,
      camerasTotal: 18,
      currentOccupancy: 84,
      maxOccupancy: 250,
      dwellAlertsToday: 5,
      conversionRate: 0.378,
      avgDwellSeconds: 31,
      shrinkIncidentsWeek: 1,
    },
    lastAlert: null,
  },
  {
    id: "store-178",
    storeNumber: 178,
    name: "Denver Highlands",
    location: "Denver, CO",
    region: "West",
    status: "normal",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 8,
      camerasTotal: 8,
      currentOccupancy: 29,
      maxOccupancy: 130,
      dwellAlertsToday: 1,
      conversionRate: 0.445,
      avgDwellSeconds: 26,
      shrinkIncidentsWeek: 0,
    },
    lastAlert: null,
  },
  {
    id: "store-054",
    storeNumber: 54,
    name: "Atlanta Midtown",
    location: "Atlanta, GA",
    region: "South",
    status: "alert",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 11,
      camerasTotal: 12,
      currentOccupancy: 71,
      maxOccupancy: 160,
      dwellAlertsToday: 9,
      conversionRate: 0.315,
      avgDwellSeconds: 39,
      shrinkIncidentsWeek: 4,
    },
    lastAlert: {
      message: "Associate dispatch — prolonged dwell in Home Improvement",
      minutesAgo: 8,
      severity: "low",
    },
  },
  {
    id: "store-223",
    storeNumber: 223,
    name: "Seattle Capitol Hill",
    location: "Seattle, WA",
    region: "West",
    status: "normal",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 10,
      camerasTotal: 10,
      currentOccupancy: 42,
      maxOccupancy: 140,
      dwellAlertsToday: 3,
      conversionRate: 0.391,
      avgDwellSeconds: 30,
      shrinkIncidentsWeek: 1,
    },
    lastAlert: null,
  },
  {
    id: "store-031",
    storeNumber: 31,
    name: "Boston Back Bay",
    location: "Boston, MA",
    region: "Northeast",
    status: "normal",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 12,
      camerasTotal: 12,
      currentOccupancy: 56,
      maxOccupancy: 170,
      dwellAlertsToday: 4,
      conversionRate: 0.367,
      avgDwellSeconds: 33,
      shrinkIncidentsWeek: 1,
    },
    lastAlert: null,
  },
  {
    id: "store-195",
    storeNumber: 195,
    name: "Phoenix Scottsdale",
    location: "Scottsdale, AZ",
    region: "West",
    status: "normal",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 14,
      camerasTotal: 14,
      currentOccupancy: 67,
      maxOccupancy: 220,
      dwellAlertsToday: 3,
      conversionRate: 0.402,
      avgDwellSeconds: 27,
      shrinkIncidentsWeek: 0,
    },
    lastAlert: null,
  },
  {
    id: "store-112",
    storeNumber: 112,
    name: "Portland Pearl District",
    location: "Portland, OR",
    region: "West",
    status: "normal",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 6,
      camerasTotal: 6,
      currentOccupancy: 21,
      maxOccupancy: 100,
      dwellAlertsToday: 1,
      conversionRate: 0.428,
      avgDwellSeconds: 24,
      shrinkIncidentsWeek: 0,
    },
    lastAlert: null,
  },
  {
    id: "store-088",
    storeNumber: 88,
    name: "Nashville Downtown",
    location: "Nashville, TN",
    region: "South",
    status: "normal",
    hasLiveDemo: false,
    metrics: {
      camerasOnline: 9,
      camerasTotal: 10,
      currentOccupancy: 53,
      maxOccupancy: 160,
      dwellAlertsToday: 4,
      conversionRate: 0.356,
      avgDwellSeconds: 35,
      shrinkIncidentsWeek: 2,
    },
    lastAlert: {
      message: "Camera offline — Aisle 3 overhead cam",
      minutesAgo: 47,
      severity: "low",
    },
  },
];

export function formatRelativeTime(minutesAgo: number): string {
  if (minutesAgo < 1) return "just now";
  if (minutesAgo < 60) return `${minutesAgo}m ago`;
  const hours = Math.floor(minutesAgo / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}
