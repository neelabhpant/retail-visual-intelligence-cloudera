import { useEffect, useRef } from "react";
import type { ActivityItem, DetectionEvent, RecommendationAction, ProductMatch } from "../types";

interface Props {
  activity: ActivityItem[];
  scenarioType?: string;
}

const PRIORITY_COLORS: Record<string, string> = {
  immediate: "text-red-400 bg-red-400/10 border-red-400/30",
  urgent: "text-orange-400 bg-orange-400/10 border-orange-400/30",
  soon: "text-yellow-400 bg-yellow-400/10 border-yellow-400/30",
  monitor: "text-blue-400 bg-blue-400/10 border-blue-400/30",
  alert: "text-red-400 bg-red-500/15 border-red-500/40",
  investigate: "text-amber-400 bg-amber-400/10 border-amber-400/30",
  prevent: "text-yellow-400 bg-yellow-400/10 border-yellow-400/30",
  log: "text-zinc-400 bg-zinc-500/10 border-zinc-500/30",
};

const AGENT_LABELS: Record<string, string> = {
  inventory_analyst: "Inventory Analyst",
  staffing_coordinator: "Staffing Coordinator",
  historical_analyzer: "Historical Analyzer",
  recommendation_engine: "Recommendation Engine",
  incident_analyst: "Incident Analyst",
  inventory_correlation: "Inventory Correlation",
  response_agent: "Response Agent",
  pattern_agent: "Pattern Agent",
  shrink_recommendation: "Shrink Response",
  safety_monitor: "Safety Monitor",
  product_recognizer: "Product Recognizer",
  product_recommendation: "Product Recommendation",
};

function EventCard({ item, isShrink }: { item: ActivityItem; isShrink: boolean }) {
  const ev = item.data as DetectionEvent;

  if (ev.type === "suspicious_behavior") {
    return (
      <div className="border-l-2 border-red-500 pl-3 py-2 bg-red-500/5 rounded-r-lg">
        <div className="flex items-center gap-2">
          <span className="text-red-400 text-xs font-bold uppercase tracking-wider flex items-center gap-1.5">
            <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 5a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 5zm0 9a1 1 0 100-2 1 1 0 000 2z" clipRule="evenodd" />
            </svg>
            Suspicious Behavior
          </span>
          <span className="text-zinc-500 text-xs">
            {new Date(item.timestamp).toLocaleTimeString()}
          </span>
        </div>
        <p className="text-sm text-zinc-300 mt-1">
          Person #{ev.person_id} in{" "}
          <span className="text-white font-medium">{ev.zone_label}</span>
        </p>
        {ev.signals && (
          <div className="flex flex-wrap gap-1.5 mt-1.5">
            {ev.signals.map((s, i) => (
              <span key={i} className="text-[10px] px-2 py-0.5 rounded-full bg-red-500/20 text-red-300 border border-red-500/20">
                {s.replace(/_/g, " ")}
              </span>
            ))}
          </div>
        )}
        {ev.dwell_seconds != null && (
          <p className="text-xs text-zinc-500 mt-1">
            Dwell: {ev.dwell_seconds}s
            {ev.posture_ratio_range && ` · Posture: ${ev.posture_ratio_range[0]}–${ev.posture_ratio_range[1]}`}
          </p>
        )}
      </div>
    );
  }

  if (ev.type === "product_detected") {
    const matches = (ev.matches || []) as ProductMatch[];
    const topMatch = matches[0];
    return (
      <div className="border-l-2 border-cyan-500 pl-3 py-2 bg-cyan-500/5 rounded-r-lg">
        <div className="flex items-center gap-2">
          <span className="text-cyan-400 text-xs font-bold uppercase tracking-wider flex items-center gap-1.5">
            <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
              <path d="M10 12a2 2 0 100-4 2 2 0 000 4z" />
              <path fillRule="evenodd" d="M.458 10C1.732 5.943 5.522 3 10 3s8.268 2.943 9.542 7c-1.274 4.057-5.064 7-9.542 7S1.732 14.057.458 10zM14 10a4 4 0 11-8 0 4 4 0 018 0z" clipRule="evenodd" />
            </svg>
            Product Detected
          </span>
          <span className="text-zinc-500 text-xs">
            {new Date(item.timestamp).toLocaleTimeString()}
          </span>
        </div>
        <p className="text-sm text-zinc-300 mt-1">
          Person #{ev.person_id} picked up{" "}
          <span className="text-cyan-300 font-medium">{ev.coco_label}</span>
          {" "}near <span className="text-white font-medium">{ev.zone_label}</span>
        </p>
        {topMatch && (
          <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
            <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 border border-cyan-500/20 font-medium">
              {topMatch.product_name}
            </span>
            <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-zinc-700 text-zinc-300">
              {(topMatch.confidence * 100).toFixed(0)}% match
            </span>
            <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-zinc-800 text-zinc-400">
              SKU: {topMatch.sku}
            </span>
            {topMatch.price != null && (
              <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400">
                ${topMatch.price.toFixed(2)}
              </span>
            )}
            {topMatch.mock && (
              <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-amber-500/15 text-amber-400">
                MOCK
              </span>
            )}
          </div>
        )}
        {matches.length > 1 && (
          <p className="text-[10px] text-zinc-600 mt-1">
            +{matches.length - 1} alternate match{matches.length > 2 ? "es" : ""}
          </p>
        )}
      </div>
    );
  }

  if (ev.type === "dwell_threshold") {
    return (
      <div className={`border-l-2 pl-3 py-2 ${isShrink ? "border-amber-500" : "border-red-500"}`}>
        <div className="flex items-center gap-2">
          <span className={`text-xs font-bold uppercase tracking-wider ${isShrink ? "text-amber-400" : "text-red-400"}`}>
            Dwell Threshold
          </span>
          <span className="text-zinc-500 text-xs">
            {new Date(item.timestamp).toLocaleTimeString()}
          </span>
        </div>
        <p className="text-sm text-zinc-300 mt-1">
          Person #{ev.person_id} — <span className="text-white font-medium">{ev.dwell_seconds}s</span> in{" "}
          <span className="text-white font-medium">{ev.zone_label}</span>
        </p>
      </div>
    );
  }

  const isEnter = ev.type === "zone_enter";
  return (
    <div className="pl-3 py-1.5 border-l-2 border-zinc-700">
      <div className="flex items-center gap-2 text-xs text-zinc-500">
        <span>{isEnter ? "+" : "-"}</span>
        <span>
          Person #{ev.person_id} {isEnter ? "entered" : "exited"} {ev.zone_label}
          {ev.total_dwell_seconds != null && ` (${ev.total_dwell_seconds}s)`}
        </span>
      </div>
    </div>
  );
}

function AgentRunningCard({ item, isShrink }: { item: ActivityItem; isShrink: boolean }) {
  const accentColor = isShrink ? "text-amber-400" : "text-cyan-400";
  const borderColor = isShrink ? "border-amber-500/50" : "border-cyan-500/50";
  return (
    <div className={`pl-3 py-2 border-l-2 ${borderColor}`}>
      <div className="flex items-center gap-2">
        <svg className={`w-3.5 h-3.5 ${accentColor} animate-spin`} viewBox="0 0 24 24" fill="none">
          <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" className="opacity-25" />
          <path d="M4 12a8 8 0 018-8" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
        </svg>
        <span className={`${accentColor} text-xs font-semibold uppercase tracking-wider`}>
          {AGENT_LABELS[item.agent || ""] || item.agent}
        </span>
        <span className="text-zinc-600 text-xs">analyzing...</span>
      </div>
    </div>
  );
}

function AgentCompleteCard({ item, isShrink }: { item: ActivityItem; isShrink: boolean }) {
  const d = item.data as Record<string, unknown> | null;
  if (!d) return null;

  const findings = d.findings as Record<string, unknown> | undefined;
  const agent = item.agent || "";
  const checkColor = isShrink ? "text-amber-400" : "text-emerald-400";
  const borderColor = isShrink ? "border-amber-500/50" : "border-emerald-500/50";

  return (
    <div className={`pl-3 py-2 border-l-2 ${borderColor}`}>
      <div className="flex items-center gap-2 mb-1.5">
        <svg className={`w-3.5 h-3.5 ${checkColor}`} viewBox="0 0 20 20" fill="currentColor">
          <path
            fillRule="evenodd"
            d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
            clipRule="evenodd"
          />
        </svg>
        <span className={`${checkColor} text-xs font-semibold uppercase tracking-wider`}>
          {AGENT_LABELS[agent] || agent}
        </span>
      </div>

      <div className="space-y-1 text-xs text-zinc-400 ml-5">
        {agent === "inventory_analyst" && findings && (
          <>
            <p>
              Stock health:{" "}
              <span
                className={
                  findings.zone_stock_health === "critical"
                    ? "text-red-400 font-medium"
                    : findings.zone_stock_health === "degraded"
                    ? "text-yellow-400 font-medium"
                    : "text-emerald-400 font-medium"
                }
              >
                {String(findings.zone_stock_health).toUpperCase()}
              </span>
            </p>
            {Array.isArray(findings.out_of_stock) && findings.out_of_stock.length > 0 && (
              <p className="text-red-300">
                Out of stock: {(findings.out_of_stock as { product: string }[]).map((i) => i.product).join(", ")}
              </p>
            )}
            {Array.isArray(findings.low_stock) && findings.low_stock.length > 0 && (
              <p className="text-yellow-300">
                Low stock: {(findings.low_stock as { product: string; current: number; threshold: number }[]).map((i) => `${i.product} (${i.current}/${i.threshold})`).join(", ")}
              </p>
            )}
            {d.hypothesis && <p className="text-zinc-300 italic">"{String(d.hypothesis)}"</p>}
          </>
        )}

        {agent === "staffing_coordinator" && findings && (
          <>
            <p>
              In zone: {String(findings.associates_in_zone)} associate(s) —{" "}
              {Array.isArray(findings.available) ? findings.available.length : 0} available
            </p>
            {d.action && <p className="text-cyan-300">{String(d.action)}</p>}
          </>
        )}

        {agent === "historical_analyzer" && findings && (
          <>
            <p>Dwell trend: {String(findings.dwell_trend)}</p>
            <p>
              Conversion: today {String(findings.conversion_today)} vs avg{" "}
              {String(findings.conversion_avg)}
            </p>
            {d.insight && <p className="text-zinc-300 italic">"{String(d.insight)}"</p>}
          </>
        )}

        {agent === "product_recognizer" && findings && (
          <>
            <p>
              Match:{" "}
              <span className="text-cyan-400 font-medium">
                {String(findings.product_name)}
              </span>
              {" "}({((findings.confidence as number) * 100).toFixed(0)}%)
            </p>
            {findings.inventory && (
              <p>
                Stock:{" "}
                <span className={
                  (findings.inventory as Record<string, unknown>).stock_status === "out_of_stock" ? "text-red-400 font-medium" :
                  (findings.inventory as Record<string, unknown>).stock_status === "low_stock" ? "text-yellow-400 font-medium" :
                  "text-emerald-400 font-medium"
                }>
                  {String((findings.inventory as Record<string, unknown>).stock_status).replace(/_/g, " ").toUpperCase()}
                </span>
                {(findings.inventory as Record<string, unknown>).current_stock != null &&
                  ` (${(findings.inventory as Record<string, unknown>).current_stock} units)`}
              </p>
            )}
            {findings.is_mock && (
              <p className="text-amber-400 text-[10px]">Mock result — OpenSearch not connected</p>
            )}
            {d.hypothesis && <p className="text-zinc-300 italic">"{String(d.hypothesis)}"</p>}
          </>
        )}

        {agent === "incident_analyst" && findings && (
          <>
            <p>
              Risk level:{" "}
              <span className={
                findings.risk_level === "HIGH" ? "text-red-400 font-bold" :
                findings.risk_level === "MEDIUM" ? "text-amber-400 font-bold" :
                "text-yellow-400 font-medium"
              }>
                {String(findings.risk_level)}
              </span>
            </p>
            {Array.isArray(findings.signal_descriptions) && (
              <div className="space-y-0.5">
                {(findings.signal_descriptions as string[]).map((s, i) => (
                  <p key={i} className="text-zinc-300">• {s}</p>
                ))}
              </div>
            )}
          </>
        )}

        {agent === "inventory_correlation" && findings && (
          <>
            <p>
              High-shrink items: {Array.isArray(findings.high_shrink_items) ? findings.high_shrink_items.length : 0}
            </p>
            {Array.isArray(findings.concealable_high_value) && findings.concealable_high_value.length > 0 && (
              <p className="text-amber-300">
                Concealable: {(findings.concealable_high_value as { product: string; price: number }[]).map(
                  (i) => `${i.product} ($${i.price})`
                ).join(", ")}
              </p>
            )}
            {findings.estimated_weekly_loss_range && (
              <p className="text-red-300">Est. weekly loss: {String(findings.estimated_weekly_loss_range)}</p>
            )}
          </>
        )}

        {agent === "response_agent" && findings && (
          <>
            <p>Protocol: {String(findings.protocol)}</p>
            {d.action && <p className="text-cyan-300">{String(d.action)}</p>}
            {Array.isArray(findings.protocol_steps) && (
              <div className="space-y-0.5 text-zinc-500">
                {(findings.protocol_steps as string[]).map((s, i) => (
                  <p key={i} className="text-[10px]">{i + 1}. {s}</p>
                ))}
              </div>
            )}
          </>
        )}

        {agent === "pattern_agent" && findings && (
          <>
            <p>Recent incidents: {String(findings.total_recent_incidents)}</p>
            <p>Trend: <span className={
              findings.trend === "increasing" ? "text-red-400 font-medium" : "text-zinc-300"
            }>{String(findings.trend)}</span></p>
            {d.insight && <p className="text-zinc-300 italic">"{String(d.insight)}"</p>}
          </>
        )}
      </div>
    </div>
  );
}

function RecommendationCard({ item, isShrink }: { item: ActivityItem; isShrink: boolean }) {
  const d = item.data as { actions?: RecommendationAction[]; summary?: string } | null;
  if (!d) return null;

  const starColor = isShrink ? "text-red-400" : "text-amber-400";
  const borderColor = isShrink ? "border-red-500" : "border-amber-500";
  const titleColor = isShrink ? "text-red-400" : "text-amber-400";

  return (
    <div className={`pl-3 py-2 border-l-2 ${borderColor}`}>
      <div className="flex items-center gap-2 mb-2">
        <svg className={`w-4 h-4 ${starColor}`} viewBox="0 0 20 20" fill="currentColor">
          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
        </svg>
        <span className={`${titleColor} text-xs font-bold uppercase tracking-wider`}>
          {isShrink ? "Security Response" : "Recommendations"}
        </span>
      </div>

      <div className="space-y-2 ml-5">
        {d.actions?.map((action, i) => (
          <div
            key={i}
            className={`text-xs px-2.5 py-2 rounded border ${PRIORITY_COLORS[action.priority] || "text-zinc-400 bg-zinc-800 border-zinc-700"}`}
          >
            <div className="flex items-center gap-2 mb-1">
              <span className="font-bold uppercase text-[10px] tracking-wider">
                {action.priority}
              </span>
            </div>
            <p className="font-medium">{action.action}</p>
            <p className="opacity-70 mt-0.5">{action.reason}</p>
            <p className="opacity-50 mt-0.5">Impact: {action.expected_impact}</p>
          </div>
        ))}

        {d.summary && (
          <div className="text-xs text-zinc-300 bg-zinc-800/50 rounded p-2.5 mt-2 leading-relaxed">
            {d.summary}
          </div>
        )}
      </div>
    </div>
  );
}

export default function AgentActivityFeed({ activity, scenarioType }: Props) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const prevLen = useRef(0);
  const isShrink = scenarioType === "shrink";

  useEffect(() => {
    if (activity.length > prevLen.current && scrollRef.current) {
      scrollRef.current.scrollTop = 0;
    }
    prevLen.current = activity.length;
  }, [activity.length]);

  return (
    <div className="flex flex-col h-full">
      <div className={`flex items-center justify-between px-4 py-2 border-b ${
        isShrink ? "border-red-500/30 bg-red-950/20" : "border-zinc-700/50"
      }`}>
        <h2 className={`text-sm font-semibold uppercase tracking-wider ${
          isShrink ? "text-red-400" : "text-zinc-300"
        }`}>
          {isShrink ? (
            <span className="flex items-center gap-2">
              <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M10 1.944A11.954 11.954 0 012.166 5C2.056 5.649 2 6.319 2 7c0 5.225 3.34 9.67 8 11.317C14.66 16.67 18 12.225 18 7c0-.682-.057-1.35-.166-2.001A11.954 11.954 0 0110 1.944zM11 14a1 1 0 11-2 0 1 1 0 012 0zm0-7a1 1 0 10-2 0v3a1 1 0 102 0V7z" clipRule="evenodd" />
              </svg>
              Security Activity
            </span>
          ) : "Agent Activity"}
        </h2>
        <span className="text-xs text-zinc-500">{activity.length} events</span>
      </div>

      <div ref={scrollRef} className="flex-1 overflow-y-auto p-3 space-y-2">
        {activity.length === 0 ? (
          <div className="text-zinc-600 text-sm text-center mt-8">
            {isShrink
              ? "Security alerts will appear here when suspicious behavior is detected"
              : scenarioType === "product_recognition"
              ? "Product detection events will appear here when items are picked up"
              : "Agent activity will appear here when dwell thresholds are triggered"}
          </div>
        ) : (
          activity.map((item) => {
            let card: React.ReactNode = null;
            switch (item.kind) {
              case "event":
                card = <EventCard item={item} isShrink={isShrink} />;
                break;
              case "agent_running":
                card = <AgentRunningCard item={item} isShrink={isShrink} />;
                break;
              case "agent_complete":
                card = <AgentCompleteCard item={item} isShrink={isShrink} />;
                break;
              case "recommendation":
                card = <RecommendationCard item={item} isShrink={isShrink} />;
                break;
            }
            return (
              <div key={item.id} className="activity-enter">
                {card}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
